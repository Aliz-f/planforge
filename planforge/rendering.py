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
    if result.get("project_id") is not None:
        lines += [f"- Selected project: {plain(result['project_id'])}"]
        if "base_revision" in result:
            lines += [f"- Loaded base revision: {result['base_revision']}"]
        persistence = result.get("persistence")
        if persistence is None:
            lines += ["- Persistence: not saved"]
        else:
            lines += [f"- Persistence: {plain(persistence['status'])}",
                      f"- Project operation journal: {plain(persistence['journal_run_id'])} ({plain(persistence['journal_status'])})"]
            if persistence["revision"] is not None:
                lines += [f"- Saved revision: {persistence['revision']}"]
            if persistence["error_code"] is not None:
                lines += [f"- Operation diagnostic: {plain(persistence['error_code'])}"]
            if persistence["status"]=="unknown":
                lines += ["- Commit unverified. Inspect project history before any new operation; do not replay."]
    if result.get("clarification_rounds") or result.get("clarification_questions"):
        lines += [f"- Answered clarification rounds: {result.get('clarification_rounds', 0)}",
                  "- Execution trace covers this planning turn only."]
    if result.get("clarification_questions"):
        lines += ["", "## Clarification questions", ""]
        lines += [f"{i}. {plain(q)}" for i, q in enumerate(result["clarification_questions"], 1)]
        lines += [""]
    if validation["errors"]:
        lines += ["- Findings (current blockers and earlier rejected attempts):"] + [f"  - {plain(e)}" for e in validation["errors"]]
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
        resolved = {row["id"]:row for row in result.get("knowledge_sources",[])}
        for source_id in arch["source_ids"]:
            row = resolved.get(source_id)
            if row:
                lines += [f"- {plain(source_id)} — {plain(row['source'])} (retrieval score {row['score']:.3f})"]
            else:
                lines += [f"- {plain(source_id)} (attribution unavailable in this record)"]
        if not arch["source_ids"]:
            lines += ["No retrieved knowledge sources. This plan is not externally grounded by RAG."]
        else:
            lines += ["Retrieved sources are untrusted technical context; citation membership is not proof of semantic correctness."]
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
        analysis = result.get("planning_analysis")
        if analysis is not None:
            lines += ["## Critical path and dependency analysis", "",
                      f"- Total estimated effort: {hours(analysis['total_effort_hours'])}",
                      f"- Remaining effort capacity: {hours(analysis['remaining_capacity_hours'])}",
                      f"- Unallocated effort reserve: {analysis['remaining_capacity_hours'] / validation['capacity_hours'] * 100:.2f}% of capacity",
                      f"- Ideal parallel duration (unlimited resources): {hours(analysis['ideal_parallel_hours'])}",
                      f"- One critical path: {' → '.join(plain(t) for t in analysis['critical_path'])}",
                      f"- Number of tied critical paths: {analysis['critical_path_count']}",
                      f"- All zero-slack tasks: {', '.join(plain(t) for t in analysis['critical_task_ids'])}",
                      "", "This is a dependency-only lower bound, not a calendar schedule or solo delivery duration.",
                      "", "| Task | Earliest start | Earliest finish | Slack | Critical |",
                      "|---|---:|---:|---:|---|"]
            for row in analysis["task_schedule"]:
                lines.append(f"| {plain(row['task_id'])} | {hours(row['earliest_start_hours'])} | "
                             f"{hours(row['earliest_finish_hours'])} | {hours(row['slack_hours'])} | "
                             f"{'Yes' if row['critical'] else 'No'} |")
            lines += ["", "### Parallel start opportunities", ""]
            lines += [f"- At {hours(group['start_hours'])}: {', '.join(plain(t) for t in group['task_ids'])}"
                      for group in analysis["parallel_start_groups"]] or ["None in the earliest-start schedule."]
            lines.append("")
        scope = result.get("scope_optimization")
        lines += ["## Scope optimization", ""]
        if scope is not None:
            lines += [f"- Original proposed effort: {hours(scope['original_effort_hours'])}",
                      f"- Protected dependency/feature closure: {hours(scope['protected_effort_hours'])}",
                      f"- Selected effort: {hours(scope['final_effort_hours'])}",
                      f"- Removed optional tasks: {', '.join(plain(t) for t in scope['removed_task_ids'])}",
                      f"- Newly deferred requirements: {', '.join(plain(r) for r in scope['newly_deferred_requirement_ids']) or 'None'}",
                      "", "Conservative capacity selection retained protected work and its prerequisites; estimates and dependencies were not rewritten. Review the selected scope and architecture before implementation.", ""]
        else:
            lines += ["No automatic capacity-driven task removal recorded for this accepted candidate.", ""]
        lines += ["## Deferred requirements", ""]
        lines += [f"- **{plain(d['requirement_id'])}:** {plain(d['reason'])}"
                  for d in result["deferred_requirements"]] or ["None."]
        lines += ["", "## Risk register and mitigation", "",
                  "Rule-based screening of the accepted scope. Qualitative likelihood and impact are advisory judgments, not measured probabilities or verified vulnerabilities.", ""]
        for risk in result.get("risk_register", []):
            lines += [f"### {plain(risk['id'])} — {plain(risk['category'])}", "",
                      f"- Risk: {plain(risk['description'])}",
                      f"- Likelihood: {plain(risk['likelihood'])}; impact: {plain(risk['impact'])}",
                      f"- Evidence: {plain(risk['evidence'])}",
                      f"- Assumption: {plain(risk['assumption'])}",
                      f"- Mitigation: {plain(risk['mitigation'])}",
                      f"- Related tasks: {', '.join(plain(t) for t in risk['task_ids'])}",
                      f"- Related scheduled requirements: {', '.join(plain(r) for r in risk['requirement_ids'])}", ""]
        if not result.get("risk_register"):
            lines += ["No risk screening recorded.", ""]
        lines += ["Mitigations are review recommendations, not new scheduled work or proof of security. Revalidate scope and estimates if adopting additional work.", ""]
        if result.get("critic_requested"):
            review = result.get("critic_review")
            if review:
                lines += ["## Independent Critic review", "", f"- Verdict: {plain(review['verdict'])}",
                          f"- Summary: {plain(review['summary'])}", ""]
                for finding in review["findings"]:
                    lines += [f"- **{plain(finding['severity'])}:** {plain(finding['issue'])}",
                              f"  - Recommendation: {plain(finding['recommendation'])}",
                              f"  - Tasks: {', '.join(plain(t) for t in finding['task_ids']) or 'Project-wide'}",
                              f"  - Requirements: {', '.join(plain(r) for r in finding['requirement_ids']) or 'Project-wide'}"]
                lines += ["", "Native model review of this exact validated candidate, not proof of correctness or security.", ""]
        lines += ["## Decisions", ""]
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
