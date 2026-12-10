import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import {
previewEvents
} from "@/preview/mocks/executionPreviewData";
import {
AlertCircle,
Ban,
Database,
LoaderCircle
} from "lucide-react";
import { useMemo,useState } from "react";
import {
EventInspector,
EventTimeline,
EvidenceNotice
} from "./components/ExecutionComponents";
import { FilterSelect,SearchField } from "./ExecutionViewHelpers";

export function EventsView() {
  const [query, setQuery] = useState("");
  const [actor, setActor] = useState("all");
  const [category, setCategory] = useState("all");
  const [status, setStatus] = useState("all");
  const [visibleCount, setVisibleCount] = useState(8);
  const filtered = useMemo(
    () =>
      previewEvents.filter(
        (event) =>
          (actor === "all" || event.actor === actor) &&
          (category === "all" || event.category === category) &&
          (status === "all" || event.state === status) &&
          `${event.actor} ${event.action} ${event.sequence}`
            .toLowerCase()
            .includes(query.toLowerCase()),
      ),
    [actor, category, query, status],
  );
  const [selectedSequence, setSelectedSequence] = useState(40);
  const selected = previewEvents.find((event) => event.sequence === selectedSequence);
  return (
    <div className="space-y-5">
      <Card className="p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="mr-auto">
            <h2 className="text-sm font-semibold">Event stream</h2>
            <p className="mt-1 text-[10px] text-slate">
              80 retained events · detailed capture · illustrative subset
            </p>
          </div>
          <SearchField value={query} onChange={setQuery} placeholder="Search events" />
          <FilterSelect value={actor} onChange={setActor} label="actor">
            <option value="all">All agents</option>
            {[...new Set(previewEvents.map((event) => event.actor))].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </FilterSelect>
          <FilterSelect value={category} onChange={setCategory} label="category">
            <option value="all">All event types</option>
            {["agent", "tool", "message", "artifact", "system"].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </FilterSelect>
          <FilterSelect value={status} onChange={setStatus} label="status">
            <option value="all">All statuses</option>
            {["started", "dispatched", "returned", "accepted", "approved"].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </FilterSelect>
        </div>
      </Card>
      <div className="grid gap-5 xl:grid-cols-[1.7fr_0.8fr]">
        <div className="space-y-3">
          <EventTimeline
            events={filtered.slice(0, visibleCount)}
            selectedSequence={selectedSequence}
            onSelect={(event) => setSelectedSequence(event.sequence)}
          />
          <div className="flex items-center justify-between gap-3">
            <span className="text-[10px] text-slate">
              Showing {Math.min(visibleCount, filtered.length)} of {filtered.length} preview records
              · cursor after #
              {filtered[Math.min(visibleCount, filtered.length) - 1]?.sequence ?? "none"}
            </span>
            {visibleCount < filtered.length && (
              <Button variant="secondary" onClick={() => setVisibleCount((count) => count + 4)}>
                Load next records
              </Button>
            )}
          </div>
          <EvidenceNotice>
            Sequence cursors resume after the last retained sequence. Duplicate sequence values are
            detected before insertion; reconnects request only records after that position.
          </EvidenceNotice>
        </div>
        <div className="space-y-3">
          <EventInspector event={selected} />
          <Card className="p-4">
            <h3 className="text-xs font-semibold">Evidence state handling</h3>
            <div className="mt-3 grid grid-cols-2 gap-2 text-[9px] text-slate">
              <span>
                <LoaderCircle size={12} className="mr-1 inline" />
                Loading pages
              </span>
              <span>
                <AlertCircle size={12} className="mr-1 inline" />
                Missing payload
              </span>
              <span>
                <Ban size={12} className="mr-1 inline" />
                Redacted content
              </span>
              <span>
                <Database size={12} className="mr-1 inline" />
                Metadata only
              </span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
