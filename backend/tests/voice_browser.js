// Loaded only by test_voice_browser.py, in a fresh, muted browser profile.
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const report = (data) =>
  fetch("/event", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
const button = (label) =>
  [...document.querySelectorAll("button")].find(
    (b) => b.textContent.trim() === label && !b.disabled,
  );

async function waitFor(label, ready, timeout = 30000) {
  const deadline = Date.now() + timeout;
  while (!ready()) {
    const error = document.querySelector('[role="alert"]');
    if (error) throw Error(error.textContent);
    if (Date.now() > deadline) throw Error("Timed out waiting for " + label);
    await sleep(50);
  }
}

// Observe the app's actual audio element. Keep native playback and events.
let audio;
const play = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () {
  audio = this;
  return play.call(this);
};

async function run(style, language, question, keyword) {
  await waitFor("library", () => button("Record"));
  const selection = document.querySelector('[aria-label="Recording language"]');
  selection.value = language;
  selection.dispatchEvent(new Event("change", { bubbles: true }));

  const wav = await fetch("/api/voice/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: question, style }),
  });
  if (!wav.ok) throw Error(await wav.text());
  const context = new AudioContext();
  const source = context.createBufferSource();
  source.buffer = await context.decodeAudioData(await wav.arrayBuffer());
  // Replace only the physical microphone. Chrome records and encodes the stream.
  const input = context.createMediaStreamDestination();
  source.connect(input);
  navigator.mediaDevices.getUserMedia = async () => input.stream;
  await context.resume();
  button("Record").click();
  await waitFor("recorder", () => button("Stop recording"));
  // Wait for actual audio frames. A wall clock delay can cut off speech under load.
  let finished = false;
  source.onended = () => { finished = true; };
  source.start(context.currentTime + 0.5);
  await waitFor("complete input", () => finished);
  await sleep(600);
  button("Stop recording").click();
  await waitFor("transcript review", () => document.body.innerText.includes("Review your transcript"));
  if (input.stream.active) throw Error("Microphone was not released");
  await context.close();
  const draft = document.querySelector('[aria-label="Question"]');
  const text = draft.value;
  await report({ style, stage: "transcript", text });
  if (!keyword.test(text) || document.querySelector("article")) throw Error("Unexpected draft");
  // Exercise the documented review step for Hindi. Preserve the raw STT result above.
  // Only the test knows the original question. The app never corrects it automatically.
  if (language === "hi" && text !== question) {
    const { set } = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value");
    set.call(draft, question);
    draft.dispatchEvent(new Event("input", { bubbles: true }));
  }
  const submitted = draft.value;
  document.querySelector('[aria-label="Ask"]').click();
  await waitFor("answer", () => document.querySelector("article"), 370000);
  const article = document.querySelector("article");
  const answer = article.querySelector(":scope > div > p").textContent;
  const label = article.querySelector("span").textContent;
  const citation = button("[vaani-phase-1.md, p.1]")?.textContent;
  if (label !== style || !citation || !/50\s*MiB/i.test(answer)) {
    throw Error("Unexpected " + style + " result: " + JSON.stringify({ label, answer, citation }));
  }
  if (article.querySelector("p").textContent !== submitted) throw Error("Wrong question submitted");
  await report({ style, stage: "answer", submitted, edited: text !== submitted, answer, citation });

  button("Listen").click();
  await waitFor("playback", () => button("Stop playback") && audio.currentTime > 0.2);
  const stoppedAt = audio.currentTime;
  button("Stop playback").click();
  await waitFor("stop", () => audio.paused && !audio.hasAttribute("src") && button("Listen"));
  await report({ style, stage: "stopped", seconds: stoppedAt });

  audio = null;
  button("Listen").click();
  await waitFor("replay", () => audio && !audio.paused && audio.currentTime > 0);
  const ended = new Promise((resolve) => {
    audio.addEventListener("ended", () => resolve(audio.currentTime), { once: true });
  });
  const duration = audio.duration;
  await waitFor("playback completion", () => button("Listen"));
  const seconds = await Promise.race([ended, sleep(500).then(() => 0)]);
  if (!(seconds > 0.2 && Math.abs(seconds - duration) < 0.1)) throw Error("Playback cut short");
  await report({ style, stage: "ended", seconds });
}

async function smoke() {
  await run("English", "en", "What is the file upload size limit in Vaani?", /upload|limit/i);
  button("New chat").click();
  await run("Hindi", "hi", "वाणी में फ़ाइल अपलोड करने की अधिकतम सीमा कितनी है?", /अपलोड|सीमा|फाइल|फ़ाइल/);
}

smoke().catch((error) => report({ error: String(error) }));
