"""Structured accepted-plan and saved-revision views; no acceptance or writes."""
from __future__ import annotations

import json
import difflib

import streamlit as st

from planforge.planning_analysis import analyze_schedule
from planforge.rendering import plain
from planforge.ui.inspection import mapping, journal_bytes

FIELDS = ("requirements","assumptions","architecture","tasks","deferred_requirements","decisions")


def plan_delta(before,after):
    """Compare exact stored IDs and field values, not semantic equivalence."""
    changes = []
    for field in ("requirements","tasks"):
        a = {x["id"]:x for x in before.get(field,[])}
        b = {x["id"]:x for x in after.get(field,[])}
        for ident in sorted(a.keys()|b.keys()):
            status = "Added" if ident not in a else "Removed" if ident not in b else "Changed" if a[ident]!=b[ident] else "Unchanged"
            changes.append({"Field":field,"ID":ident,"Change":status})
    return changes


def visible_diff(before,after,limit=250):
    def lines(x):
        return json.dumps({k:x.get(k) for k in FIELDS},indent=2,sort_keys=True,ensure_ascii=False).splitlines()
    result = []
    for line in difflib.unified_diff(lines(before),lines(after),fromfile="before",tofile="after",n=2):
        if len(result)==limit:
            result.append("… diff truncated …")
            break
        result.append(line)
    return "\n".join(result) or "No visible differences."


def task_dot(tasks):
    ids = {t["id"]:f"n{i}" for i,t in enumerate(tasks)}
    lines = ["digraph tasks {","rankdir=LR;","node [shape=box];"]
    for t in tasks:
        lines.append(f"{ids[t['id']]} [label={json.dumps(t['id']+' · '+t['title'],ensure_ascii=True)}];")
        for dep in t["depends_on"]:
            if dep in ids:
                lines.append(f"{ids[dep]} -> {ids[t['id']]};")
    return "\n".join(lines+["}"])


def saved_markdown(record):
    """Export a saved record, not a reconstructed live PlanResult."""
    lines = ["# Saved PlanForge project revision","",f"Project: {plain(record['name'])}",
             f"ID: {plain(record['id'])}",f"Revision: {record['revision']}",
             f"Accepted run: {plain(record['run_id'])}",f"Capacity: {record['capacity_hours']} h",
             "", "Saved snapshot only; live review, execution trace and risk analysis are not stored in project memory."]
    for k in (*FIELDS,"knowledge_sources"):
        lines += ["",f"## {k.replace('_',' ').title()}",""]
        # Indented JSON preserves structure and cannot close a code fence.
        lines += ["    "+line for line in json.dumps(record.get(k),ensure_ascii=True,indent=2).splitlines()]
    return "\n".join(lines)+"\n"


def _json(value):
    if value is None:
        st.caption("Unavailable")
    else:
        st.json(value,expanded=False)


def render_plan(plan,*,namespace,saved=False):
    tabs = st.tabs(["Requirements","Architecture","Tasks & schedule","Risks & review","Sources & decisions","Exports"])
    tasks = plan.get("tasks",[])
    reqs = plan.get("requirements",[])
    with tabs[0]:
        covered = {r["id"]:[t["id"] for t in tasks if r["id"] in t["requirement_ids"]] for r in reqs}
        st.dataframe([{"ID":r["id"],"Priority":r["priority"],"Requirement":r["description"],
                        "Mapped tasks":", ".join(covered[r["id"]]) or "None"} for r in reqs],
                     hide_index=True,width="stretch")
        st.caption("Structural task mapping is not proof of implementation.")
        st.subheader("Assumptions and deferred requirements")
        _json({"assumptions":plan.get("assumptions"),"deferred_requirements":plan.get("deferred_requirements")})
    with tabs[1]:
        arch = plan.get("architecture")
        if arch is None:
            st.info("No architecture saved at revision zero.")
        else:
            st.text(arch["pattern"])
            _json(arch)
    with tabs[2]:
        if not tasks:
            st.info("No development tasks recorded.")
        else:
            st.dataframe(tasks,hide_index=True,width="stretch")
            st.graphviz_chart(task_dot(tasks),width="stretch")
            analysis = plan.get("planning_analysis")
            if saved:
                try:
                    analysis = analyze_schedule(tasks,plan["capacity_hours"])
                except (ValueError,TypeError,KeyError):
                    analysis = None
                st.caption("Schedule recomputed deterministically from the saved tasks, not recorded live metrics.")
            if analysis:
                st.caption("Ideal parallel schedule (hours, unlimited resources), not a calendar or delivery guarantee.")
                st.text("Critical path: "+" → ".join(analysis["critical_path"]))
                schedule = analysis["task_schedule"]
                st.vega_lite_chart(spec={"data":{"values":schedule},"mark":"bar",
                    "encoding":{"y":{"field":"task_id","type":"nominal","title":"Task"},
                    "x":{"field":"earliest_start_hours","type":"quantitative","title":"Hours"},
                    "x2":{"field":"earliest_finish_hours"},
                    "color":{"field":"critical","type":"nominal","title":"Critical"},
                    "tooltip":[{"field":k} for k in ("task_id","earliest_start_hours","earliest_finish_hours","slack_hours")]}},
                    width="stretch")
                _json(analysis)
            else:
                st.info("Schedule unavailable.")
            if not saved:
                _json(plan.get("scope_optimization"))
    with tabs[3]:
        if saved:
            st.info("Risk register and Critic verdict are not part of immutable project memory. Inspect the linked run if retained.")
        else:
            st.subheader("Risk register")
            _json(plan.get("risk_register"))
            st.subheader("Independent Critic")
            if plan.get("critic_requested") is False:
                st.caption("Not requested")
            else:
                _json(plan.get("critic_review"))
    with tabs[4]:
        _json({"knowledge_sources":plan.get("knowledge_sources"),"decisions":plan.get("decisions")})
        st.caption("Citation provenance is not proof of semantic correctness.")
    with tabs[5]:
        st.warning("Exports may contain private project text. Keep them local; review before sharing.")
        if saved:
            markdown = saved_markdown(plan)
            filename = f"project-{plan['id']}-r{plan['revision']}"
        else:
            markdown = plan["markdown"]
            filename = "plan-"+namespace
        st.download_button("Download plan Markdown",markdown,file_name=filename+".md",
            mime="text/markdown",key=namespace+"-md",on_click="ignore")
        st.download_button("Download plan JSON",journal_bytes(plan),file_name=filename+".json",
            mime="application/json",key=namespace+"-json",on_click="ignore")
        with st.expander("Full plan / saved snapshot"):
            st.text(markdown)
