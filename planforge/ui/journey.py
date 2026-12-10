"""User-facing planning journey and evidence-derived agent roles."""
from __future__ import annotations

import streamlit as st
from planforge.ui.inspection import observed_spans, payload, TERMINAL

ROLES = (
    ("RequirementsEngineer","Understand requirements","Clarifies the goal and coordinates the specialists."),
    ("SoftwareArchitect","Design architecture","Chooses components, technologies and tradeoffs."),
    ("ProjectPlanner","Build the roadmap","Creates tasks, estimates effort and checks dependencies."),
    ("PlanCritic","Review the plan","Independently reviews the candidate when requested."),
)

def role_states(events,*,terminal=False,critic=None):
    spans=observed_spans(events,terminal=terminal)
    rows=[]
    for actor,title,description in ROLES:
        nodes=[s for s in spans if s["kind"]=="agent" and s["actor"]==actor]
        if nodes:
            latest=nodes[-1]
            status={"ok":"Returned","open":"In progress","error":"Error","end unavailable":"End not retained"}.get(latest["status"],latest["status"])
        else:
            status="Not requested" if actor=="PlanCritic" and critic is False else "Not observed"
        rows.append({"role":actor,"title":title,"description":description,"status":status,"invocations":len(nodes)})
    return rows

def journey(state,*,selected_project=False,accepted=False,recorded=False):
    """Navigation steps, not estimated completion percentages."""
    if state=="idle":
        active=0
    elif state in ("queued","running","cancelling","finalizing","waiting_for_input"):
        active=1
    elif accepted or recorded:
        active=2
    else:
        active=1
    steps=[("01","Describe","Goal & constraints"),("02","Generate","Agents collaborate"),
           ("03","Review","Visual roadmap"),("04","Keep","Save or export")]
    cols=st.columns(4)
    for col,(n,title,desc) in zip(cols,steps):
        with col:
            with st.container(border=True):
                st.caption(("CURRENT · " if int(n)-1==active else "")+n)
                st.markdown("**"+title+"**")
                st.caption(desc)
    if state=="waiting_for_input":
        st.info("Your input is needed before planning can continue.")
    elif state in ("incomplete","failed","cancelled","timed_out","interrupted"):
        st.caption("Planning did not finish successfully. Inspect the reason and retry explicitly if appropriate.")
    elif accepted:
        st.caption("Review the roadmap, then authorize a new revision or export the result." if selected_project else "This is a standalone plan. Export it, or create a project before generating a plan you want to continue.")
    elif recorded:
        st.caption("You are reviewing a historical copy. It cannot be saved as a new accepted revision.")

def render_roles(view):
    settings=view.run.get("settings_snapshot") or {}
    rows=role_states(view.events,terminal=view.run["state"] in TERMINAL and not view.more,
                     critic=settings.get("critic_enabled"))
    st.subheader("What the agents are doing")
    st.caption("Roles are shown as a guide; status comes from observed agent events. A returned agent is not proof of final approval.")
    for col,row in zip(st.columns(4),rows):
        with col:
            with st.container(border=True):
                st.markdown("**"+row["title"]+"**")
                st.caption(row["description"])
                status=row["status"]
                icon={"Returned":":material/check_circle:","In progress":":material/pending:","Error":":material/error:"}.get(status,":material/radio_button_unchecked:")
                st.markdown(icon+" **"+status+"**")
                st.caption(f"{row['invocations']} observed invocation(s)")
    latest=[e for e in view.events if e["kind"] in ("agent_start","agent_end","tool_requested","tool_end","tool_blocked","validation","feedback")]
    if latest:
        e=latest[-1]
        tool=payload(e).get("tool_name")
        st.caption("Latest observed activity")
        st.text(f"#{e['seq']} · {e['actor']} · {e['kind'].replace('_',' ')} · {tool or e['status']}")
