import type { Frame, ShownMessage } from "./frame.ts";
import type { Line } from "./replay.ts";
import { escape, kindWords, plainNames, shortCall } from "./words.ts";

const lines = (shown: ShownMessage, label: string) => shown.message.lines.filter((line) => line.label === label);

function task(line: Line): string {
  const [first = "", ...rest] = plainNames(line.text).split("\n");
  const notes = rest.some((text) => text.trim() !== "") ? " The task and what the car knows, sent by the harness." : " The task, sent by the harness.";
  return `<p class="task"><b>${escape(first)}.</b>${notes}</p>`;
}

function words(shown: ShownMessage): string {
  const said = lines(shown, "model").map((line) => escape(plainNames(line.text))).join(" ");
  const calls = lines(shown, "model calls").map((line) => `<span class="call">${escape(plainNames(shortCall(line.text)))}</span>`);
  const bubble = said === "" ? "" : `<p class="bubble${shown.current ? " current" : ""}">${said}</p>`;
  const pills = calls.length === 0 ? "" : `<div class="calls">${calls.join("")}</div>`;
  return `<div class="said">${bubble}${pills}</div>`;
}

function results(shown: ShownMessage): string {
  return shown.message.lines
    .map((line) => {
      if (line.label === "user") return task(line);
      const error = line.label.includes("error") ? " error" : "";
      return `<p class="result${error}">${escape(plainNames(line.text))}</p>`;
    })
    .join("");
}

function harness(shown: ShownMessage): string {
  return shown.message.lines.map((line) => `<p class="task"><b>${escape(line.text)}</b> A note of the harness, not words of the model.</p>`).join("");
}

export function renderChat(frame: Frame, searcher: string): string {
  if (!frame.hasModel) {
    return `<header><span>Conversation</span></header><p class="no-model">The searcher "${escape(searcher)}" is a program with no model. ` +
      "It has no conversation to show.</p>";
  }
  const count = frame.messages.length;
  const head = `<header><span>Conversation</span><small>find ${frame.find + 1} · ${escape(kindWords(frame.target))} · ${count} ${count === 1 ? "message" : "messages"}</small></header>`;
  const render = { assistant: words, user: results, harness };
  const body = frame.messages.map((shown) => render[shown.message.role](shown)).join("");
  return `${head}<div class="messages">${body}</div>`;
}
