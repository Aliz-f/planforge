"""Minimal terminal interface. All agent logic lives in run_plan."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

from planforge.config import load_settings
from planforge.clarification import MAX_ANSWER_CHARS, valid_answer
from planforge.orchestration import run_plan
from planforge.run_manager import RunManager, RunOptions, ManagerError
from planforge.journal import new_id
from planforge.journal_store import JournalStore
from planforge.memory import ProjectRepository, ProjectError
from planforge.rendering import render_markdown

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
    source.add_argument("--journal-list", action="store_true", help="List up to 100 most recent local journal runs as JSON without calling a model.")
    source.add_argument("--journal-show", metavar="RUN_ID", help="Export the redacted journal for a run as JSON, without calling a model.")
    source.add_argument("--project-list", action="store_true", help="List local projects as JSON without model calls.")
    source.add_argument("--project-create", metavar="ID", help="Explicitly create a local project via MCP.")
    source.add_argument("--project-show", metavar="ID", help="Read a project or historical revision as JSON.")
    p.add_argument("--project", metavar="ID", help="Select an existing project for native read-only planning.")
    p.add_argument("--project-name", help="Name for --project-create.")
    p.add_argument("--revision", type=int, help="Historical revision for --project-show.")
    p.add_argument("--save", action="store_true", help="Review the accepted selected-project plan and ask for explicit save consent.")
    p.add_argument("--retry-run", metavar="RUN_ID", help="Explicit fresh session linked to a finished unsuccessful run; supply --request or --sample again.")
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


async def _managed_plan(request,capacity,settings,*,critic_enabled=False,
                        capture_mode=None,interactive=False,retry_run=None,project_id=None,save_requested=False):
    options = RunOptions(capacity,critic_enabled,interactive,capture_mode,project_id)
    async with RunManager(settings,runner=run_plan) as manager:
        if manager.recovered:
            print(f"Recovered {len(manager.recovered)} interrupted managed run/session record(s); no automatic replay.",
                  file=sys.stderr)
        run_id = (manager.retry(retry_run,request,options,new_id()) if retry_run else
                  manager.start(request,options,new_id()))
        while True:
            _journal_notice(manager.status(run_id)["run"])
            observed = await manager.wait(run_id)
            result = observed.result
            if observed.run["run_id"] != run_id:
                print("Automatic recovery completed in linked run: "+observed.run["run_id"],file=sys.stderr)
                run_id = observed.run["run_id"]
            _journal_notice(observed.run)
            current = manager.status(run_id)
            if current is None or (current["control"] or {}).get("session_state")!="waiting_for_input":
                if save_requested and result["status"]=="complete":
                    print(render_markdown(result),file=sys.stderr)
                    print("Type SAVE to persist this exact accepted candidate, or press Enter to decline: ",
                          end="",file=sys.stderr,flush=True)
                    approved = sys.stdin.readline(16).rstrip("\r\n")=="SAVE"
                    operation = await manager.save_project_plan(run_id,approved=approved)
                    result = {**result,"persistence":operation}
                    result["markdown"] = render_markdown(result)
                return result
            print("\nClarification requested by PlanForge. Never enter credentials or sensitive information. Blank answer or EOF stops without another call.",file=sys.stderr)
            answers = []
            for i,question in enumerate(result["clarification_questions"],1):
                print(f"{i}. {question}\nYour answer: ",end="",file=sys.stderr,flush=True)
                line = sys.stdin.readline(MAX_ANSWER_CHARS+2)
                answer = line.strip()
                if (len(line.rstrip("\r\n"))>MAX_ANSWER_CHARS or not valid_answer(answer)
                        or (settings.api_key and settings.api_key in answer)):
                    print("\nClarification stopped (blank, oversized, invalid or sensitive answer).",file=sys.stderr)
                    return result
                answers.append(answer)
            run_id = manager.answer(run_id,answers,new_id())


async def _project_command(settings,args):
    # Read-only project inspection is independent of the execution lease and
    # never initializes the DB or recovers/interferes with another manager.
    if args.project_list or args.project_show is not None:
        try:
            repo = ProjectRepository.from_settings(settings,read_only=True)
            if args.project_list:
                return repo.list()
            return repo.get(args.project_show) if args.revision is None else repo.get_revision(args.project_show,args.revision)
        except ProjectError as exc:
            if args.project_list and exc.code=="not_found":
                return []
            raise ManagerError("Project list unavailable" if args.project_list else
                               "Project revision unavailable") from None
    async with RunManager(settings) as manager:
        return await manager.create_project(args.project_create,args.project_name,
                                            capture_mode=args.journal_mode)


def _operation_exit(operation):
    if operation["journal_status"]=="failed" or operation["status"] in ("unknown","error","cancelled"):
        return 1
    return 0 if operation["status"] in ("committed","not_authorized") else 2


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    journal_query = args.journal_list or args.journal_show is not None
    project_query = args.project_list or args.project_create is not None or args.project_show is not None
    if journal_query and args.retry_run is not None:
        print('ERROR: Explicit retry requires --request or --sample.',file=sys.stderr)
        return 2
    if ((journal_query or project_query) and (args.project is not None or args.save)
            or (journal_query or project_query) and (args.retry_run is not None or args.interactive or args.critic or args.capacity_hours is not None)
            or (journal_query or args.project_list or args.project_show is not None) and args.journal_mode is not None
            or (args.project_name is None)!=(args.project_create is None)
            or args.revision is not None and (args.project_show is None or args.revision<0)
            or args.save and args.project is None
            or args.project is not None and args.interactive):
        print("ERROR: Invalid project command combination; saving requires a selected project and explicit review.",file=sys.stderr)
        return 2
    if args.output is not None:
        try:
            _check_destination(args.output, "json" if journal_query or project_query else args.format)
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
        elif project_query:
            result = asyncio.run(_project_command(settings,args))
            output = json.dumps(result,ensure_ascii=True,indent=2,allow_nan=False)+"\n"
            exit_code = _operation_exit(result) if args.project_create is not None else 0
        else:
            print("Local journal capture enabled; do not enter secrets. Use --journal-mode metadata to omit message payloads.", file=sys.stderr)
            result = asyncio.run(_managed_plan(request,capacity,settings,
                critic_enabled=args.critic,capture_mode=args.journal_mode,
                interactive=args.interactive,retry_run=args.retry_run,
                project_id=args.project,save_requested=args.save))
            output = result["markdown"] if args.format == "markdown" else json.dumps(
                result, ensure_ascii=True, indent=2, allow_nan=False
            ) + "\n"
            exit_code = EXIT_CODES.get(result["status"], 1)
            if "persistence" in result:
                exit_code = _operation_exit(result["persistence"])
        # stdout is one document only. Export is an explicit user action,
        # never a model-selected path or a persistence/MCP operation.
        if args.output is not None:
            try:
                # Exclusive creation with owner-only permissions even under a
                # permissive umask; never overwrite existing files or symlinks.
                with open(args.output, "x", encoding="utf-8",
                          opener=lambda path, flags: os.open(path, flags, 0o600)) as handle:
                    handle.write(output)
            except OSError:
                print("ERROR: Could not write the requested new output file; a partial new file may remain. No existing file was overwritten.", file=sys.stderr)
                return 1
        print(output, end="")
        return exit_code
    except ManagerError as exc:
        print("ERROR: "+str(exc),file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except Exception:
        # Never echo exception strings: configuration/provider errors may carry secrets.
        print("ERROR: Planning could not run. Check local configuration and provider access.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
