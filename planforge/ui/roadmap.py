"""Visual roadmap of proposed work; never a task completion tracker."""
from collections import defaultdict
import streamlit as st
from planforge.planning_analysis import analyze_schedule
from planforge.ui.presentation import number

def schedule_for(plan,*,saved=False):
    if not saved:
        return plan.get("planning_analysis")
    if not plan.get("tasks"):
        return None
    try:
        return analyze_schedule(plan["tasks"],plan["capacity_hours"])
    except (ValueError,TypeError,KeyError):
        return None

def roadmap_groups(tasks,analysis):
    """Group by recorded earliest start, not inferred dates or progress."""
    by_id={t["id"]:t for t in tasks}
    groups=defaultdict(list)
    if analysis:
        for item in analysis["task_schedule"]:
            task=by_id.get(item["task_id"])
            if task is not None:
                groups[item["earliest_start_hours"]].append((task,item))
    scheduled={task["id"] for entries in groups.values() for task,_ in entries}
    for task in tasks:
        if task["id"] not in scheduled:
            groups[None].append((task,None))
    return [(start,groups[start]) for start in sorted(groups,key=lambda value:(value is None,value or 0))]

def render_roadmap(plan,*,namespace,saved=False):
    tasks=plan.get("tasks",[])
    if not tasks:
        st.info("No planned tasks yet. Generate a plan to see its roadmap.")
        return
    analysis=schedule_for(plan,saved=saved)
    st.subheader("Development roadmap")
    st.caption("Proposed work, not actual implementation progress. Start times are relative effort hours with unlimited parallel resources, not calendar deadlines.")
    if analysis:
        a,b,c=st.columns(3)
        a.metric("Total effort",number(analysis["total_effort_hours"]," h"))
        b.metric("Ideal parallel duration",number(analysis["ideal_parallel_hours"]," h"))
        c.metric("Critical tasks",len(analysis["critical_task_ids"]))
        by_id={t["id"]:t for t in tasks}
        rows=[{**x,"Task":x["task_id"]+" · "+by_id[x["task_id"]]["title"],"Priority":by_id[x["task_id"]]["priority"]}
              for x in analysis["task_schedule"] if x["task_id"] in by_id]
        if rows:
            st.vega_lite_chart(spec={"data":{"values":rows},"mark":{"type":"bar","cornerRadiusEnd":4},"height":{"step":32},
                "encoding":{"y":{"field":"Task","type":"nominal","sort":{"field":"earliest_start_hours","order":"ascending"},"axis":{"labelLimit":260}},
                            "x":{"field":"earliest_start_hours","type":"quantitative","title":"Relative hours"},
                            "x2":{"field":"earliest_finish_hours"},
                            "color":{"field":"critical","type":"nominal","title":"Critical path","scale":{"domain":[True,False],"range":["#D97706","#2563EB"]}},
                            "tooltip":[{"field":k} for k in ("Task","Priority","earliest_start_hours","earliest_finish_hours","slack_hours")]}},width="stretch")
        st.caption("Critical path: "+" → ".join(analysis["critical_path"]))
    else:
        st.info("Schedule unavailable; displaying the planned tasks without invented dates.")
    st.subheader("Work packages")
    st.caption("Tasks with the same earliest start can begin in parallel if resources permit.")
    for start,items in roadmap_groups(tasks,analysis):
        with st.container(border=True):
            st.markdown("**"+("Unscheduled tasks" if start is None else "Start at "+number(start," h"))+"**")
            for offset in range(0,len(items),3):
                for col,(task,timing) in zip(st.columns(3),items[offset:offset+3]):
                    with col:
                        with st.container(border=True):
                            st.caption(task["id"]+" · "+task["priority"].upper()+(" · CRITICAL" if timing and timing["critical"] else ""))
                            st.text(task["title"])
                            st.caption(number(task["estimated_hours"]," h")+" · "+("After "+", ".join(task["depends_on"]) if task["depends_on"] else "No dependencies"))
                            with st.expander("Requirements & acceptance"):
                                st.text(", ".join(task["requirement_ids"]))
                                for criterion in task["acceptance_criteria"]:
                                    st.text("• "+criterion)
