"""Deterministic Markdown from application-owned PlanResult; no model calls."""
from __future__ import annotations

import string
import unicodedata

from planforge.schemas import PlanResult


def plain(value: object) -> str:
    """Render untrusted text on one line, not as Markdown or terminal commands.

    Strip control/format characters, collapse whitespace and escape ASCII
    Markdown punctuation. Future UI must keep unsafe HTML disabled.
    """
    text = "".join(
        " " if ch.isspace() else "" if unicodedata.category(ch).startswith("C") else ch
        for ch in str(value)
    )
    text = " ".join(text.split())
    return "".join("\\" + ch if ch in string.punctuation else ch for ch in text)


def hours(value) -> str:
    return "Not available" if value is None else f"{str(value).removesuffix(".0")} h"


def render_markdown(result: PlanResult) -> str:
    """Stable order, no timestamps or guessed evidence, safe plain-text fields."""
    status = result["status"]
    validation = result["validation"]
    lines = [
        "# PlanForge project plan", "",
        f"**Status:** {plain(status.upper())}", "",
        f"**Summary:** {plain(result['reason'])}", "",
        f"**Next action:** {plain(result['next_action'])}", "",
        "## Validation", "",
        f"- Structural and execution checks: {'PASS' if validation['valid'] and status == 'complete' else 'NOT PASSED'}",
        f"- Available capacity: {hours(validation['capacity_hours'])}",
        f"- Estimated effort: {hours(validation['total_hours'])}",
    ]
    if result.get("clarification_rounds") or result.get("clarification_questions"):
        lines += [f"- Answered clarification rounds: {result.get('clarification_rounds', 0)}",
                  "- Execution trace covers this planning turn only."]
    if result.get("clarification_questions"):
        lines += ["", "## Clarification questions", ""]
        lines += [f"{i}. {plain(q)}" for i, q in enumerate(result["clarification_questions"], 1)]
        lines += [""]
    if validation["errors"]:
        lines += ["- Findings:"] + [f"  - {plain(e)}" for e in validation["errors"]]
    if status == "complete" and validation["valid"] and result["architecture"] is not None:
        arch = result["architecture"]
        lines += ["", "## Requirements", ""]
        lines += [f"- **{plain(r['id'])} ({plain(r['priority'])}):** {plain(r['description'])}"
                  for r in result["requirements"]]
        lines += ["", "## Assumptions", ""]
        lines += [f"- {plain(a)}" for a in result["assumptions"]] or ["None recorded."]
        lines += ["", "## Architecture", "", f"**Selected pattern:** {plain(arch['pattern'])}",
                  "", f"**Rationale:** {plain(arch['rationale'])}",
                  "", "### Technology stack", ""]
        lines += [f"- {plain(s)}" for s in arch["stack"]]
        lines += ["", "### Components", ""]
        for c in arch["components"]:
            lines += [f"- **{plain(c['id'])} — {plain(c['name'])}:** {plain(c['responsibility'])}",
                      f"  - Requirements: {', '.join(plain(r) for r in c['requirement_ids'])}"]
        lines += ["", "### Tradeoffs", ""]
        lines += [f"- {plain(t)}" for t in arch["tradeoffs"]] or ["None recorded."]
        lines += ["", "### Architecture comparison", "",
                  f"Selected: **{plain(arch['pattern'])}**. See the rationale, stack and tradeoffs above."]
        for option in arch["alternatives"]:
            lines += ["", f"#### {plain(option['pattern'])} — not selected", "",
                      f"- Advantages: {plain(option['advantages'])}",
                      f"- Disadvantages: {plain(option['disadvantages'])}",
                      f"- Reason not selected: {plain(option['reason_not_selected'])}"]
        lines += ["", "Comparisons are qualitative proposals, not measured benchmarks or cost estimates."]
        lines += ["", "### Knowledge sources", ""]
        lines += [f"- {plain(s)}" for s in arch["source_ids"]] or [
            "No retrieved knowledge sources. This plan is not externally grounded by RAG."
        ]
        lines += ["", "## Development tasks", ""]
        for task in result["tasks"]:
            lines += [
                f"### {plain(task['id'])} — {plain(task['title'])}", "",
                f"- Effort: {hours(task['estimated_hours'])}",
                f"- Priority: {plain(task['priority'])}",
                f"- Dependencies: {', '.join(plain(d) for d in task['depends_on']) or 'None'}",
                f"- Requirements: {', '.join(plain(r) for r in task['requirement_ids'])}",
                "- Acceptance criteria:",
            ]
            lines += [f"  - {plain(c)}" for c in task["acceptance_criteria"]]
            lines.append("")
        lines += ["## Deferred requirements", ""]
        lines += [f"- **{plain(d['requirement_id'])}:** {plain(d['reason'])}"
                  for d in result["deferred_requirements"]] or ["None."]
        lines += ["", "## Decisions", ""]
        lines += [f"- {plain(d)}" for d in result["decisions"]] or ["None recorded."]
        lines += ["", "Estimates and assumptions are advisory. Review semantic coverage, feasibility and security before implementation."]
    else:
        lines += ["", "No accepted project plan was produced. Do not treat this report as a validated roadmap."]
    lines += ["", "## Observed execution trace", ""]
    if result["trace"]:
        lines += ["| Agent | Event | Tool | Status | Duration (ms) |",
                  "|---|---|---|---|---:|"]
        for event in result["trace"]:
            lines.append(
                f"| {plain(event['agent'])} | {plain(event['event'])} | "
                f"{plain(event['tool_name'] or '—')} | {plain(event['status'])} | {event['duration_ms']} |"
            )
        lines += ["", "Durations may overlap because native tool calls contain nested agent execution."]
    else:
        lines.append("No agent or tool events observed.")
    return "\n".join(lines).rstrip() + "\n"
