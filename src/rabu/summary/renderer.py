"""Safe local rendering for end-of-session summaries."""

from __future__ import annotations

from html import escape

from rabu.domain.sessions import SessionEvent, SessionRecord


def render_summary(record: SessionRecord, events: tuple[SessionEvent, ...]) -> str:
    """Render a concise summary from validated local session data."""
    used = [event for event in events if event.event_type in {"analysis", "hint", "step"}]
    progress = [event.progress for event in used if event.progress is not None]
    lines = [
        f"Session summary: {record.title}",
        f"Mode: {record.mode.value} | Source: {record.source}",
        f"Guidance items used: {len(used)}",
    ]
    confirmed = {event.progress for event in events if event.event_type == "confirmed"}
    if confirmed:
        lines.append(f"Steps you confirmed: {len(confirmed)}")
    if progress:
        lines.append(f"Last guidance position: {progress[-1]}")
    if used:
        lines.append(
            "Topics encountered: " + "; ".join(escape(event.detail) for event in used[-5:])
        )
    lines.extend(
        [
            "Recommended practice: repeat the workflow and explain why each step matters.",
            "",
            "Progress flow:",
            "```mermaid",
            "flowchart LR",
            "A[Analyze] --> B[Guidance] --> C[Practice] --> D[Summary]",
            "```",
        ]
    )
    return "\n".join(lines)
