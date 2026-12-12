"use strict";

const byId = id => document.getElementById(id);
const input = byId("message");
const log = byId("log");
const shortcuts = document.querySelectorAll("[data-prompt]");
let capabilities;
let busy = false;
let spoken = false;
let confirmedMic = false;

// Decorative signal, independent of microphone access.
for (let i = -52; i <= 52; i++) {
  const bar = document.createElementNS("http://www.w3.org/2000/svg", "line");
  const envelope = 58 * Math.exp(-(((i + 6) / 9) ** 2))
    + 31 * Math.exp(-(((i - 16) / 7) ** 2))
    + 17 * Math.exp(-(((i + 27) / 5) ** 2));
  const height = 1 + envelope * (0.74 + 0.26 * Math.cos(i * 1.4));
  bar.setAttribute("x1", 330 + i * 6);
  bar.setAttribute("x2", 330 + i * 6);
  bar.setAttribute("y1", 74 - height);
  bar.setAttribute("y2", 74 + height);
  byId("wave").append(bar);
}

async function request(action, data = {}) {
  const response = await fetch("/api/" + action, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
    signal: AbortSignal.timeout(45000),
  });
  if (!response.ok) {
    const problem = await response.json();
    throw new Error(problem.error || "Request failed. Try again.");
  }
  return action === "speech" ? response.blob() : response.json();
}

function controls() {
  const locked = busy || !capabilities;
  input.disabled = locked;
  byId("send").disabled = locked || !input.value.trim();
  byId("reset").disabled = locked;
  byId("mic").disabled = locked || !capabilities.mic || !!input.value;
  byId("sound").disabled = locked || !capabilities.speech;
  byId("sound").setAttribute("aria-pressed", String(spoken));
  byId("soundLabel").textContent = spoken ? "Voice on" : "Voice off";
  shortcuts.forEach(button => { button.disabled = locked; });
}

async function run(status, task) {
  if (busy) return;
  busy = true;
  byId("state").textContent = status;
  byId("error").textContent = "";
  controls();
  try {
    await task();
  } catch (error) {
    byId("error").textContent = error instanceof TypeError || error.name === "TimeoutError"
      ? "Connection failed. Check the Friday server and reload the page." : error.message;
    byId("state").textContent = "";
  } finally {
    busy = false;
    byId("mic").classList.remove("active");
    controls();
  }
}

function appendMessage(label, text, user = false) {
  byId("welcome").hidden = true;
  log.hidden = false;
  const row = document.createElement("article");
  if (user) row.className = "user";
  const source = document.createElement("small");
  source.textContent = label;
  const message = document.createElement("p");
  message.textContent = text;
  row.append(source, message);
  log.append(row);
  while (log.childElementCount > 40) log.firstElementChild.remove();
  log.scrollTop = log.scrollHeight;
}

async function playReply() {
  byId("state").textContent = "Preparing audio…";
  const url = URL.createObjectURL(await request("speech"));
  const audio = new Audio(url);
  try {
    byId("state").textContent = "Speaking…";
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("Audio timed out.")), 90000);
      const finish = callback => () => { clearTimeout(timer); callback(); };
      audio.onended = finish(resolve);
      audio.onerror = finish(reject);
      audio.play().catch(finish(reject));
    });
  } catch {
    spoken = false;
    throw new Error("Audio stopped. Check browser playback permissions.");
  } finally {
    audio.pause();
    URL.revokeObjectURL(url);
  }
}

async function send(text) {
  if (busy || !text.trim()) return;
  await run("Thinking…", async () => {
    const reply = await request("ask", { text });
    if (reply.clear) {
      log.replaceChildren();
      log.hidden = true;
      byId("welcome").hidden = false;
      input.value = "";
      byId("state").textContent = reply.end ? "Session ended. Memory cleared." : reply.text;
      return;
    }
    if (input.value.trim() === text) input.value = "";
    appendMessage("You", text, true);
    appendMessage(reply.source === "local" ? "Friday · Local" : "Friday · Groq", reply.text);
    if (spoken) await playReply();
    byId("state").textContent = "Ready";
  });
  input.focus();
}

document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  send(input.value.trim());
};
input.oninput = controls;
shortcuts.forEach(button => { button.onclick = () => send(button.dataset.prompt); });
byId("reset").onclick = () => send("reset memory");
byId("info").onclick = () => byId("details").showModal();
byId("close").onclick = () => byId("details").close();
byId("sound").onclick = () => {
  spoken = !spoken && confirm("Send future replies to Deepgram for playback?");
  controls();
};
byId("mic").onclick = async () => {
  if (!confirmedMic) {
    confirmedMic = confirm("Record on the computer running Friday and send audio to Google for transcription?");
    if (!confirmedMic) return;
  }
  byId("mic").classList.add("active");
  await run("Listening & transcribing…", async () => {
    const transcript = await request("listen");
    input.value = transcript.text;
    byId("state").textContent = "Review before sending";
  });
  input.focus();
};

run("Starting…", async () => {
  capabilities = await request("status");
  byId("mode").textContent = capabilities.ai ? "Groq configured" : "Local commands";
  byId("mode").classList.add("ready");
  byId("hint").textContent = capabilities.ai
    ? "Ask a question or try a local command."
    : "Try a command or introduce yourself with “My name is…”";
  byId("mic").title = capabilities.mic ? "Dictate into an empty message" : "Install the audio dependencies for dictation";
  byId("sound").title = capabilities.speech ? "Toggle Deepgram playback" : "Configure Deepgram for spoken replies";
  byId("state").textContent = "Ready";
});
