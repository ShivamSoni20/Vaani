"""Local conversations. Callers hold the library lock during reads and commits."""

import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException

from app import document_tools, library

RECENT = 2
SUMMARY_CHARS = 440
CONTEXT_BYTES = 1600

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
    session_id TEXT PRIMARY KEY, document_id TEXT, updated_at TEXT NOT NULL,
    turn_count INTEGER NOT NULL, summary TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turns(
    session_id TEXT REFERENCES sessions ON DELETE CASCADE, seq INTEGER NOT NULL,
    question TEXT NOT NULL, answer TEXT NOT NULL, style TEXT NOT NULL, refused INTEGER NOT NULL,
    citations TEXT NOT NULL, PRIMARY KEY(session_id, seq)
);
CREATE TABLE IF NOT EXISTS dependencies(
    document_id TEXT, session_id TEXT REFERENCES sessions ON DELETE CASCADE,
    PRIMARY KEY(document_id, session_id)
);
CREATE TABLE IF NOT EXISTS comparisons(
    session_id TEXT PRIMARY KEY REFERENCES sessions ON DELETE CASCADE,
    first_doc TEXT NOT NULL, second_doc TEXT NOT NULL
);
"""


@contextmanager
def database():
    library.ROOT.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(library.ROOT / "memory.sqlite3")) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.executescript(SCHEMA)
        with db:
            yield db


@dataclass(frozen=True)
class Session:
    id: str
    document_id: str | None
    revision: int = 0
    summary: str = ""
    recent: tuple[tuple[str, str], ...] = ()
    comparison: tuple[str, str] | None = None

    def context(self):
        """Recent, then older extractive history. No retrieved passage is copied here."""
        blocks = [f"Q: {q[:180]}\nA: {a[:140]}" for q, a in reversed(self.recent)]
        if self.summary:
            blocks.append("Earlier topics:\n" + self.summary)
        return "\n".join(blocks).encode()[:CONTEXT_BYTES].decode(errors="ignore")


def _session(db, sid):
    row = db.execute("SELECT * FROM sessions WHERE session_id=?", (sid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Chat unavailable.")
    return row


def _pair(db, sid):
    pair = db.execute(
        "SELECT first_doc,second_doc FROM comparisons WHERE session_id=?", (sid,)
    ).fetchone()
    return tuple(pair) if pair else None


def open_session(sid, doc, comparison=None):
    if sid is None:
        return Session(uuid4().hex, doc, comparison=tuple(comparison) if comparison else None)
    with database() as db:
        row = _session(db, sid)
        if doc is not None and doc != row["document_id"]:
            raise HTTPException(409, "Start a new chat to change document scope.")
        recent = db.execute(
            "SELECT question,answer FROM turns WHERE session_id=? ORDER BY seq DESC LIMIT ?",
            (sid, RECENT),
        ).fetchall()
        return Session(
            sid,
            row["document_id"],
            row["turn_count"],
            row["summary"],
            tuple((r["question"], r["answer"]) for r in reversed(recent)),
            _pair(db, sid),
        )


def save(session, question, reply, documents):
    """Atomically append a verified turn or refusal, unless another request won the race."""
    docs = set(documents)
    docs.update(session.comparison or [])
    if session.document_id:
        docs.add(session.document_id)
    citations = [
        {k: row[k] for k in ("id", "document_id", "page", "start", "end")}
        for row in reply["sources"]
    ]
    docs.update(c["document_id"] for c in citations)
    if any(not (library.ROOT / doc / "meta.json").is_file() for doc in docs):
        raise HTTPException(404, "Document unavailable.")
    summary = session.summary
    if len(session.recent) == RECENT:
        q, a = session.recent[0]
        # Extract a short topic and the first answer sentence as it leaves the recent window.
        gist = " ".join(a.split()).split(". ", 1)[0].split("।", 1)[0][:100]
        summary = (f"{' '.join(q.split())[:100]} → {gist}\n" + summary)[:SUMMARY_CHARS]
    now = datetime.now(UTC).isoformat()
    sid, seq = session.id, session.revision + 1
    with database() as db:
        if seq == 1:
            db.execute(
                "INSERT INTO sessions VALUES (?,?,?,?,?)",
                (sid, session.document_id, now, seq, summary),
            )
            if session.comparison:
                db.execute("INSERT INTO comparisons VALUES (?,?,?)", (sid, *session.comparison))
        else:
            changed = db.execute(
                "UPDATE sessions SET summary=?,updated_at=?,turn_count=? "
                "WHERE session_id=? AND turn_count=?",
                (summary, now, seq, sid, session.revision),
            )
            if not changed.rowcount:
                raise HTTPException(409, "Chat changed or was deleted. Refresh before retrying.")
        db.execute(
            "INSERT INTO turns VALUES (?,?,?,?,?,?,?)",
            (
                sid,
                seq,
                question,
                reply["answer"],
                reply["style"],
                reply["refused"],
                json.dumps(citations),
            ),
        )
        db.executemany(
            "INSERT OR IGNORE INTO dependencies VALUES (?,?)", [(doc, sid) for doc in docs]
        )


def listing():
    with database() as db:
        return [
            dict(r, comparison=_pair(db, r["session_id"]))
            for r in db.execute(
                "SELECT session_id,document_id,updated_at,turn_count FROM sessions "
                "ORDER BY updated_at DESC"
            )
        ]


def history(sid):
    with database() as db:
        session = _session(db, sid)
        turns = []
        pages = {}
        for row in db.execute("SELECT * FROM turns WHERE session_id=? ORDER BY seq", (sid,)):
            sources = []
            for citation in json.loads(row["citations"]):
                doc, page = citation["document_id"], citation["page"]
                if (doc, page) not in pages:
                    pages[doc, page] = document_tools.call("fetch_page", document_id=doc, page=page)
                source = pages[doc, page]
                text = source["text"][citation["start"] : citation["end"]]
                sources.append(dict(**citation, text=text, name=source["name"]))
            turns.append(
                dict(
                    question=row["question"],
                    answer=row["answer"],
                    style=row["style"],
                    refused=bool(row["refused"]),
                    sources=sources,
                )
            )
        return dict(
            session_id=sid,
            document_id=session["document_id"],
            comparison=_pair(db, sid),
            turns=turns,
        )


def delete(sid):
    with database() as db:
        if not db.execute("DELETE FROM sessions WHERE session_id=?", (sid,)).rowcount:
            raise HTTPException(404, "Chat unavailable.")


def forget_document(doc):
    """Erase whole dependent chats, including summaries and indirect follow-ups."""
    with database() as db:
        db.execute(
            "DELETE FROM sessions WHERE session_id IN "
            "(SELECT session_id FROM dependencies WHERE document_id=?)",
            (doc,),
        )
