import type { Outcome } from "./replay.ts";

const ORDINALS = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth"];
const OUTCOMES: Readonly<Record<Outcome, string>> = {
  success: "found",
  false_find: "not found: a false find",
  not_found: "not found",
};

const PLAIN_NAMES: Readonly<Record<string, string>> = { Dog: "dog" };
const PLAIN_NAME = new RegExp(`\\b(${Object.keys(PLAIN_NAMES).join("|")})(?:_\\d+)?\\b`, "g");

export function plainNames(text: string): string {
  return text.replace(PLAIN_NAME, (name: string, kind: string) => PLAIN_NAMES[kind] ?? name);
}

export function kindWords(kind: string): string {
  const plain = PLAIN_NAMES[kind];
  if (plain !== undefined) return plain;
  const words = kind.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/([A-Z])([A-Z][a-z])/g, "$1 $2").split(" ");
  return words.map((word, index) => (index > 0 && /^[A-Z][a-z]/.test(word) ? word.toLowerCase() : word)).join(" ");
}

export function areaWords(id: string): string {
  return id.replace(/^area_/, "Area ");
}

export function outcomeWords(outcome: Outcome): string {
  return OUTCOMES[outcome];
}

export function lookWords(count: number): string {
  const word = ORDINALS[count - 1];
  return word === undefined ? `Look ${count}` : `${word} look`;
}

export function shortCall(call: string): string {
  return call.replace(/\b\w+=/g, "").replace(/"((?:[^"\\]|\\.)*)"/g, "$1");
}

export function escape(text: string): string {
  return text.replace(/[&<>"']/g, (letter) => `&#${letter.charCodeAt(0)};`);
}
