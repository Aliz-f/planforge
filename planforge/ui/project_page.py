"""Trusted workspace actions and retained diagnostic history."""
from __future__ import annotations

import streamlit as st

from planforge.ui.workspace import WorkspaceError
from planforge.ui.inspection import TERMINAL, mapping, journal_bytes
from planforge.ui.plan_views import render_plan, plan_delta, visible_diff
from planforge.ui.presentation import number, plan_stats, recent_stats, bar_chart


def operation_notice(result):
    if not result:
        return
    operation = result.get("operation")
    if operation=="delete":
        (st.success if result.get("deleted") else st.warning)(
            "Journal record deleted." if result.get("deleted") else "Record missing or protected; nothing deleted.")
        return
    if operation=="purge":
        st.info(f"Retention applied: {result['removed']} terminal journal records removed.")
        return
    status = result.get("status")
    if status=="committed":
        st.success(f"Project operation committed: {result['project_id']} · revision {result['revision']}")
    else:
        st.warning("Project operation status: "+str(status))
        if result.get("error_code"):
            st.text("Error: "+str(result["error_code"]))
        if result.get("error_code")=="revision_conflict":
            st.info("Reload the current revision, then generate a fresh continuation. Never overwrite or replay this save.")
        elif status in ("unknown","error","cancelled"):
            st.info("Inspect project revisions and the operation journal before any new action. Do not replay an uncertain write.")
    if result.get("journal_run_id"):
        st.text("Operation journal: "+result["journal_run_id"])
    if result.get("journal_status")=="failed":
        st.warning("Operation journal failed; inspect storage before further writes.")


def save_controls(snapshot,workspace,command):
    row = snapshot["run"]
    result = snapshot["result"]
    rid = row["run_id"]
    st.subheader("Save accepted project plan")
    st.text(f"Project: {row['project_id']} · Base revision: {result.get('base_revision','Unavailable')}")
    if not snapshot.get("save_available"):
        st.info("No unused live save permission or workspace is busy. Inspect current project revisions before another planning run.")
        return
    st.caption("Step 04 · Keep your plan. Review the roadmap above, then authorize this exact candidate. A new immutable revision will be created.")
    with st.form("save-"+rid):
        consent = st.checkbox("I reviewed this exact plan and authorize saving a new project revision.",key="consent-"+rid)
        clicked = st.form_submit_button("Save new revision",disabled=st.session_state.pf_pending is not None)
    if clicked:
        if consent:
            command(workspace,"save_project",rid,True)
        else:
            st.warning("Explicit save consent is required.")


def _idle(workspace):
    try:
        return workspace.query("idle")
    except WorkspaceError:
        return False


def projects_page(workspace,command,*,locked):
    st.header("Project workspace")
    st.caption("Create, inspect and compare immutable project revisions. Continue from the current revision only.")
    idle = not locked and _idle(workspace)
    with st.expander("Create project",expanded=False):
        with st.form("create-project"):
            ident = st.text_input("Project ID",max_chars=64)
            name = st.text_input("Project name",max_chars=200)
            modes = ["metadata"] if workspace.settings.journal_mode=="metadata" else ["detailed","metadata"]
            mode = st.selectbox("Creation journal capture",modes)
            submitted = st.form_submit_button("Create project",disabled=not idle)
        if submitted:
            if not ident.strip() or not name.strip():
                st.warning("Provide a project ID and name.")
            else:
                command(workspace,"create_project",ident,name,mode)
    try:
        rows = workspace.query("projects")
    except WorkspaceError as exc:
        st.warning(str(exc))
        return
    if not rows:
        st.info("Start here if you want to keep a plan. Create a project above; then continue to the Planner to generate its first roadmap.")
        return
    search=st.text_input("Find project",max_chars=200,key="project-search").casefold()
    rows=[r for r in rows if not search or search in (r["id"]+" "+r["name"]).casefold()]
    if not rows:
        st.info("No matching projects.")
        return
    labels = {r["id"]:f"{r['name']} · revision {r['revision']}" for r in rows}
    requested=st.session_state.get("project-workspace")
    missing=requested is not None and requested not in labels
    if missing:
        st.session_state["project-workspace"]=None
        st.warning("The selected project is not in this list. Clear the search or choose a project.")
    selected = st.selectbox("Saved project",list(labels),format_func=labels.get,key="project-workspace",index=None if missing else 0)
    if selected is None:
        st.caption("Choose a project to view its roadmap.")
        return
    try:
        current = workspace.query("project_revision",selected,None)
        latest = current["revision"]
        revision = st.number_input("Inspect revision",min_value=0,max_value=latest,value=latest,
                                   step=1,key="revision-"+selected)
        record = current if revision==latest else workspace.query("project_revision",selected,revision)
    except WorkspaceError as exc:
        st.warning(str(exc))
        return
    a,b,c=st.columns(3)
    a.metric("Current revision",latest)
    b.metric("Inspecting revision",revision)
    c.metric("Saved requirements",len(record["requirements"]))
    st.text(f"Project: {selected} · Revision {revision} of {latest}")
    st.text("Updated: "+record["updated_at"])
    if record.get("run_id"):
        st.caption("Accepted planning run: "+record["run_id"][:12])
        if st.button("See how this revision was generated",key=f"linked-{selected}-{revision}"):
            st.session_state.pf_next_replay=record["run_id"]
            st.session_state.pf_next_page="Execution inspector"
            st.rerun()
    if st.button("Continue current revision in Planner",disabled=not idle,key="continue-"+selected):
        st.session_state.pf_next_project = selected
        st.session_state.pf_next_page = "Planner"
        st.session_state.pf_next_request = ""
        st.session_state.pf_run = None
        st.session_state.pf_phase = "idle"
        st.rerun()
    st.caption("Continuation always loads the current revision through native MCP. Inspecting an older revision does not roll back or change it.")
    render_plan(record,namespace=f"saved-{selected}-{revision}",saved=True)
    if latest>0:
        st.subheader("Compare immutable revisions")
        a,b = st.columns(2)
        before = a.number_input("Before revision",min_value=0,max_value=latest,value=max(0,latest-1),
                                step=1,key="before-"+selected)
        after = b.number_input("After revision",min_value=0,max_value=latest,value=latest,
                               step=1,key="after-"+selected)
        try:
            left = workspace.query("project_revision",selected,before)
            right = workspace.query("project_revision",selected,after)
            delta=plan_delta(left,right)
            a,b,c=st.columns(3)
            for col,status in zip((a,b,c),("Added","Changed","Removed")):
                col.metric(status,sum(x["Change"]==status for x in delta))
            before_stats,after_stats=plan_stats(left),plan_stats(right)
            st.table([{"Measure":label,"Before":number(before_stats[key]),"After":number(after_stats[key])}
                for key,label in (("effort","Effort (h)"),("capacity","Capacity (h)"),("tasks","Tasks"),("requirements","Requirements"))])
            st.dataframe(delta,hide_index=True,width="stretch")
            with st.expander("Field-level comparison"):
                st.code(visible_diff(left,right),language="diff")
        except WorkspaceError as exc:
            st.warning(str(exc))


def _artifact_plan(data):
    a = data.get("artifact") or {}
    row = data["run"]
    result = mapping(a.get("payload"))
    if (row["state"]=="completed" and row["journal_status"]!="failed"
        and a.get("validation_status")=="accepted" and a.get("omissions")==0
        and result.get("status")=="complete" and mapping(result.get("validation")).get("valid") is True):
        return result
    return None


def _metrics(row):
    summary = mapping(row.get("summary"))
    return mapping(mapping(summary.get("metadata",summary)).get("metrics"))


def history_page(workspace,command,*,locked):
    st.header("Run history and comparison")
    st.caption("Explore actual retained execution outcomes and compare recorded plans without executing agents.")
    try:
        rows = workspace.query("journal_runs")
        health = workspace.query("journal_health")
    except WorkspaceError as exc:
        st.warning(str(exc))
        return
    st.caption("Most recent 100 retained records. Open a run to see its roadmap; compare two distinct runs to evaluate changes.")
    a,b,c = st.columns(3)
    states = a.multiselect("Run states",sorted({r["state"] for r in rows}))
    projects = b.multiselect("Project IDs",sorted({r["project_id"] for r in rows if r["project_id"] is not None}))
    modes = c.multiselect("Capture modes",sorted({r["capture_mode"] for r in rows}))
    day = st.text_input("UTC date prefix (YYYY-MM-DD)",max_chars=10)
    search=st.text_input("Find run or project ID",max_chars=200,key="history-search").casefold()
    rows = [r for r in rows if (not states or r["state"] in states)
            and (not projects or r["project_id"] in projects)
            and (not modes or r["capture_mode"] in modes)
            and (not day or r["created_at"].startswith(day))
            and (not search or search in (r["run_id"]+" "+(r["project_id"] or "")).casefold())]
    a,b,c=st.columns(3)
    a.metric("Matching records",len(rows))
    b.metric("Completed",sum(r["state"]=="completed" for r in rows))
    c.metric("Terminal records",sum(r["state"] in TERMINAL for r in rows))
    with st.expander("Outcome distribution"):
        bar_chart(recent_stats(rows),"State","Runs")
    st.dataframe(rows,hide_index=True,width="stretch")
    terminal = [r for r in rows if r["state"] in TERMINAL]
    labels = {r["run_id"]:f"{r['created_at']} · {r['state']} · {r['run_id'][:12]}" for r in rows}
    if rows:
        selected = st.selectbox("Inspect run",list(labels),format_func=labels.get,key="history-open")
        if st.button("Open execution inspector"):
            st.session_state.pf_next_replay = selected
            st.session_state.pf_next_page = "Execution inspector"
            st.rerun()
    if len(terminal)>1:
        st.subheader("Compare retained terminal runs")
        ids = [r["run_id"] for r in terminal]
        a,b = st.columns(2)
        before = a.selectbox("Before run",ids,index=min(1,len(ids)-1),format_func=labels.get)
        after = b.selectbox("After run",[rid for rid in ids if rid!=before],format_func=labels.get)
        try:
            left = workspace.query("compare_run",before)
            right = workspace.query("compare_run",after)
            m1,m2 = _metrics(left["run"]),_metrics(right["run"])
            fields = ("wall_duration_ms","model_turns","tool_requests","tool_error","transport_attempts","transport_retries")
            def val(v):
                return str(v) if type(v) in (int,float) else "Unavailable"
            st.table([{"Metric":k,"Before":val(m1.get(k)),"After":val(m2.get(k))} for k in fields]+[
                {"Metric":"total_token_count","Before":val(mapping(m1.get("token_usage")).get("total_token_count")),
                 "After":val(mapping(m2.get("token_usage")).get("total_token_count"))}])
            p1,p2 = _artifact_plan(left),_artifact_plan(right)
            if p1 is not None and p2 is not None:
                st.caption("Comparison uses stored redacted artifacts, not live save permission.")
                st.dataframe(plan_delta(p1,p2),hide_index=True,width="stretch")
                st.code(visible_diff(p1,p2),language="diff")
            else:
                st.info("One or both complete visible plan artifacts are unavailable; metrics only.")
            if p2 is not None:
                st.warning("Recorded plan exports are redacted diagnostic copies and may contain private text.")
                st.download_button("Download recorded plan JSON",journal_bytes(p2),
                    file_name=f"recorded-{after}.json",mime="application/json",on_click="ignore")
                st.download_button("Download recorded plan Markdown",p2["markdown"],
                    file_name=f"recorded-{after}.md",mime="text/markdown",on_click="ignore")
        except WorkspaceError as exc:
            st.warning(str(exc))
    if len(terminal)<2:
        st.caption("Run comparison becomes available when at least two terminal records match your filters.")
    with st.expander("Advanced · local journal maintenance"):
        _maintenance(workspace,command,locked,health,terminal,labels)


def _maintenance(workspace,command,locked,health,terminal,labels):
    st.subheader("Local journal retention")
    st.metric("Journal records",health["runs"])
    st.metric("Charged storage",number(health["charged_bytes"]/1048576," MiB"))
    with st.expander("Storage details"):
        st.json(health,expanded=False)
    st.caption("Retention settings are operator configuration. Apply the current policy explicitly; project revisions are never deleted here.")
    idle = not locked and _idle(workspace)
    with st.form("journal-retention"):
        confirmed = st.checkbox("I understand expired terminal journal records may be permanently removed.")
        purge = st.form_submit_button("Apply retention policy",disabled=not idle)
    if purge:
        if confirmed:
            command(workspace,"journal_purge",True)
        else:
            st.warning("Explicit confirmation required.")
    if terminal:
        with st.form("journal-delete"):
            target = st.selectbox("Terminal journal to delete",[r["run_id"] for r in terminal],format_func=labels.get)
            confirm = st.text_input("Type the exact run ID to confirm deletion",max_chars=64)
            delete = st.form_submit_button("Delete journal record",disabled=not idle)
        if delete:
            if confirm==target:
                command(workspace,"journal_delete",target,True)
            else:
                st.warning("Exact run ID confirmation required.")
