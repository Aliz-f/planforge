"""Read-only workspace home. All figures come from bounded retained data."""
import streamlit as st

from planforge.ui.presentation import heading, recent_stats, bar_chart, number
from planforge.ui.workspace import WorkspaceError


def navigate(page,**values):
    st.session_state.pf_next_page=page
    for name,value in values.items():
        st.session_state["pf_next_"+name]=value
    st.rerun()


def dashboard(workspace):
    heading("Workspace overview","Start a new roadmap, return to a saved project, or review a previous execution.")
    try:
        projects=workspace.query("projects")
        runs=workspace.query("journal_runs")
        health=workspace.query("journal_health")
        idle=workspace.query("idle")
    except WorkspaceError:
        st.warning("Workspace data unavailable. Check local storage before retrying.")
        return
    a,b,c,d=st.columns(4)
    a.metric("Listed projects",len(projects))
    b.metric("Retained runs",health["runs"])
    c.metric("Completed in recent list",sum(r["state"]=="completed" for r in runs))
    d.metric("Workspace","Idle" if idle else "Busy")
    st.caption("Recent activity covers up to 100 retained records, including project operations. Project list is bounded to 100.")
    st.subheader("Where would you like to start?")
    a,b,c=st.columns(3)
    a.caption("Explore a new idea without saving it.")
    b.caption("Create or continue a persistent project.")
    c.caption("Review an existing roadmap or its evidence.")
    if a.button("Open Planner",type="primary",width="stretch"):
        navigate("Planner")
    if b.button("Manage projects",width="stretch"):
        navigate("Projects")
    if c.button("Inspect executions",width="stretch"):
        navigate("Execution inspector")
    left,right=st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Recent run outcomes")
            bar_chart(recent_stats(runs),"State","Runs")
    with right:
        with st.container(border=True):
            st.subheader("Local storage")
            used,quota=health["charged_bytes"],health["quota_bytes"]
            st.metric("Charged journal storage",number(used/1048576," MiB"))
            if quota>0:
                st.progress(min(1.0,used/quota),text=f"{used/1048576:.1f} / {quota/1048576:.1f} MiB")
            st.caption(f"Retention: {health['retention_days']} days · terminal run limit {health['max_runs']}")
            st.caption("Logical quota differs from physical SQLite size.")
    st.subheader("Recent activity")
    if runs:
        st.dataframe(runs[:10],hide_index=True,width="stretch",column_order=["created_at","state","project_id","capture_mode","run_id"])
    else:
        st.info("No retained runs. Start a new plan or create a project.")
    st.subheader("Project snapshots")
    if projects:
        st.dataframe(projects[:10],hide_index=True,width="stretch",column_order=["id","name","revision","updated_at"])
    else:
        st.caption("No saved projects.")
