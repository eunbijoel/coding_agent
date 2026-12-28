"""Recover chat history from agent checkpoints when UI messages were not saved."""

from __future__ import annotations

import copy
import logging
import sqlite3
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver

logger = logging.getLogger(__name__)

_ATTACHMENT_HEADERS = (
    "[Spreadsheet attachments",
    "[Session spreadsheet attachments",
    "[Uploaded spreadsheets",
)


def _text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block if isinstance(block, str) else str(block.get("text") or "")
            if isinstance(block, dict)
            else str(block)
            for block in content
        )
    return str(content)


def _user_text(content: Any) -> str:
    text = _text(content)
    if text.startswith("[Workbench]") and "\n\n" in text:
        text = text.split("\n\n", 1)[1]
    if text.startswith(_ATTACHMENT_HEADERS):
        parts = text.split("\n\n", 2)
        if len(parts) == 3:
            text = parts[2]
    return text.strip()


def recover_checkpoint_history(
    data_dir: Path, thread_id: str
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Read saved agent events without creating or modifying the checkpoint DB."""
    path = Path(data_dir) / "checkpoints.sqlite"
    if not path.is_file():
        return [], None

    messages: list[dict[str, Any]] = []
    seen: set[str] = set()
    calls: dict[str, dict[str, Any]] = {}
    pending: dict[str, Any] | None = None

    def add(value: Any) -> None:
        values = value if isinstance(value, (list, tuple)) else [value]
        for m in values:
            kind = getattr(m, "type", None)
            if kind not in {"human", "ai", "tool"}:
                continue
            mid = getattr(m, "id", None)
            if mid:
                if mid in seen:
                    continue
                seen.add(mid)
            text = _text(m.content).strip()
            if kind == "human":
                if not _text(m.content).startswith("[Workbench]") and messages:
                    # Skip internal context or summarization messages.
                    continue
                user = _user_text(m.content)
                if user:
                    messages.append({"role": "user", "content": user})
            elif kind == "ai":
                if text:
                    if not messages or messages[-1].get("content") != text:
                        messages.append({"role": "assistant", "content": text})
                for call in getattr(m, "tool_calls", None) or []:
                    entry = {
                        "role": "tool",
                        "name": call.get("name") or "tool",
                        "arguments": call.get("args") or {},
                        "content": None,
                        "ok": True,
                    }
                    messages.append(entry)
                    if call.get("id"):
                        calls[str(call["id"])] = entry
            elif kind == "tool":
                entry = calls.get(str(getattr(m, "tool_call_id", "") or ""))
                if entry is not None:
                    entry["content"] = _text(m.content)
                    entry["ok"] = getattr(m, "status", "success") != "error"
                else:
                    messages.append(
                        {
                            "role": "tool",
                            "name": getattr(m, "name", None) or "tool",
                            "arguments": {},
                            "content": _text(m.content),
                            "ok": getattr(m, "status", "success") != "error",
                        }
                    )

    conn = None
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
        saver = SqliteSaver(conn)
        rows = conn.execute(
            "SELECT checkpoint_id, type, checkpoint FROM checkpoints "
            "WHERE thread_id = ? AND checkpoint_ns = '' ORDER BY checkpoint_id",
            (thread_id,),
        ).fetchall()
        writes: dict[str, list[tuple[str, str, bytes]]] = {}
        for cid, channel, typ, value in conn.execute(
            "SELECT checkpoint_id, channel, type, value FROM writes "
            "WHERE thread_id = ? AND checkpoint_ns = '' "
            "AND channel IN ('messages', '__error__', '__interrupt__') "
            "ORDER BY checkpoint_id, rowid",
            (thread_id,),
        ):
            writes.setdefault(cid, []).append((channel, typ, value))

        latest_id = rows[-1][0] if rows else None
        for cid, typ, blob in rows:
            checkpoint = saver.serde.loads_typed((typ, blob))
            channels = checkpoint.get("channel_values", {})
            if "__start__" in channels:
                pending = None
            if "messages" in channels:
                add(channels["messages"])
            for channel, wtype, value in writes.get(cid, []):
                decoded = saver.serde.loads_typed((wtype, value))
                if channel == "messages":
                    add(decoded)
                    pending = None
                elif channel == "__error__":
                    error = f"Error: deepagents-code run failed: {decoded}"
                    messages.append({"role": "assistant", "content": error})
                    pending = None
                elif channel == "__interrupt__":
                    pending = None
                    if cid == latest_id:
                        interrupts = decoded if isinstance(decoded, (list, tuple)) else [decoded]
                        requests: list[dict[str, Any]] = []
                        for intr in interrupts:
                            v = getattr(intr, "value", intr)
                            if isinstance(v, dict):
                                if v.get("action_requests"):
                                    for ar in v["action_requests"]:
                                        requests.append(
                                            {
                                                "name": ar.get("name"),
                                                "args": ar.get("args") or {},
                                                "description": ar.get("description") or "",
                                            }
                                        )
                                else:
                                    requests.append(v)
                        if requests:
                            pending = {"action_requests": requests, "thread_id": thread_id}
            if "__start__" in channels:
                start = channels["__start__"]
                if isinstance(start, dict):
                    # The initial input is available even if the run stopped before
                    # the first message write. Add it only if no write recorded it.
                    recorded = any(ch == "messages" for ch, _, _ in writes.get(cid, []))
                    if not recorded:
                        add(start.get("messages") or [])
        return messages, pending
    except Exception:  # noqa: BLE001
        logger.exception("Could not recover chat history for thread %s", thread_id)
        return [], None
    finally:
        if conn is not None:
            conn.close()


def _turns(messages: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    turns: list[list[dict[str, Any]]] = []
    for m in messages:
        if m.get("role") == "user" or not turns:
            turns.append([])
        turns[-1].append(m)
    return turns


def _same_user(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return (
        a.get("role") == b.get("role") == "user"
        and str(a.get("content") or "").strip() == str(b.get("content") or "").strip()
    )


def merge_history(
    saved: list[dict[str, Any]], recovered: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Keep UI messages and fill in turns or responses missing after an interruption."""
    if not saved:
        return copy.deepcopy(recovered)
    if not recovered:
        return saved

    old = _turns(saved)
    new = _turns(recovered)
    if len(new) < len(old):
        return saved
    if any(not _same_user(a[0], b[0]) for a, b in zip(old, new)):
        return saved

    result = copy.deepcopy(saved)
    # Earlier completed turns keep their original UI representation.
    last_old = old[-1]
    last_new = new[len(old) - 1]

    def counts(turn: list[dict[str, Any]]) -> tuple[int, int]:
        return (
            sum(m.get("role") == "tool" for m in turn),
            sum(m.get("role") == "assistant" for m in turn),
        )

    old_tools, old_answers = counts(last_old)
    new_tools, new_answers = counts(last_new)
    if (
        new_tools >= old_tools
        and new_answers >= old_answers
        and (new_tools, new_answers) != (old_tools, old_answers)
    ):
        result = copy.deepcopy([m for turn in old[:-1] for m in turn])
        result.extend(copy.deepcopy(last_new))
    else:
        # Fill tool results that arrived after the UI last saved.
        old_tool_entries = [m for m in result[len(result) - len(last_old):] if m.get("role") == "tool"]
        new_tool_entries = [m for m in last_new if m.get("role") == "tool"]
        for a, b in zip(old_tool_entries, new_tool_entries):
            if a.get("content") is None and b.get("content") is not None and a.get("name") == b.get("name"):
                a["content"] = b["content"]
                a["ok"] = b.get("ok", True)

    for turn in new[len(old):]:
        result.extend(copy.deepcopy(turn))
    return result
