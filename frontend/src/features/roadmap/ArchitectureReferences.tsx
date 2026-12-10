import {useEffect,useRef,useState,type MouseEvent} from "react";
import {Button} from "../../components/ui/Button";
import {KnowledgeSourceCard} from "../../components/ui/KnowledgeSourceCard";
import {coverage,type Roadmap} from "./model";
import {referenceLabel,referenceParts,resolveReference,type Reference,type ReferenceIndex} from "./references";

export type SelectReference=(ref:Reference,event:MouseEvent<HTMLButtonElement>)=>void;
export function ReferenceButton({reference,onSelect}:{reference:Reference;onSelect:SelectReference}){
  const label=referenceLabel(reference);
  const description=reference.resolved?(reference.kind==="requirement"?"Open requirement "+reference.id:"Open knowledge reference "+reference.number):"Unresolved reference "+reference.id;
  return <button type="button" className={"inline rounded px-0.5 font-semibold underline decoration-dotted underline-offset-2 "+(reference.resolved?"text-teal":"text-amber-900")} title={reference.id} aria-label={description} data-plan-reference={reference.id} onClick={event=>onSelect(reference,event)}>{label}</button>;
}
export function ReferenceText({text,index,onSelect}:{text:string;index:ReferenceIndex;onSelect:SelectReference}){
  return <>{referenceParts(text,index).map((part,i)=>part.reference?<ReferenceButton key={i} reference={part.reference} onSelect={onSelect}/>:part.text)}</>;
}
export function RequirementReferences({ids,index,onSelect}:{ids:string[];index:ReferenceIndex;onSelect:SelectReference}){
  return ids.length?<>{ids.map((id,i)=><span key={i}>{i>0?", ":""}<ReferenceButton reference={resolveReference(index,id)??{id,kind:"requirement",resolved:false}} onSelect={onSelect}/></span>)}</>:"None";
}
export function useReferenceSelection(){
  const [selected,setSelected]=useState<Reference|null>(null);
  const origin=useRef<HTMLButtonElement|null>(null);
  const panel=useRef<HTMLDivElement|null>(null);
  const select:SelectReference=(ref,event)=>{origin.current=event.currentTarget;setSelected({...ref});};
  useEffect(()=>{if(selected){panel.current?.focus({preventScroll:true});panel.current?.scrollIntoView({block:"nearest"});}},[selected]);
  function close(){setSelected(null);origin.current?.focus();}
  return {selected,select,close,panel};
}
export function ReferenceDetail({plan,selection}:{plan:Roadmap;selection:ReturnType<typeof useReferenceSelection>}){
  const {selected,close,panel}=selection;
  if(!selected)return null;
  const reqs=plan.requirements.filter(r=>r.id===selected.id),sources=plan.sources.filter(s=>s.id===selected.id);
  const row=selected.resolved&&selected.kind==="requirement"&&reqs.length===1?coverage(plan).find(r=>r.requirement.id===selected.id):undefined;
  const source=selected.resolved&&selected.kind==="source"&&sources.length===1?sources[0]:undefined;
  return <div ref={panel} tabIndex={-1} role="region" aria-label="Selected architecture reference" className="mt-4 min-w-0 rounded-lg border border-teal bg-canvas p-4" onKeyDown={e=>{if(e.key==="Escape"){e.preventDefault();close();}}}>
    <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-semibold">{row?"Requirement "+row.requirement.id:source?"Knowledge reference "+referenceLabel(selected):"Unresolved reference"}</h3><Button variant="secondary" onClick={close}>Close reference</Button></div>
    {row?<div className="mt-3 space-y-3 text-sm"><p className="font-semibold break-words">{row.requirement.description}</p><p>Priority: {row.requirement.priority} · Mapping: {row.status}</p><div><h4 className="font-semibold text-xs">Mapped work packages</h4>{row.tasks.length?<ul className="mt-1 list-disc pl-5">{row.tasks.map(t=><li key={t.id}>{t.id} · {t.title}</li>)}</ul>:<p className="text-slate">None recorded</p>}</div><div><h4 className="font-semibold text-xs">Mapped components</h4>{row.components.length?<ul className="mt-1 list-disc pl-5">{row.components.map(c=><li key={c.id}>{c.id} · {c.name}</li>)}</ul>:<p className="text-slate">None recorded</p>}</div>{row.deferred.length>0&&<div><h4 className="font-semibold text-xs">Recorded deferral reasons</h4><ul className="list-disc pl-5">{row.deferred.map((d,i)=><li key={i}>{d.reason}</li>)}</ul></div>}</div>:source?<div className="mt-3 bg-white"><KnowledgeSourceCard key={source.id} id={source.id} source={source.source} score={source.score} text={source.text} cited={selected.declared??false} referenceNumber={selected.number} initiallyExpanded/>{!selected.declared&&<p className="p-3 text-xs text-amber-900">This source appears in the text but is not listed in the recorded architecture source identifiers.</p>}</div>:<div className="mt-3 text-sm"><p>This reference does not resolve uniquely to a recorded requirement or knowledge chunk in this plan. No substitute has been inferred.</p><p className="mt-2 break-all text-xs">Exact identifier: {selected.id}</p></div>}
  </div>;
}
