"""Structured accepted-plan and saved-revision views; no acceptance or writes."""
from __future__ import annotations

import json
import difflib

import streamlit as st

from planforge.planning_analysis import analyze_schedule
from planforge.rendering import plain
from planforge.ui.inspection import mapping, journal_bytes
from planforge.ui.presentation import plan_stats, number, bar_chart, task_csv
from planforge.ui.roadmap import render_roadmap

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
    lines = ["digraph tasks {","rankdir=LR;","graph [bgcolor=transparent, nodesep=0.35, ranksep=0.6];",
             'node [shape=box, style="rounded,filled", fillcolor="#DBEAFE", color="#93C5FD", fontcolor="#172554", fontname=Helvetica];',
             'edge [color="#64748B"];']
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


def render_plan(plan,*,namespace,saved=False,recorded=False):
    stats = plan_stats(plan)
    st.caption("Saved project snapshot" if saved else "Recorded plan · read-only diagnostic copy" if recorded else "Accepted planning result")
    a,b,c,d = st.columns(4)
    a.metric("Planned tasks",stats["tasks"])
    b.metric("Mapped requirements",f"{stats['mapped']}/{stats['requirements']}")
    c.metric("Mandatory mapped",f"{stats['must_mapped']}/{stats['must']}")
    d.metric("Remaining capacity",number(stats["remaining"]," h"))
    if stats["capacity"] is not None and stats["capacity"]>0:
        fraction=stats["effort"]/stats["capacity"]
        st.progress(min(1.0,max(0.0,fraction)),
            text=f"{number(stats['effort'],' h')} of {number(stats['capacity'],' h')} allocated ({fraction:.0%})")
    tabs = st.tabs(["Roadmap","Requirements","Architecture","Task explorer","Risks & review","Sources & decisions","Exports"])
    tasks = plan.get("tasks",[])
    reqs = plan.get("requirements",[])
    with tabs[0]:
        render_roadmap(plan,namespace=namespace,saved=saved)
        st.divider()
        left,right = st.columns(2)
        with left:
            st.subheader("Effort by priority")
            bar_chart([{"Priority":p.title(),"Hours":h} for p,h in stats["priority_hours"].items() if h>0],"Priority","Hours")
        with right:
            st.subheader("Requirements distribution")
            bar_chart([{"Priority":p.title(),"Requirements":sum(r["priority"]==p for r in reqs)}
                       for p in ("must","should","could") if any(r["priority"]==p for r in reqs)],"Priority","Requirements")
        arch=plan.get("architecture")
        if arch:
            st.subheader("Selected architecture")
            st.text(arch["pattern"])
            st.text(" · ".join(arch["stack"]))
        if not saved:
            st.subheader("Next action")
            st.text(plan.get("next_action","Unavailable"))
        st.caption("Coverage means mapped to planned tasks, not completed implementation.")
    with tabs[1]:
        covered = {r["id"]:[t["id"] for t in tasks if r["id"] in t["requirement_ids"]] for r in reqs}
        priorities=st.multiselect("Requirement priorities",["must","should","could"],key=namespace+"-req-priority")
        query=st.text_input("Find requirement",key=namespace+"-req-search",max_chars=200).casefold()
        st.dataframe([{"ID":r["id"],"Priority":r["priority"],"Requirement":r["description"],
                        "Mapped tasks":", ".join(covered[r["id"]]) or "None"} for r in reqs
                        if (not priorities or r["priority"] in priorities)
                        and (not query or query in (r["id"]+" "+r["description"]).casefold())],
                     hide_index=True,width="stretch")
        st.caption("Structural task mapping is not proof of implementation.")
        st.subheader("Assumptions and deferred requirements")
        _json({"assumptions":plan.get("assumptions"),"deferred_requirements":plan.get("deferred_requirements")})
    with tabs[2]:
        arch = plan.get("architecture")
        if arch is None:
            st.info("No architecture saved at revision zero.")
        else:
            st.subheader("Architecture pattern")
            st.text(arch["pattern"])
            st.caption("Technology stack")
            st.text(" · ".join(arch["stack"]))
            st.subheader("Components and requirement mapping")
            st.dataframe(arch["components"],hide_index=True,width="stretch")
            st.subheader("Rationale and tradeoffs")
            st.text(arch["rationale"])
            for item in arch["tradeoffs"]:
                st.text("• "+item)
            st.subheader("Evaluated alternatives")
            st.dataframe(arch["alternatives"],hide_index=True,width="stretch")
            with st.expander("Architecture record"):
                _json(arch)
    with tabs[3]:
        if not tasks:
            st.info("No development tasks recorded.")
        else:
            a,b=st.columns(2)
            priority=a.multiselect("Task priority",["must","should","could"],key=namespace+"-task-priority")
            search=b.text_input("Find task",key=namespace+"-task-search",max_chars=200).casefold()
            shown=[t for t in tasks if (not priority or t["priority"] in priority)
                   and (not search or search in (t["id"]+" "+t["title"]).casefold())]
            st.caption(f"{len(shown)} of {len(tasks)} tasks")
            st.dataframe(shown,hide_index=True,width="stretch",
                column_config={"estimated_hours":st.column_config.NumberColumn("Effort (h)",format="%.2f")})
            if shown:
                chosen=st.selectbox("Task details",[t["id"] for t in shown],key=namespace+"-task-detail")
                task=next(t for t in shown if t["id"]==chosen)
                with st.container(border=True):
                    st.text(task["title"])
                    st.caption(f"Priority: {task['priority']} · Effort: {number(task['estimated_hours'],' h')}")
                    st.text("Dependencies: "+(", ".join(task["depends_on"]) or "None"))
                    st.text("Requirements: "+", ".join(task["requirement_ids"]))
                    st.caption("Acceptance criteria")
                    for item in task["acceptance_criteria"]:
                        st.text("• "+item)
            st.subheader("Dependency graph")
            st.caption("Full accepted task graph; filters affect the table only.")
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
                x,y,z=st.columns(3)
                x.metric("Total effort",number(analysis["total_effort_hours"]," h"))
                y.metric("Ideal parallel duration",number(analysis["ideal_parallel_hours"]," h"))
                z.metric("Critical tasks",len(analysis["critical_task_ids"]))
                st.text("Critical path: "+" → ".join(analysis["critical_path"]))
                schedule = analysis["task_schedule"]
                st.vega_lite_chart(spec={"data":{"values":schedule},"mark":"bar","height":{"step":25},
                    "encoding":{"y":{"field":"task_id","type":"nominal","title":"Task","sort":{"field":"earliest_start_hours","order":"ascending"}},
                    "x":{"field":"earliest_start_hours","type":"quantitative","title":"Hours"},
                    "x2":{"field":"earliest_finish_hours"},
                    "color":{"field":"critical","type":"nominal","title":"Critical","scale":{"domain":[True,False],"range":["#D97706","#2563EB"]}},
                    "tooltip":[{"field":k} for k in ("task_id","earliest_start_hours","earliest_finish_hours","slack_hours")]}},
                    width="stretch")
                _json(analysis)
            else:
                st.info("Schedule unavailable.")
            if not saved:
                _json(plan.get("scope_optimization"))
    with tabs[4]:
        if saved:
            st.info("Risk register and Critic verdict are not part of immutable project memory. Inspect the linked run if retained.")
        else:
            st.subheader("Risk register")
            risks=plan.get("risk_register") or []
            if risks:
                levels=["low","medium","high"]
                counts=[{"Likelihood":l,"Impact":i,"Count":sum(r["likelihood"]==l and r["impact"]==i for r in risks)}
                        for l in levels for i in levels]
                st.vega_lite_chart(spec={"data":{"values":counts},"mark":"rect","height":180,
                    "encoding":{"x":{"field":"Impact","type":"ordinal","sort":levels},
                    "y":{"field":"Likelihood","type":"ordinal","sort":levels},
                    "color":{"field":"Count","type":"quantitative","scale":{"scheme":"blues"}},
                    "tooltip":[{"field":k} for k in ("Likelihood","Impact","Count")]}},width="stretch")
                st.dataframe(risks,hide_index=True,width="stretch")
            else:
                st.caption("No risks recorded.")
            st.subheader("Independent Critic")
            if plan.get("critic_requested") is False:
                st.caption("Not requested")
            else:
                review=plan.get("critic_review")
                if review:
                    st.text("Verdict: "+review["verdict"].upper())
                    st.text(review["summary"])
                    st.dataframe(review["findings"],hide_index=True,width="stretch")
                else:
                    st.caption("Review unavailable.")
    with tabs[5]:
        sources=plan.get("knowledge_sources") or []
        st.subheader("Recorded source evidence")
        if not sources:
            st.caption("No cited sources recorded.")
        for index,source in enumerate(sources):
            with st.expander(f"Source {index+1}"):
                st.text(source["id"])
                st.text(source["source"])
                st.caption("Retrieval score: "+str(source["score"]))
                st.text(source["text"])
        st.subheader("Decisions")
        for decision in plan.get("decisions",[]):
            st.text("• "+decision)
        st.caption("Citation provenance is not proof of semantic correctness.")
    with tabs[6]:
        st.warning("Exports may contain private project text. Keep them local; review before sharing.")
        if saved:
            markdown = saved_markdown(plan)
            filename = f"project-{plan['id']}-r{plan['revision']}"
        else:
            markdown = plan["markdown"]
            filename = ("recorded-" if recorded else "plan-")+namespace
        st.download_button("Download plan Markdown",markdown,file_name=filename+".md",
            mime="text/markdown",key=namespace+"-md",on_click="ignore")
        st.download_button("Download plan JSON",journal_bytes(plan),file_name=filename+".json",
            mime="application/json",key=namespace+"-json",on_click="ignore")
        st.download_button("Download tasks CSV",task_csv(tasks),file_name=filename+"-tasks.csv",
            mime="text/csv",key=namespace+"-csv",on_click="ignore")
        with st.expander("Full plan / saved snapshot"):
            st.text(markdown)
