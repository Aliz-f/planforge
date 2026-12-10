"""Streamlit views of stored, redacted execution; no agent or persistence actions."""
from __future__ import annotations

import streamlit as st

from planforge.ui.inspection import (JournalView, TERMINAL, MESSAGE_KINDS, TOOL_KINDS,
    FEEDBACK_KINDS, USAGE_KEYS, mapping, payload, filtered, observed_spans, graph_dot,
    observed_metrics, comparable_artifacts, artifact_diff, historical_result, journal_bytes, journal_jsonl)
from planforge.ui.workspace import WorkspaceError
from planforge.ui.presentation import span_timing
from planforge.ui.journey import render_roles
from planforge.ui.plan_views import render_plan

PAGE_SIZE = 12


def _value(value):
    # Journal text is untrusted. Do not execute Markdown/HTML or turn it into
    # a widget identifier, path, URL, command or model instruction.
    if isinstance(value,(dict,list)):
        st.json(value,expanded=False)
    elif value is None:
        st.caption("Unavailable")
    else:
        st.text(str(value))


def _number(value):
    return str(value) if type(value) is int else "Unavailable"


def _event_title(e):
    return f"#{e['seq']} · {e['kind']} · {e['actor']} · {e['status']}"


def _events(view,namespace,allowed=None):
    rows = [e for e in view.events if allowed is None or e["kind"] in allowed]
    if not rows:
        st.info("No matching events recorded so far.")
        return
    a,b,c = st.columns(3)
    actors = a.multiselect("Actor",sorted({e["actor"] for e in rows}),key=namespace+"-actors")
    kinds = b.multiselect("Event kind",sorted({e["kind"] for e in rows}),key=namespace+"-kinds")
    statuses = c.multiselect("Event status",sorted({e["status"] for e in rows}),key=namespace+"-statuses")
    search = st.text_input("Search recorded events",max_chars=200,key=namespace+"-search")
    rows = filtered(rows,actors=actors,kinds=kinds,statuses=statuses,search=search)
    st.caption(f"{len(rows)} matching recorded events · sequence order")
    if not rows:
        return
    last = max(1,(len(rows)+PAGE_SIZE-1)//PAGE_SIZE)
    # Separate page selector per view/run; clamp when filters shrink.
    key = namespace+"-page"
    if key in st.session_state and st.session_state[key]>last:
        st.session_state[key] = last
    page = st.number_input("Event page",min_value=1,max_value=last,step=1,key=key)
    for e in rows[(page-1)*PAGE_SIZE:page*PAGE_SIZE]:
        # Titles contain only controlled event metadata; untrusted tool labels
        # and visible model content are displayed as inert text/JSON.
        with st.expander(_event_title(e)):
            st.text(f"{e['timestamp_utc']} · {e['elapsed_ms']} ms")
            st.caption(f"Redactions: {e['redactions']} · Omissions: {e['omissions']}")
            st.text("Span: "+str(e.get("span_id") or "Unavailable")+
                    " · Parent: "+str(e.get("parent_span_id") or "Unavailable"))
            _value(e["payload"])


def _overview(view):
    render_roles(view)
    spans = observed_spans(view.events,terminal=view.run["state"] in TERMINAL and not view.more)
    st.caption("Observed agent and native tool spans only. An absent role/tool is not evidence that it ran.")
    if not spans:
        st.info("No agent or tool start events recorded.")
    else:
        st.graphviz_chart(graph_dot(spans),width="stretch")
        with st.expander("Technical span records"):
            st.dataframe([{"Sequence":s["seq"],"Actor":s["actor"],"Activity":s["label"],
                       "Type":s["kind"],"Observed state":s["status"],
                       "Duration (ms)":s["duration_ms"],"Dispatched":s["dispatched"]}
                      for s in spans],hide_index=True,width="stretch")
    m = observed_metrics(view.run,view.events,partial=view.more or view.run["journal_status"] in ("failed","partial"))
    metrics = m["metrics"]
    st.caption(m["source"])
    a,b,c = st.columns(3)
    a.metric("Agent invocations",_number(metrics.get("agent_invocations")))
    b.metric("Tool requests",_number(metrics.get("tool_requests")))
    c.metric("Model turns",_number(metrics.get("model_turns")))
    st.caption("A tool request or start is not an accepted native return. Open Activity for the exact event history.")
    timings=span_timing(view.events)
    st.subheader("Observed execution timeline")
    if timings:
        st.vega_lite_chart(spec={"data":{"values":timings},"mark":"bar","height":{"step":22},
            "encoding":{"y":{"field":"Activity","type":"nominal","sort":{"field":"Start","order":"ascending"}},
            "x":{"field":"Start","type":"quantitative","title":"Elapsed seconds"},
            "x2":{"field":"End"},"color":{"field":"Status","type":"nominal"},
            "tooltip":[{"field":k} for k in ("Activity","Start","End","Status")]}},width="stretch")
        st.caption("Matched observed start/end spans only; nested intervals can overlap.")
    else:
        st.caption("No completed span intervals observed.")


def _metrics(view):
    info = observed_metrics(view.run,view.events,partial=view.more or view.run["journal_status"] in ("failed","partial"))
    m = info["metrics"]
    st.caption(info["source"]+" · missing values are unavailable, not zero.")
    totals = mapping(m.get("token_usage"))
    a,b,c = st.columns(3)
    for col,name,key in zip((a,b,c),("Input tokens","Output tokens","Total tokens"),USAGE_KEYS):
        col.metric(name,_number(totals.get(key)))
    st.subheader("Reported token usage by response")
    usage=[]
    for e in view.events:
        if e["kind"]=="model_response":
            for k,v in mapping(payload(e).get("usage")).items():
                if k in USAGE_KEYS[:2] and type(v) is int:
                    usage.append({"Sequence":e["seq"],"Actor":e["actor"],"Field":k,"Tokens":v})
    if usage:
        st.vega_lite_chart(spec={"data":{"values":usage},"mark":"bar","height":220,
            "encoding":{"x":{"field":"Sequence","type":"ordinal"},"y":{"field":"Tokens","type":"quantitative"},
            "color":{"field":"Field","type":"nominal"},"tooltip":[{"field":k} for k in ("Sequence","Actor","Field","Tokens")]}},width="stretch")
    else:
        st.caption("No per-response token values retained.")
    coverage = mapping(m.get("usage_coverage"))
    subtotals = mapping(m.get("usage_observed_subtotal"))
    st.table([{"Usage field":k,"Observed subtotal":_number(subtotals.get(k)),
               "Reported turns":_number(mapping(coverage.get(k)).get("observed_turns")),
               "Total turns":_number(mapping(coverage.get(k)).get("total_turns"))} for k in USAGE_KEYS])
    keys = ("agent_invocations","agent_ends","agent_errors","model_turns","model_responses",
            "model_errors","tool_requests","tool_admitted","tool_dispatched","tool_native_returned",
            "tool_accepted","tool_ok","tool_error","tool_blocked","transport_attempts","transport_retries",
            "transport_errors","validation_callbacks","validations_ok","validations_error",
            "planner_publications","planner_publication_rejections","specialist_artifact_rejections",
            "wall_duration_ms")
    st.table([{"Counter":key,"Recorded value":_number(m.get(key))} for key in keys])
    settings = mapping(view.run.get("settings_snapshot"))
    counters = mapping(m.get("runtime_counters"))
    final = info["source"]=="Recorded summary"
    for label,charge,cap in (("Native tool","charged_tool_calls","max_tool_calls"),
                              ("Model turn","charged_model_turns","max_model_turns")):
        used,budget = counters.get(charge),settings.get(cap)
        st.text(f"{label} charge: {_number(used)} / {_number(budget)}")
        if final and type(used) is int and type(budget) is int:
            st.caption(f"Remaining recorded {label.lower()} budget: {max(0,budget-used)}")
            if budget>0:
                st.progress(min(1.0,max(0.0,used/budget)),text=f"{used} of {budget} charged")
        elif not final:
            st.caption("Last observed charge only; exact remaining budget is unavailable until recorded.")
    with st.expander("Recorded settings and session limits"):
        _value(settings)
    with st.expander("Recorded runtime and session usage"):
        _value({"runtime_counters":m.get("runtime_counters"),"session_usage":m.get("session_usage")})


def _artifacts(view,namespace):
    if not view.artifacts:
        st.info("No artifacts recorded.")
        return
    st.caption("An accepted intermediate artifact is not a final accepted plan. All records are diagnostic.")
    labels = {a["artifact_id"]:f"#{a['seq']} · {a['kind']} · {a['validation_status']}" for a in view.artifacts}
    selected = st.selectbox("Recorded artifact",list(labels),format_func=labels.get,key=namespace+"-artifact")
    a = next(a for a in view.artifacts if a["artifact_id"]==selected)
    st.caption(f"Redactions: {a['redactions']} · Omissions: {a['omissions']}")
    _value(a["payload"])
    candidates = comparable_artifacts(view.artifacts)
    if len(candidates)<2:
        return
    kinds = sorted({a["kind"] for a in candidates if sum(b["kind"]==a["kind"] for b in candidates)>1})
    if not kinds:
        return
    st.subheader("Compare recorded artifacts")
    kind = st.selectbox("Artifact kind",kinds,key=namespace+"-diff-kind")
    rows = [a for a in candidates if a["kind"]==kind]
    ids = {a["artifact_id"]:a for a in rows}
    left,right = st.columns(2)
    before = left.selectbox("Before",list(ids),format_func=labels.get,key=namespace+"-before-"+kind)
    after = right.selectbox("After",list(ids),index=len(ids)-1,format_func=labels.get,key=namespace+"-after-"+kind)
    st.caption("Diff of stored redacted payloads, not an inferred revision or proof of approval.")
    st.code(artifact_diff(ids[before],ids[after]),language="diff")


def _result(view,scope):
    artifact = historical_result(view)
    if artifact is None:
        st.info("Recorded result unavailable or not yet retained.")
        return
    st.caption("Historical diagnostic record only — no live acceptance receipt, save permission or replay.")
    row = view.run
    data = mapping(artifact["payload"])
    if (row["state"]=="completed" and row["journal_status"]!="failed"
            and artifact["validation_status"]=="accepted" and data.get("status")=="complete"
            and mapping(data.get("validation")).get("valid") is True
            and not artifact["omissions"]):
        st.caption("Recorded completed plan (redacted)")
        # A visible stored result remains diagnostic, never a save grant.
        # Older or redacted records may not match the current view contract.
        required=("tasks","requirements","architecture","markdown","validation")
        if all(k in data for k in required) and isinstance(data["tasks"],list) and isinstance(data["requirements"],list):
            try:
                render_plan(data,namespace=scope+"-recorded",recorded=True)
            except (KeyError,TypeError,ValueError):
                st.warning("Some visual fields are unavailable in this recorded copy.")
        else:
            st.caption("Structured roadmap unavailable for this record.")
    else:
        st.info("No complete visible accepted result in this record.")
    with st.expander("Recorded result data"):
        _value(artifact["payload"])


def render_inspector(workspace,run_id,*,namespace="inspect",prefer_result=False):
    st.subheader("How the plan was generated")
    cache_key = "pf_inspection_view"
    current = st.session_state.get(cache_key)
    if not isinstance(current,JournalView) or current.run_id!=run_id:
        current = JournalView(run_id)
        st.session_state[cache_key] = current
    try:
        current.refresh(workspace.query)
    except (WorkspaceError,ValueError):
        st.warning("Journal inspection unavailable. No new execution was started.")
        return
    if current.run is None:
        st.warning("Selected journal record is unavailable or expired.")
        return
    row = current.run
    st.caption(f"Run {run_id} · {row['state']} · {row['capture_mode']} · journal {row['journal_status']}")
    if row.get("parent_run_id"):
        st.text("Linked predecessor: "+row["parent_run_id"])
    if row["capture_mode"]=="metadata":
        st.info("Metadata-only capture: message and artifact contents were not retained.")
    if row["journal_status"] in ("failed","partial"):
        st.warning("Journal capture is incomplete. Missing events or payloads cannot be reconstructed.")
    st.caption(f"{len(current.events)} retained events loaded · {len(current.artifacts)} artifacts · cursor {current.cursor}")
    if current.more:
        st.caption("More retained events are available. Load the next bounded batch.")
        if st.button("Load more events",key=namespace+"-more-"+run_id):
            st.rerun(scope="app")
    scope = namespace+"-"+run_id
    options=["Overview","Recorded result","Activity","Conversations","Tools","Feedback & revisions","RAG evidence","Metrics","Export"]
    if prefer_result and historical_result(current) is not None:
        options=["Recorded result",*([x for x in options if x!="Recorded result"])]
    page = st.radio("Inspector view",options,horizontal=True,key=scope+"-view")
    if page=="Overview":
        _overview(current)
    elif page=="Activity":
        _events(current,scope+"-activity")
    elif page=="Conversations":
        _events(current,scope+"-messages",MESSAGE_KINDS)
    elif page=="Tools":
        _events(current,scope+"-tools",TOOL_KINDS)
    elif page=="Feedback & revisions":
        _events(current,scope+"-feedback",FEEDBACK_KINDS)
        _artifacts(current,scope)
    elif page=="RAG evidence":
        rows = [e for e in current.events if payload(e).get("tool_name")=="search_knowledge"]
        st.caption("Actual retrieval events and tool outputs; citation membership is not semantic correctness.")
        if rows:
            for e in rows:
                with st.expander(_event_title(e)):
                    _value(e["payload"])
        else:
            st.info("No retrieval event observed in the loaded record.")
        artifact = historical_result(current)
        if artifact is not None:
            st.caption("Cited sources recorded in final result")
            _value(mapping(artifact["payload"]).get("knowledge_sources"))
    elif page=="Metrics":
        _metrics(current)
    elif page=="Recorded result":
        _result(current,scope)
    else:
        st.warning("Redacted journals may still contain private project text. Download only to trusted local storage.")
        if row["state"] not in TERMINAL:
            st.info("Journal export is available after this run reaches a terminal state.")
        elif st.button("Prepare redacted journal",key=scope+"-prepare"):
            try:
                exported = workspace.query("journal_export",run_id)
                st.download_button("Download journal JSON",journal_bytes(exported),
                    file_name=f"journal-{run_id}.json",mime="application/json",key=scope+"-download",on_click="ignore")
                st.download_button("Download journal JSONL",journal_jsonl(exported),
                    file_name=f"journal-{run_id}.jsonl",mime="application/x-ndjson",key=scope+"-jsonl",on_click="ignore")
                st.download_button("Download run summary JSON",journal_bytes(exported["run"]),
                    file_name=f"summary-{run_id}.json",mime="application/json",key=scope+"-summary",on_click="ignore")
            except WorkspaceError:
                st.warning("Journal export unavailable.")


def replay_page(workspace):
    st.header("Explore an execution")
    st.caption("Open a previous planning session to review its roadmap or see how the agents produced it. No model call is made.")
    try:
        rows = workspace.query("journal_runs")
    except WorkspaceError:
        st.warning("Retained journal list unavailable.")
        return
    if not rows:
        st.info("No retained runs.")
        return
    labels = {r["run_id"]:f"{r['created_at']} · {r['state']} · {r['run_id'][:12]}" for r in rows}
    requested=st.session_state.get("pf_replay_run")
    if requested is not None and requested not in labels:
        st.warning("The linked execution is no longer in the retained list. Choose another execution explicitly.")
        st.session_state.pf_replay_run=None
    empty_selection="pf_replay_run" in st.session_state and st.session_state.pf_replay_run is None
    selected = st.selectbox("Retained execution",list(labels),index=None if empty_selection else 0,format_func=labels.get,key="pf_replay_run")
    if selected is None:
        return
    row = next(r for r in rows if r["run_id"]==selected)
    if row["project_id"]:
        st.caption("Project association: "+row["project_id"]+" (a run is not necessarily saved).")
        if st.button("Open associated project",key="replay-project"):
            st.session_state.pf_next_saved_project=row["project_id"]
            st.session_state.pf_next_page="Projects"
            st.rerun()
    if row["parent_run_id"]:
        st.caption("Linked predecessor: "+row["parent_run_id"][:12])
    # Poll selected active run even if a separate browser tab started it.
    # A full rerun on terminal state updates the list; no command is issued.
    def panel():
        render_inspector(workspace,selected,namespace="replay",prefer_result=True)
        current = st.session_state.get("pf_inspection_view")
        if row["state"] not in TERMINAL and current and current.run and current.run["state"] in TERMINAL:
            st.rerun(scope="app")
    st.fragment(run_every=1.0 if row["state"] not in TERMINAL else None)(panel)()
