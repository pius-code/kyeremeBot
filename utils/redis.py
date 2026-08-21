import os
import redis
import json
from dotenv import load_dotenv

load_dotenv()

r = redis.Redis.from_url(
    os.getenv("REDIS_URL", ""),
    decode_responses=True,
    socket_timeout=10.0,
    socket_connect_timeout=10.0,
    retry_on_timeout=True,
)


def normalize_address(address: str) -> str:
    """Telegram usernames and emails are both effectively case-insensitive
    in practice, so treat any casing/whitespace variant as the same address.
    """
    return address.strip().lower()


def store_message(user_key: str, role: str, text: str, channel: str):
    """Append one message (user or assistant) to this user's history."""
    key = f"history:{normalize_address(user_key)}"
    entry = json.dumps({"role": role, "text": text, "channel": channel})
    r.rpush(key, entry)


def get_user_messages(user_key: str) -> list[dict]:
    """Fetch full message history for this user, oldest first."""
    key = f"history:{normalize_address(user_key)}"
    raw = r.lrange(key, 0, -1)
    return [json.loads(item) for item in raw]


def clear_history(user_key: str) -> None:
    """Clear message history for this user."""
    key = f"history:{normalize_address(user_key)}"
    r.delete(key)


def _history_to_input_items(history, max_messages: int = 16):
    recent_history = history[-max_messages:] if len(history) > max_messages else history
    input_items = []
    for h in recent_history:
        if h["role"] == "tool_call":
            call = json.loads(h["text"])
            input_items.append({
                "type": "function_call",
                "call_id": call["call_id"],
                "name": call["name"],
                "arguments": call["arguments"],
            })
        elif h["role"] == "tool_result":
            result = json.loads(h["text"])
            input_items.append({
                "type": "function_call_output",
                "call_id": result["call_id"],
                "output": result["output"],
            })
        elif h["role"] == "assistant":
            input_items.append({"role": "assistant", "content": h["text"]})
        else:
            input_items.append({"role": "user", "content": f"[via {h['channel']}] {h['text']}"})

    return input_items

