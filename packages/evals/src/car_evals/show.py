import json

from strands.types.content import Message


def message_lines(message: Message) -> list[str]:
    lines: list[str] = []
    for block in message["content"]:
        if "text" in block:
            speaker = "model" if message["role"] == "assistant" else "user"
            lines.append(f"[{speaker}] {block['text']}")
        elif "toolUse" in block:
            call = block["toolUse"]
            inputs = ", ".join(f"{key}={json.dumps(value)}" for key, value in call["input"].items())
            lines.append(f"[model calls] {call['name']}({inputs})")
        elif "toolResult" in block:
            result = block["toolResult"]
            label = "tool returns, error" if result.get("status") == "error" else "tool returns"
            text = "\n".join(part["text"] for part in result["content"] if "text" in part)
            lines.append(f"[{label}] {text}")
    return lines
