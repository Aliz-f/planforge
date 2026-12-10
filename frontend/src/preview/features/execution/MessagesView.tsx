import { Card } from "@/components/ui/Card";
import {
previewMessages
} from "@/preview/mocks/executionPreviewData";
import {
ChevronRight
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import {
AgentMessage,
Definition,
EvidenceNotice,
StatePill
} from "./components/ExecutionComponents";
import { SearchField } from "./ExecutionViewHelpers";

export function MessagesView({ base }: { base: string }) {
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState("msg-46");
  const filtered = previewMessages.filter((message) =>
    `${message.sender} ${message.recipient} ${message.content}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  const selected = previewMessages.find((message) => message.id === selectedId) ?? filtered[0];
  return (
    <div className="grid gap-5 xl:grid-cols-[1.35fr_0.75fr]">
      <div>
        <Card className="mb-4 p-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="mr-auto">
              <h2 className="text-sm font-semibold">Message explorer</h2>
              <p className="mt-1 text-[10px] text-slate">
                Visible recorded content only · sequence ordered
              </p>
            </div>
            <SearchField value={query} onChange={setQuery} placeholder="Search messages" />
          </div>
        </Card>
        <div className="space-y-3">
          {filtered.map((message) => (
            <AgentMessage
              key={message.id}
              message={message}
              selected={selected?.id === message.id}
              onClick={() => setSelectedId(message.id)}
            />
          ))}
        </div>
        {filtered.length === 0 && (
          <Card className="mt-3 p-8 text-center text-xs text-slate">
            No retained messages match this search.
          </Card>
        )}
        <div className="mt-4">
          <EvidenceNotice>
            The application displays captured user-visible messages and tool I/O, never private
            reasoning or hidden chain-of-thought. Omitted content shows its recorded reason.
          </EvidenceNotice>
        </div>
      </div>
      <Card className="h-fit p-5">
        <div className="flex items-center justify-between">
          <div className="text-[10px] font-semibold uppercase text-slate">Selected message</div>
          <StatePill state="accepted" />
        </div>
        <h3 className="mt-3 text-sm font-semibold">
          #{selected?.sequence} · {selected?.sender} →{" "}
          {selected?.recipient ?? "Recipient not recorded"}
        </h3>
        <Definition
          label="Category"
          value={selected?.category.replace("_", " ") ?? "Unavailable"}
        />
        <Definition label="Parent span" value={selected?.parentSpanId ?? "Unavailable"} />
        <Definition label="Capture" value="Detailed · illustrative preview evidence" />
        <Definition
          label="Related artifacts"
          value={selected?.relatedArtifactIds.join(", ") || "None recorded"}
        />
        <div className="mt-4 space-y-2">
          <Link
            to={`${base}/events`}
            className="flex items-center justify-between rounded-lg border border-line p-3 text-[10px] font-semibold hover:bg-canvas"
          >
            Open related event <ChevronRight size={13} />
          </Link>
          <Link
            to={`${base}/tools`}
            className="flex items-center justify-between rounded-lg border border-line p-3 text-[10px] font-semibold hover:bg-canvas"
          >
            Open tool evidence <ChevronRight size={13} />
          </Link>
          <Link
            to={`${base}/changes`}
            className="flex items-center justify-between rounded-lg border border-line p-3 text-[10px] font-semibold hover:bg-canvas"
          >
            Compare candidate A → B <ChevronRight size={13} />
          </Link>
        </div>
      </Card>
    </div>
  );
}
