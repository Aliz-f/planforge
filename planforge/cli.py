"""Minimal terminal interface. All agent logic lives in run_plan."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

from planforge.config import load_settings
from planforge.clarification import MAX_ROUNDS, MAX_ANSWER_CHARS, valid_answer
from planforge.orchestration import run_plan
from planforge.observed import run_observed_plan
from planforge.journal import new_id
from planforge.journal_store import JournalStore

SAMPLE_REQUEST = (
    "Plan a small Python web task manager for a solo developer. "
    "Must include user authentication and task create/read/update/delete, "
    "basic input validation and tests. Notifications are optional. "
    "Prefer a simple architecture and local development."
)
SAMPLE_CAPACITY = 30.0
EXIT_CODES = {"complete": 0, "incomplete": 2, "infeasible": 2, "error": 1}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="PlanForge: bounded native AI software project planning.")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--request", help="Project description (never include credentials).")
    source.add_argument("--sample", action="store_true", help="Run the real planner on a synthetic task-manager request; default capacity 30 hours.")
    source.add_argument("--journal-list", action="store_true", help="List local journal runs as JSON without calling a model.")
    source.add_argument("--journal-show", metavar="RUN_ID", help="Export the redacted journal for a run as JSON, without calling a model.")
    p.add_argument("--journal-mode", choices=("detailed","metadata"), help="Capture policy; operator metadata policy cannot be overridden.")
    p.add_argument("--capacity-hours", type=float, help="Available effort in hours; required for a complete custom request.")
    p.add_argument("--interactive", action="store_true", help="Let the supervisor ask focused questions before planning (up to two answered rounds).")
    p.add_argument("--critic", action="store_true", help="Require independent native Critic review of the final candidate.")
    p.add_argument("--format", choices=("markdown", "json"), default="markdown",
                   help="Output format; JSON includes the rendered Markdown and observed trace.")
    p.add_argument("--output", type=Path, help="Explicit new .md or .json file; never overwrite. Parent directory must exist.")
    return p


def _check_destination(path: Path, output_format: str) -> None:
    suffix = ".md" if output_format == "markdown" else ".json"
    if path.suffix.lower() != suffix:
        raise ValueError("Wrong output extension")
    if path.exists() or path.is_symlink() or not path.parent.is_dir():
        raise ValueError("Output must be a new file in an existing directory")


def _journal_notice(run):
    suffix = " (terminal persistence unverified)" if run.get("terminal_persisted") is False else ""
    print("Journal run: " + run["run_id"] + " [" + run["journal_status"] + "]" + suffix, file=sys.stderr)


async def _interactive_plan(request, capacity, settings, critic_enabled=False, capture_mode=None):
    history = []
    session_id, parent_run_id = new_id(), None
    store = JournalStore.from_settings(settings)
    while True:
        observed = await run_observed_plan(request, None, False, settings, capacity_hours=capacity,
                                clarification_history=history, critic_enabled=critic_enabled,
                                store=store, session_id=session_id, parent_run_id=parent_run_id,
                                attempt=len(history)+1, capture_mode=capture_mode, runner=run_plan,
                                on_created=_journal_notice)
        result = observed.result
        _journal_notice(observed.run)
        parent_run_id = observed.run["run_id"]
        questions = result["clarification_questions"]
        if result["status"] != "incomplete" or not questions or len(history) >= MAX_ROUNDS:
            return result
        print("\nClarification requested by PlanForge. Never enter credentials or sensitive information. Blank answer or EOF stops without another call.", file=sys.stderr)
        answers = []
        for i, question in enumerate(questions, 1):
            print(f"{i}. {question}\nYour answer: ", end="", file=sys.stderr, flush=True)
            line = sys.stdin.readline(MAX_ANSWER_CHARS + 2)
            answer = line.strip()
            if (len(line.rstrip("\r\n")) > MAX_ANSWER_CHARS or not valid_answer(answer)
                    or (settings.api_key and settings.api_key in answer)):
                print("\nClarification stopped (blank, oversized, invalid or sensitive answer).", file=sys.stderr)
                return result
            answers.append({"question": question, "answer": answer})
        history = [*history, answers]


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    journal_query = args.journal_list or args.journal_show is not None
    if args.output is not None:
        try:
            _check_destination(args.output, "json" if journal_query else args.format)
        except (ValueError, OSError):
            print("ERROR: Choose a new output file with the correct extension in an existing directory.", file=sys.stderr)
            return 2
    request = SAMPLE_REQUEST if args.sample else args.request
    capacity = SAMPLE_CAPACITY if args.sample and args.capacity_hours is None else args.capacity_hours
    try:
        settings = load_settings()
        if journal_query:
            store = JournalStore.from_settings(settings)
            result = store.list_runs() if args.journal_list else store.export_run(args.journal_show)
            output = json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
            exit_code = 0
        else:
            print("Local journal capture enabled; do not enter secrets. Use --journal-mode metadata to omit message payloads.", file=sys.stderr)
            if args.interactive:
                result = asyncio.run(_interactive_plan(request, capacity, settings, args.critic, args.journal_mode))
            else:
                observed = asyncio.run(run_observed_plan(request, None, False, settings,
                    capacity_hours=capacity, critic_enabled=args.critic,
                    capture_mode=args.journal_mode, runner=run_plan, on_created=_journal_notice))
                result = observed.result
                _journal_notice(observed.run)
            output = result["markdown"] if args.format == "markdown" else json.dumps(
                result, ensure_ascii=True, indent=2, allow_nan=False
            ) + "\n"
            exit_code = EXIT_CODES.get(result["status"], 1)
        # stdout is one document only. Export is an explicit user action,
        # never a model-selected path or a persistence/MCP operation.
        if args.output is not None:
            try:
                with args.output.open("x", encoding="utf-8") as handle:
                    handle.write(output)
            except OSError:
                print("ERROR: Could not create the requested output file; no existing file was overwritten.", file=sys.stderr)
                return 1
        print(output, end="")
        return exit_code
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except Exception:
        # Never echo exception strings: configuration/provider errors may carry secrets.
        print("ERROR: Planning could not run. Check local configuration and provider access.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
