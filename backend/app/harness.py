"""Request-scoped LangGraph orchestration and content-free local diagnostics."""

import asyncio
import os
import re
from threading import Event, RLock
from time import perf_counter
from typing import TypedDict
from uuid import uuid4

from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, Field

from app import document_tools, hindi_passages, library, local_llm, memory
from app.answer_units import render_fragment

library_lock = RLock()
REFUSAL = {
    "English": "I couldn't find that in your documents.",
    "Hindi": "आपके दस्तावेज़ों में यह जानकारी नहीं मिली।",
    "Hinglish": "Aapke documents mein ye jaankari nahi mili.",
}


class Limits(BaseModel):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False)
    min_cosine: float = Field(0.50, ge=0, le=1)
    # Experimental until the PRD recall/refusal gate has been measured.
    max_rewrites: int = Field(0, ge=0, le=2)
    max_regenerations: int = Field(1, ge=0, le=1)
    retrieve_seconds: float = Field(180, gt=0)
    model_seconds: float = Field(240, gt=0)
    run_seconds: float = Field(360, gt=0)


LIMITS = Limits.model_validate(
    {
        name: os.environ["VAANI_" + name.upper()]
        for name in Limits.model_fields
        if "VAANI_" + name.upper() in os.environ
    }
)


class State(TypedDict, total=False):
    question: str
    doc: str | None
    limits: Limits
    trace: dict
    queries: list[str]
    rows: list[dict]
    has_hits: bool
    evidence: dict[str, str]
    focus: str | None
    cross_script: bool
    claims: list[local_llm.Claim]
    reply: dict
    session: memory.Session | None
    resolved: str
    tool: str
    comparison: list[str] | None


def style(q):
    if local_llm.DEVANAGARI.search(q):
        return "Hindi"
    # A Romanized title can contain Hindi particles inside an English question.
    if re.match(r"^\s*(who|what|where|when|why|how)\s+(is|was|are|were|did|do|does)\b", q, re.I):
        return "English"
    if re.search(
        r"\b(kais[aei]|kya|hai|hain|mein|kab|kitn[aei]|kahan|karu|batao|mujhe|nahi|ka|ki|ke)\b",
        q,
        re.I,
    ):
        return "Hinglish"
    return "English"


async def router(state):
    question = state["question"]
    summary = re.search(r"\b(summarize|summarise|summary|saar)\b|सारांश", question, re.I)
    session = state["session"]
    resolved = question
    if state["comparison"]:
        intent, tool = "comparison", "compare_documents"
    elif summary and state["doc"]:
        intent, tool = "summary", "summarize_document"
    else:
        tool = "search_documents"
        intent = "question"
        if (
            session
            and session.revision
            and re.search(
                r"\b(it|its|that|this|those|these|they|them|again|same|and|what about|"
                r"uska|uski|iska|iski|yeh?|woh?|usme|isme|phir|aur|dobara)\b|"
                r"इस|उस|वह|यह|दोबारा|फिर|और|वही",
                question,
                re.I,
            )
        ):
            intent = "follow_up"
            resolved = await local_llm.resolve_follow_up(question, session.context())
    state["trace"].update(style=style(question), intent=intent)
    return {"queries": [resolved], "resolved": resolved, "tool": tool}


def search(tool, query, doc, comparison):
    # A timed-out worker must release the local Qdrant directory before deletion.
    with library_lock:
        if tool == "compare_documents":
            return document_tools.call(tool, query=query, document_ids=comparison)
        if tool == "summarize_document":
            return document_tools.call(tool, document_id=doc)
        return document_tools.call(tool, query=query, document_id=doc)


async def retrieve(state):
    state["trace"]["spans"][-1]["tool"] = state["tool"]
    rows = await asyncio.to_thread(
        search, state["tool"], state["queries"][-1], state["doc"], state["comparison"]
    )
    state["trace"]["spans"][-1]["hits"] = [
        dict(
            chunk_id=row["id"],
            bm25=row["bm25"],
            dense=row["dense"],
            rerank=None,
            rrf=row["score"],
            eligible=eligible(row, state),
        )
        for row in rows
    ]
    return {"rows": rows, "has_hits": bool(rows)}


def eligible(row, state):
    if state["tool"] == "summarize_document":
        return True
    return row["dense"] is not None and row["dense"] >= state["limits"].min_cosine


def sentence_candidates(passage, start):
    """Keep wrapped sentences intact. Short page titles can dilute the first match."""
    parts = local_llm.excerpts(passage)
    if not parts:
        return []
    if start:
        # A chunk can begin in the middle of a sentence.
        parts = parts[1:]
    else:
        *headers, body = parts[0].splitlines()
        if (
            1 <= len(headers) <= 2
            and body[:1].isupper()
            and all(
                re.fullmatch(r"[A-Z][\w -]*", h)
                and len(h.split()) <= 4
                and not local_llm.NEGATION.search(h)
                and not re.search(r"\b(if|unless|except|only|when)\b", h, re.I)
                for h in headers
            )
        ):
            parts[0] = body
    return [s for s in parts if s.endswith((".", "!", "।")) and len(s.split()) >= 4][:7]


def score_sentences(query, sentences):
    # The library encoder returns unit vectors. Keep one bounded CPU batch.
    with library_lock:
        query_vector, *vectors = library.embed([query, *sentences])
    return [sum(x * y for x, y in zip(query_vector, v, strict=True)) for v in vectors]


async def focused_match(state):
    """Only reconsider a clear dense leader that narrowly missed the chunk gate."""
    margin = 0.05
    cutoff = state["limits"].min_cosine
    ranked = sorted(
        (row for row in state["rows"] if row["dense"] is not None),
        key=lambda row: row["dense"],
        reverse=True,
    )
    if not ranked or ranked[0]["dense"] < cutoff - margin:
        return None
    best = ranked[0]
    if len(ranked) > 1 and best["dense"] - ranked[1]["dense"] < margin:
        return None
    passage = local_llm.evidence_for([best]).get("1", "")
    sentences = sentence_candidates(passage, best["start"])
    if not sentences:
        return None
    scores = await asyncio.to_thread(score_sentences, state["queries"][-1], sentences)
    index = max(range(len(sentences)), key=scores.__getitem__)
    state["trace"]["spans"][-1]["sentence_dense"] = scores[index]
    if scores[index] >= cutoff:
        return best, sentences[index]
    return None


async def grade(state):
    rows = [row for row in state["rows"] if eligible(row, state)]
    focus = None
    cross_script = False
    if not rows and state["tool"] == "search_documents":
        match = await focused_match(state)
        if match:
            row, focus = match
            rows = [row]
        elif state["trace"]["style"] != "Hindi" and state["limits"].min_cosine == 0.50:
            # An independent lexical route for Romanized terms in Hindi layouts.
            candidate = hindi_passages.matches(state["resolved"], state["rows"])
            if candidate:
                rows = [candidate]
                cross_script = True
                state["trace"]["spans"][-1]["roman_match"] = candidate["id"]
            elif state["trace"]["style"] == "Hinglish":
                # Short Hindi prose can have no common terms with a Roman question.
                # Inspect only the dense leader. Never bypass the final verifier.
                leader = max(state["rows"], key=lambda r: r["dense"] or 0, default=None)
                if leader and leader["dense"] and leader["dense"] > 0:
                    passage = local_llm.evidence_for([leader]).get("1", "")
                    if local_llm.DEVANAGARI.search(passage) and not hindi_passages.multiline(
                        passage
                    ):
                        focus = await local_llm.supporting_sentence(state["resolved"], passage)
                        if focus:
                            rows = [leader]
                            cross_script = True
                            state["trace"]["spans"][-1]["cross_script_sentence"] = leader["id"]
    evidence = local_llm.evidence_for(rows, balanced=state["tool"] != "search_documents")
    if (
        focus
        and local_llm.quantity_statement(state["resolved"])
        and not local_llm.count_values(focus)
        and local_llm.count_values(evidence.get("1", ""))
    ):
        # A matching topic sentence may omit the count in a nearby sentence.
        focus = None
    if state["comparison"] and {rows[int(i) - 1]["document_id"] for i in evidence} != set(
        state["comparison"]
    ):
        evidence = {}
    state["trace"]["spans"][-1]["evidence_ids"] = [rows[int(i) - 1]["id"] for i in evidence]
    return {"rows": rows, "evidence": evidence, "focus": focus, "cross_script": cross_script}


def after_grade(state):
    if state["evidence"]:
        return "generate"
    trace = state["trace"]
    if state["has_hits"] and trace["rewrites"] < state["limits"].max_rewrites:
        return "rewrite"
    return "refuse"


async def rewrite(state):
    state["trace"]["rewrites"] += 1
    query = await local_llm.rewrite(state["resolved"], state["queries"][-1])
    if not query or query.casefold() in {q.casefold() for q in state["queries"]}:
        return {"queries": []}
    return {"queries": [*state["queries"], query]}


async def generate(state):
    trace = state["trace"]
    retry = "claims" in state
    if retry:
        trace["regenerations"] += 1

    async def draft(evidence):
        if retry and state["cross_script"] and state["focus"] and trace["style"] == "Hinglish":
            # Re-express the selected Hindi sentence without a question to echo.
            lines = state["focus"].strip().splitlines()
            # Keep the full source for verification, omitting short display
            # headings only when rendering a complete standalone sentence.
            if (
                len(lines) <= 3
                and all(len(h.split()) <= 3 for h in lines[:-1])
                and (len(lines[-1].split()) >= 5 and lines[-1].endswith("।"))
            ):
                lines = lines[-1:]
            clause = " ".join(lines)
            roman = hindi_passages.roman_sentence(clause)
            if roman and len(roman) <= 500 and "?" not in roman:
                return [local_llm.Claim(text=roman, source="1")]
            return await local_llm.render_clause(state["resolved"], trace["style"], "1", clause)
        if (
            state["tool"] == "search_documents"
            and (state["cross_script"] or retry or hindi_passages.asks_why(state["resolved"]))
            and any(hindi_passages.multiline(s) for s in evidence.values())
        ):
            return await local_llm.layout_draft(state["resolved"], trace["style"], evidence, retry)
        return await local_llm.generate(
            state["resolved"],
            trace["style"],
            evidence,
            retry,
            retry_style=trace["verification"] == "wrong_style",
            retry_echo=any(
                local_llm.echoes_question(state["resolved"], claim.text)
                for claim in state.get("claims", [])
            ),
        )

    if state["comparison"]:
        # Answer the same question separately for both documents. Never splice the evidence.
        claims = []
        for doc in state["comparison"]:
            evidence = {
                k: v
                for k, v in state["evidence"].items()
                if state["rows"][int(k) - 1]["document_id"] == doc
            }
            part = await draft(evidence)
            if not part or any(c.source not in evidence for c in part):
                return {"claims": []}
            claims.extend(part)
    else:
        # The verifier still sees the original passage, including headings and context.
        claims = await draft({"1": state["focus"]} if state["focus"] else state["evidence"])
    return {"claims": claims}


async def verify(state):
    verdict = await local_llm.verify(state["resolved"], state["claims"], state["evidence"])
    if verdict == "passed" and state["trace"]["style"] == "Hinglish":
        for claim in state["claims"]:
            # Render numeric units after verification. Reject copied English prose.
            if local_llm.DEVANAGARI.search(claim.text) or (
                style(claim.text) == "English"
                and local_llm.copied_english(claim.text, state["evidence"][claim.source])
            ):
                verdict = "wrong_style"
                break
    state["trace"]["verification"] = verdict
    state["trace"]["spans"][-1]["verification"] = verdict
    return {}


def after_verify(state):
    trace = state["trace"]
    if trace["verification"] == "passed":
        return "answer"
    if trace["regenerations"] < state["limits"].max_regenerations:
        return "generate"
    return "refuse"


async def answer(state):
    rows = state["rows"]
    claims = state["claims"]
    language = state["trace"]["style"]
    sources = [rows[int(key) - 1] for key in dict.fromkeys(c.source for c in claims)]

    def render(group):
        return " ".join(
            render_fragment(c.text, language, state["evidence"][c.source]) for c in group
        )

    if state["comparison"]:
        lines = []
        for doc in state["comparison"]:
            group = [c for c in claims if rows[int(c.source) - 1]["document_id"] == doc]
            name = rows[int(group[0].source) - 1]["name"]
            lines.append(name + "\n" + render(group))
        text = "\n\n".join(lines)
    else:
        text = render(claims)
    return {
        "reply": dict(
            answer=text,
            sources=sources,
            refused=False,
            style=language,
        )
    }


async def refuse(state):
    language = state["trace"]["style"]
    return {"reply": dict(answer=REFUSAL[language], sources=[], refused=True, style=language)}


def store_turn(state, cancelled):
    with library_lock:
        if cancelled.is_set():
            return
        docs = {row["document_id"] for row in state["rows"]}
        memory.save(state["session"], state["question"], state["reply"], docs)


async def memory_update(state):
    if state["session"] is None:
        return {}
    cancelled = Event()
    try:
        await asyncio.to_thread(store_turn, state, cancelled)
    except asyncio.CancelledError:
        cancelled.set()
        raise
    return {"reply": {**state["reply"], "session_id": state["session"].id}}


def elapsed(start):
    return round((perf_counter() - start) * 1000, 3)


def instrument(node):
    async def run(state: State):
        started = perf_counter()
        span = dict(node=node.__name__, span_id=uuid4().hex[:16], status="ok")
        state["trace"]["spans"].append(span)
        limits = state["limits"]
        seconds = limits.retrieve_seconds if node == retrieve else limits.model_seconds
        try:
            async with asyncio.timeout(seconds):
                return await node(state)
        except (TimeoutError, asyncio.CancelledError):
            span["status"] = "timeout"
            raise
        except Exception:
            span["status"] = "error"
            raise
        finally:
            span["elapsed_ms"] = elapsed(started)

    return run


def build_graph():
    graph = StateGraph(State)
    for node in (router, retrieve, grade, rewrite, generate, verify, answer, refuse, memory_update):
        graph.add_node(node.__name__, instrument(node))
    graph.add_edge(START, "router")
    graph.add_edge("router", "retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges("grade", after_grade)
    graph.add_conditional_edges("rewrite", lambda s: "retrieve" if s["queries"] else "refuse")
    graph.add_edge("generate", "verify")
    graph.add_conditional_edges("verify", after_verify)
    graph.add_edge("answer", "memory_update")
    graph.add_edge("refuse", "memory_update")
    graph.add_edge("memory_update", END)
    return graph.compile()


GRAPH = build_graph()


async def run(question, doc=None, limits=LIMITS, *, trace=None, session=None, comparison=None):
    started = perf_counter()
    if trace is None:
        trace = {}
    trace.update(
        run_id=uuid4().hex,
        rewrites=0,
        regenerations=0,
        spans=[],
        verification="not_run",
        outcome="error",
        style=style(question),
        intent="question",
    )
    state = State(
        question=question,
        doc=doc,
        trace=trace,
        limits=limits,
        session=session,
        comparison=comparison,
    )
    try:
        with tracing_context(enabled=False):
            async with asyncio.timeout(limits.run_seconds):
                result = await GRAPH.ainvoke(state)
        reply = result["reply"]
        trace["outcome"] = "refused" if reply["refused"] else "answered"
        return dict(**reply, trace=trace)
    except TimeoutError as exc:
        trace["outcome"] = "timeout"
        raise HTTPException(504, "Local processing timed out. Please retry.") from exc
    finally:
        trace["elapsed_ms"] = elapsed(started)
