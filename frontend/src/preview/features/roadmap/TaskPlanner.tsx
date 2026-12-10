import { Card } from "@/components/ui/Card";
import {
previewRoadmapPlan
} from "@/preview/mocks/roadmapPreviewData";
import { Filter,Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import {
DependencyGraph,
PlanProvenance,
TaskCard,
TaskDetail
} from "./components/RoadmapComponents";


type TaskView = "waves" | "table" | "graph";

export function TaskPlanner({ projectId, runId }: { projectId: string; runId: string }) {
  const tasks = previewRoadmapPlan.tasks;
  const [selected, setSelected] = useState(tasks[0]);
  const [taskView, setTaskView] = useState<TaskView>("waves");
  const [priority, setPriority] = useState("all");
  const [query, setQuery] = useState("");
  const filtered = tasks.filter(
    (task) =>
      (priority === "all" || task.priority === priority) &&
      `${task.id} ${task.title} ${task.description}`.toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <div className="space-y-4">
      <PlanProvenance provenance={previewRoadmapPlan.provenance} />
      <Card className="p-3">
        <div className="flex flex-wrap items-center gap-2">
          <strong className="mr-2 text-xs">Task planner</strong>
          {(
            [
              ["waves", "Dependency waves"],
              ["table", "Task table"],
              ["graph", "Dependency graph"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              onClick={() => setTaskView(id)}
              className={`rounded-lg border px-4 py-2 text-[10px] font-semibold ${taskView === id ? "border-teal bg-teal text-white" : "border-line bg-white"}`}
            >
              {label}
            </button>
          ))}
          <label className="ml-auto flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-[10px]">
            <Filter size={12} />
            <span className="sr-only">Filter task priority</span>
            <select
              value={priority}
              onChange={(event) => setPriority(event.target.value)}
              className="bg-transparent outline-none"
            >
              <option value="all">Priority: All</option>
              <option value="mandatory">Mandatory</option>
              <option value="recommended">Recommended</option>
              <option value="optional">Optional</option>
              <option value="deferred">Deferred</option>
            </select>
          </label>
          <label className="flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-[10px]">
            <Search size={12} />
            <span className="sr-only">Find tasks</span>
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Find tasks"
              className="w-24 outline-none"
            />
          </label>
        </div>
      </Card>
      <div className="grid gap-5 xl:grid-cols-[1.5fr_0.75fr]">
        <div>
          {taskView === "waves" && (
            <Card className="p-5">
              <h2 className="text-lg font-semibold">Work packages</h2>
              <p className="mt-1 text-[10px] text-slate">
                Grouped by backend dependency analysis, not fictional completion status.
              </p>
              <div className="mt-4 grid gap-3 md:grid-cols-3">
                {[1, 2, 3, 4, 5].map((wave) => {
                  const waveTasks = filtered.filter((task) => task.parallelGroup === wave);
                  if (!waveTasks.length) return null;
                  return (
                    <div key={wave} className="rounded-lg bg-canvas p-3">
                      <h3 className="text-[11px] font-semibold">
                        {String(wave).padStart(2, "0")} ·{" "}
                        {["Foundation", "Parallel work", "API", "Test", "Integrate"][wave - 1]}
                      </h3>
                      <p className="mt-1 text-[9px] text-slate">
                        Start at {Math.min(...waveTasks.map((task) => task.scheduledStartHour))} h
                      </p>
                      <div className="mt-3 space-y-2">
                        {waveTasks.map((task) => (
                          <TaskCard
                            key={task.id}
                            task={task}
                            selected={selected.id === task.id}
                            onSelect={() => setSelected(task)}
                          />
                        ))}
                      </div>
                    </div>
                  );
                })}
                <div className="rounded-lg bg-teal-soft p-4 text-[10px] text-slate">
                  <strong className="block text-sm text-teal">31 h total effort</strong>
                  <strong className="mt-2 block text-ink">25 h ideal parallel duration</strong>
                  <p className="mt-2">
                    Actual timing depends on staffing and implementation. No work has been marked
                    done.
                  </p>
                </div>
              </div>
            </Card>
          )}
          {taskView === "table" && (
            <Card className="overflow-x-auto">
              <table className="w-full min-w-[650px] text-left text-[10px]">
                <thead className="bg-table-head text-slate">
                  <tr>
                    <th className="p-3">Task</th>
                    <th>Priority</th>
                    <th>Effort</th>
                    <th>Dependencies</th>
                    <th>Requirements</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((task) => (
                    <tr key={task.id} className="border-t border-line hover:bg-canvas">
                      <td className="p-3 font-semibold">
                        <button
                          type="button"
                          onClick={() => setSelected(task)}
                          className="text-left font-semibold text-ink hover:text-teal focus-visible:rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal"
                        >
                          {task.id} · {task.title}
                        </button>
                      </td>
                      <td className="capitalize">{task.priority}</td>
                      <td>{task.effortHours} h</td>
                      <td>{task.dependencyIds.join(", ") || "None"}</td>
                      <td>{task.requirementIds.join(", ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
          {taskView === "graph" && <DependencyGraph tasks={filtered} />}
          {!filtered.length && (
            <Card className="p-10 text-center text-xs text-slate">
              No tasks match these filters.
            </Card>
          )}
        </div>
        <div>
          <TaskDetail task={selected} tasks={tasks} />
          <Link
            to={`/projects/${projectId}/runs/${runId}/roadmap/requirements`}
            className="mt-3 flex justify-center rounded-lg bg-teal p-2.5 text-[10px] font-semibold text-white"
          >
            Open requirements matrix
          </Link>
        </div>
      </div>
    </div>
  );
}
