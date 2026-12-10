"""Phase 04.1 shell. Only shared manager commands and trusted result rendering."""
from __future__ import annotations

import streamlit as st

from planforge.journal import new_id
from planforge.run_manager import RunOptions
from planforge.clarification import MAX_ANSWER_CHARS, valid_answer
from planforge.ui.workspace import get_process_workspace, WorkspaceError
from planforge.ui.inspector import render_inspector, replay_page
from planforge.ui.plan_views import render_plan
from planforge.ui.presentation import apply_style, TEMPLATES, heading
from planforge.ui.dashboard import dashboard
from planforge.ui.journey import journey
from planforge.ui.project_page import projects_page, history_page, save_controls, operation_notice

ACTIVE = frozenset(("queued","running","cancelling","finalizing"))
UNSUCCESSFUL = frozenset(("incomplete","failed","timed_out","cancelled","interrupted"))


def get_workspace():
    return get_process_workspace()


def _phase(snapshot):
    if snapshot is None:
        return "unavailable"
    state = snapshot["run"]["state"]
    control = (snapshot["control"] or {}).get("session_state")
    if snapshot.get("live_pending") and state not in ACTIVE:
        return "finalizing"
    if control=="waiting_for_input":
        return "waiting_for_input"
    if control=="recovering":
        return "running"
    if state=="incomplete" and control in ("cancelled","interrupted"):
        return control
    return state


def _initialize():
    for key,value in {"pf_run":None,"pf_pending":None,"pf_phase":"idle",
                      "pf_error":None,"pf_notice":None,"pf_operation":None}.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _command(workspace,action,*args):
    if st.session_state.pf_pending is not None:
        return
    try:
        # Keep one future per explicit click. Fragment reruns only observe;
        # never create a new command while the outcome is unresolved.
        st.session_state.pf_pending = (action,workspace.submit(action,*args))
        st.session_state.pf_error = None
    except WorkspaceError as exc:
        st.session_state.pf_error = str(exc)
    st.rerun()


def _settle():
    pending = st.session_state.pf_pending
    if pending is None or not pending[1].done():
        return False
    action,future = pending
    st.session_state.pf_pending = None
    try:
        result = future.result()
        if action in ("start","retry","answer"):
            st.session_state.pf_run = result
            st.session_state.pf_phase = "queued"
        elif action in ("create_project","save_project","journal_delete","journal_purge"):
            st.session_state.pf_operation = result
            if action=="create_project" and result.get("status")=="committed":
                st.session_state.pf_next_project = result["project_id"]
            if action=="journal_delete" and result.get("deleted") and result["run_id"]==st.session_state.pf_run:
                st.session_state.pf_run = None
                st.session_state.pf_phase = "idle"
        elif action=="cancel":
            st.session_state.pf_notice = "Cancellation requested; upstream work may continue."
    except WorkspaceError as exc:
        st.session_state.pf_error = str(exc)
    except Exception:
        st.session_state.pf_error = "Command outcome unavailable. Inspect the local journal before retrying."
    return True


def _snapshot(workspace):
    if st.session_state.pf_run is None:
        return None
    return workspace.query("snapshot",st.session_state.pf_run)


def _status_panel(workspace):
    if _settle():
        st.rerun(scope="app")
    if st.session_state.pf_pending is not None:
        st.info("Submitting the requested operation…")
    try:
        data = _snapshot(workspace)
    except WorkspaceError as exc:
        st.warning(str(exc))
        return
    if data is None:
        if st.session_state.pf_run is not None:
            st.warning("This run is unavailable in the retained journal.")
            if st.session_state.pf_phase!="unavailable":
                st.session_state.pf_phase="unavailable"
                st.rerun(scope="app")
        else:
            st.info("No run selected. Enter a project request and start planning.")
        return
    state = _phase(data)
    if state!=st.session_state.pf_phase:
        st.session_state.pf_phase=state
        st.rerun(scope="app")
    row = data["run"]
    result=data["result"]
    accepted=state=="completed" and result is not None and result.get("status")=="complete" and result.get("validation",{}).get("valid") is True and row["journal_status"]!="failed"
    journey(state,selected_project=row["project_id"] is not None,accepted=accepted,
            recorded=result is None and state=="completed" and row.get("outcome")=="complete")
    st.subheader("Your planning session")
    st.caption(("Project: "+row["project_id"] if row["project_id"] else "Standalone plan")+" · Run "+row["run_id"][:12])
    with st.expander("Execution identifiers"):
        st.text("Run ID: "+row["run_id"])
    if row["parent_run_id"]:
        st.caption("Linked predecessor: "+row["parent_run_id"])
    a,b,c = st.columns(3)
    a.metric("Run state",state.replace("_"," ").title())
    elapsed = data["elapsed_ms"]
    b.metric("Elapsed", "Unavailable" if elapsed is None else f"{elapsed/1000:.1f} s")
    c.metric("Capture",row["capture_mode"].title())
    with st.expander("Execution limits & diagnostic status"):
        st.caption("Provider turn: "+row["state"]+" · Session: "+str((data["control"] or {}).get("session_state") or "Unavailable")+" · Journal: "+str(row["journal_status"]))
        limits = row.get("settings_snapshot") or {}
        st.caption("Configured per-run limits: "+str(limits.get("max_tool_calls","Unavailable"))+
                   " tools · "+str(limits.get("max_model_turns","Unavailable"))+" model turns")
        summary = row.get("summary") or {}
        metrics = summary.get("metadata",summary).get("metrics") or {}
        if metrics:
            counters = metrics.get("runtime_counters") or {}
            tools = counters.get("charged_tool_calls")
            turns = counters.get("charged_model_turns")
            st.caption("Recorded tool requests: "+str(metrics.get("tool_requests","Unavailable"))+
                       " · Model turns: "+str(metrics.get("model_turns","Unavailable")))
            if (isinstance(tools,int) and isinstance(turns,int) and
                    isinstance(limits.get("max_tool_calls"),int) and isinstance(limits.get("max_model_turns"),int)):
                st.caption("Remaining native tool budget: "+str(max(0,limits["max_tool_calls"]-tools))+
                           " · Model turn budget: "+str(max(0,limits["max_model_turns"]-turns)))
        elif state in ACTIVE:
            st.caption("Live observed counters and recorded limits are available in the inspector below.")
    result = data["result"]
    pending = st.session_state.pf_pending is not None
    if state in ACTIVE or state=="waiting_for_input":
        if st.button("Cancel run" if state!="waiting_for_input" else "Cancel clarification",
                     key="pf_cancel",disabled=pending or state in ("cancelling","finalizing")):
            _command(workspace,"cancel",row["run_id"])
    if state in ACTIVE:
        render_inspector(workspace,row["run_id"],namespace="live")
    if state in ACTIVE:
        st.info("Execution is managed by the shared runtime. Status refreshes automatically.")
        return
    if state=="waiting_for_input":
        questions = (result or {}).get("clarification_questions",[])
        if not questions:
            st.warning("Clarification questions are not available in this live session.")
            return
        st.subheader("Clarification required")
        with st.form("pf_answers_"+row["run_id"]):
            answers = []
            for index,question in enumerate(questions):
                st.text(question)
                answers.append(st.text_input(f"Answer {index+1}",max_chars=MAX_ANSWER_CHARS,
                                             key=f"pf_answer_{row['run_id']}_{index}"))
            submitted = st.form_submit_button("Continue planning",disabled=pending)
        if submitted:
            if not all(valid_answer(answer) for answer in answers):
                st.warning("Answer every question using nonempty single-line text.")
            else:
                _command(workspace,"answer",row["run_id"],answers,new_id())
        return
    if result is None:
        st.info("This is a retained execution. Review its recorded roadmap and evidence below; it has no live save permission.")
        render_inspector(workspace,row["run_id"],namespace="live",prefer_result=True)
        return
    st.subheader("Planning result")
    if row["journal_status"]=="failed":
        st.error("Journal capture failed. Do not treat this as an accepted plan.")
        render_inspector(workspace,row["run_id"],namespace="live")
        return
    if state=="completed" and result["status"]=="complete" and result["validation"]["valid"]:
        st.success("Planning completed with the required structural and execution checks.")
        val = result["validation"]
        a,b = st.columns(2)
        a.metric("Estimated effort",f"{val['total_hours']} h")
        b.metric("Available capacity",f"{val['capacity_hours']} h")
        render_plan(result,namespace="live-"+row["run_id"])
        if row["project_id"] is not None:
            save_controls(data,workspace,_command)
    else:
        st.warning("No accepted plan is available for this execution.")
        st.text(result["reason"])
        st.text(result["next_action"])
        for error in result["validation"]["errors"]:
            st.text(error)
    st.divider()
    with st.expander("How this plan was generated · execution details",expanded=False):
        render_inspector(workspace,row["run_id"],namespace="live")


def main():
    st.set_page_config(page_title="PlanForge",page_icon="🛠",layout="wide")
    _initialize()
    apply_style()

    try:
        workspace = get_workspace()
    except (WorkspaceError,ValueError):
        st.error("Cannot initialize PlanForge. Verify local configuration and close any other execution manager using this workspace.")
        return
    _settle()
    # Apply navigation changes before widget creation; fragment reruns must
    # not mutate an already instantiated widget's value.
    for source,target in (("pf_next_project","pf_project"),("pf_next_page","pf_page"),
                          ("pf_next_request","pf_request_text"),("pf_next_replay","pf_replay_run"),
                          ("pf_next_capacity","pf_capacity"),("pf_next_saved_project","project-workspace")):
        if source in st.session_state:
            st.session_state[target] = st.session_state.pop(source)
    if st.session_state.pf_error:
        st.error(st.session_state.pf_error)
    if st.session_state.pf_notice:
        st.info(st.session_state.pf_notice)
    operation_notice(st.session_state.pf_operation)
    if st.session_state.pf_operation and st.button("Dismiss operation notice",key="pf_dismiss_operation"):
        st.session_state.pf_operation=None
        st.rerun()
    settings = workspace.settings
    pending = st.session_state.pf_pending is not None
    phase = st.session_state.pf_phase
    locked = pending or phase in ACTIVE or phase=="waiting_for_input"
    with st.sidebar:
        st.title("PlanForge",anchor=False)
        st.caption("Software planning studio")
        nav_labels={"Planner":"Plan a project","Overview":"Workspace overview","Projects":"Saved projects",
                    "Run history":"Past runs","Execution inspector":"Execution details","Help & settings":"Help & settings"}
        page = st.radio("Navigation",list(nav_labels),format_func=nav_labels.get,key="pf_page")
        st.divider()
        st.caption("YOUR WORKSPACE")
        st.caption("Current run: "+(st.session_state.pf_run[:12] if st.session_state.pf_run else "None"))
        st.caption("Provider configured" if settings.api_key else "Provider setup required")
        st.caption("Projects = saved plans · History = past executions")
        if page!="Planner" and st.session_state.pf_run:
            if st.button("Return to current plan",width="stretch"):
                st.session_state.pf_next_page="Planner"
                st.rerun()
        if page=="Planner" and not locked:
            try:
                recent = workspace.query("runs")
            except WorkspaceError:
                recent = []
                st.caption("Retained run list unavailable.")
            if recent:
                summaries = {row["run_id"]:row for row in recent}
                selected = st.selectbox("Open a retained run",list(summaries),
                    format_func=lambda rid:rid[:12]+" · "+summaries[rid]["state"],
                    key="pf_open_run")
                if st.button("Open run",key="pf_open"):
                    st.session_state.pf_run = selected
                    st.session_state.pf_phase = "queued"  # refresh actual state before enabling controls
                    st.session_state.pf_notice = None
                    st.session_state.pf_error = None
                    st.rerun()
    if pending and page!="Planner":
        def pending_panel():
            if _settle():
                st.rerun(scope="app")
            st.info("Operation in progress. Do not submit it again.")
        st.fragment(run_every=0.5)(pending_panel)()
        return
    if page=="Overview":
        dashboard(workspace)
        return
    if page=="Projects":
        projects_page(workspace,_command,locked=locked)
        return
    if page=="Run history":
        history_page(workspace,_command,locked=locked)
        return
    if page=="Execution inspector":
        replay_page(workspace)
        return
    if page=="Help & settings":
        st.header("Help & settings")
        st.caption("How the planning workspace fits together")
        journey("idle")
        st.write("Create a project first if you want to keep revisions. A standalone plan is useful for exploration and export. The execution inspector explains how a plan was produced; run history contains diagnostic records, not saved projects.")
        st.write("The planner uses the shared native Supervisor, Architect, Planner and optional Critic. The UI never grants model write access.")
        a,b,c,d=st.columns(4)
        a.metric("Run timeout",f"{settings.run_timeout_seconds} s")
        b.metric("Tool budget",settings.max_tool_calls)
        c.metric("Model turns",settings.max_model_turns)
        d.metric("Capture policy",settings.journal_mode.title())
        st.write("Configure provider settings locally in .env and restart the application. Do not enter credentials or private secrets in requests. Closing a browser tab does not cancel a run; reopen a retained run in the Planner to inspect its current status or cancel an active local session.")
        return
    try:
        projects = workspace.query("projects")
    except WorkspaceError as exc:
        projects = []
        st.warning(str(exc))
    st.title("Planning studio",anchor=False)
    st.caption("Create a roadmap, review it, and keep it as a project revision or download it.")
    labels = {row["id"]:f"{row['name']} · revision {row['revision']}" for row in projects}
    choices = [None,*labels]
    if st.session_state.get("pf_project") not in choices:
        st.session_state.pf_project = None
    project = st.selectbox("Project",choices,format_func=lambda p:labels[p] if p is not None else "New plan (not saved)",
                           key="pf_project",disabled=locked)
    if project is not None:
        st.caption("Planning against the current saved revision. Existing requirements and architectural decisions are preserved.")
    else:
        st.caption("Standalone mode: no project memory or save permission. Create a project first if you want persistent revisions.")
        if not locked and st.button("Create or choose a saved project",key="pf_go_projects"):
            st.session_state.pf_next_page="Projects"
            st.rerun()
    if st.session_state.pf_run is not None and not locked:
        if st.button("Start a fresh planning request",key="pf_fresh"):
            # Navigation only: leave prior journal and manager receipt untouched.
            st.session_state.pf_run=None
            st.session_state.pf_phase="idle"
            st.session_state.pf_next_request=""
            st.rerun()
    if st.session_state.pf_run is None:
        journey("idle",selected_project=project is not None)
    if not settings.api_key:
        st.warning("Configure LEHMUS_API_KEY locally in .env to enable planning.")
    if settings.api_mode!="chat_completions":
        st.warning("Select the validated Chat Completions mode in .env.")
    request_panel=st.expander("Planning request · goal and constraints",expanded=not locked and (st.session_state.pf_run is None or phase in UNSUCCESSFUL))
    with request_panel:
        st.caption("Describe the outcome, mandatory requirements and constraints. Starting a run never saves a project.")
        if not locked and project is None:
            a,b=st.columns([3,1])
            template = a.selectbox("Example request",list(TEMPLATES),key="pf_template")
            if b.button("Load template",key="pf_load_template",width="stretch"):
                request_text,hours = TEMPLATES[template]
                st.session_state.pf_next_request=request_text[:settings.max_input_chars]
                st.session_state.pf_next_capacity=float(hours)
                st.rerun()
            st.caption("Loading an example changes the draft and capacity only.")
        with st.form("pf_request"):
            request = st.text_area("Project goal, mandatory features and constraints",
                max_chars=settings.max_input_chars,height=200,disabled=locked,key="pf_request_text",
                placeholder="Describe the software you want to build and its constraints.")
            capacity = st.number_input("Available effort (hours)",min_value=0.1,value=30.0,
                                       step=1.0,disabled=locked,key="pf_capacity")
            a,b = st.columns(2)
            critic = a.checkbox("Require independent Critic review",disabled=locked,key="pf_critic")
            interactive = b.checkbox("Allow clarification questions",disabled=locked or project is not None,key="pf_interactive")
            modes = ["metadata"] if settings.journal_mode=="metadata" else ["detailed","metadata"]
            mode = st.selectbox("Journal capture",modes,disabled=locked,key="pf_capture")
            st.caption("Detailed capture stores redacted project text locally. Metadata omits message/artifact payloads. Critic adds an independent review; selected projects always use additive continuation.")
            disabled = locked or not settings.api_key or settings.api_mode!="chat_completions"
            a,b = st.columns(2)
            start = a.form_submit_button("Start planning",type="primary",disabled=disabled)
            retry = b.form_submit_button("Retry selected run",disabled=disabled or phase not in UNSUCCESSFUL)
    if start or retry:
        options = RunOptions(capacity_hours=capacity,critic_enabled=critic,
                             interactive=interactive and project is None,capture_mode=mode,project_id=project)
        st.session_state.pf_notice = None
        if retry:
            _command(workspace,"retry",st.session_state.pf_run,request,options,new_id())
        else:
            _command(workspace,"start",request,options,new_id())
    st.divider()
    # Poll only the active/pending panel, not the user's draft form.
    # A phase transition triggers one full rerun to update disabled controls.
    panel = st.fragment(run_every=1.0 if locked else None)(_status_panel)
    panel(workspace)
