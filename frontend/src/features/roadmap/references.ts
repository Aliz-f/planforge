import type {Roadmap} from "./model.ts";
type CitationPlan=Pick<Roadmap,"requirements"|"sources"|"architecture"|"decisions"|"assumptions">;
export type ReferenceKind="requirement"|"source"|"ambiguous";
export type Reference={id:string;kind:ReferenceKind;resolved:boolean;number?:number;declared?:boolean};
export type ReferenceIndex={byId:Map<string,Reference>;sources:Reference[]};
export type ReferencePart={text:string;reference?:Reference};

// Recognize explicit parenthesized/bracketed identifiers only. No guessing
// from arbitrary prose, URL substrings, or source-title similarity.
const explicit=/\[([^\[\]\n]+)\]|\(([^()\n]+)\)/g;
const reqId=/^R[0-9]+$/;
const chunkId=/^[A-Za-z0-9][A-Za-z0-9_.-]*-s[0-9]{4,}$/;
function candidates(text:string){
  return [...text.matchAll(explicit)].flatMap(m=>(m[1]??m[2]).split(/\s*,\s*/).map(s=>s.trim()));
}
export function referenceIndex(plan:CitationPlan):ReferenceIndex{
  const reqCounts=new Map<string,number>(),sourceCounts=new Map<string,number>();
  for(const r of plan.requirements)reqCounts.set(r.id,(reqCounts.get(r.id)??0)+1);
  for(const s of plan.sources)sourceCounts.set(s.id,(sourceCounts.get(s.id)??0)+1);
  const a=plan.architecture,declared=new Set(a?.source_ids??[]);
  const byId=new Map<string,Reference>();
  for(const [id,count] of reqCounts)byId.set(id,{id,kind:"requirement",resolved:count===1});
  const allSourceIds=new Set([...declared,...sourceCounts.keys()]);
  const prose=[a?.rationale??"",...(a?.components.map(c=>c.responsibility)??[]),...(a?.tradeoffs??[]),...plan.decisions,...plan.assumptions,...(a?.alternatives.flatMap(r=>[r.advantages,r.disadvantages,r.reason_not_selected])??[])];
  const order=[...new Set([...prose.flatMap(candidates).filter(id=>allSourceIds.has(id)),...declared,...sourceCounts.keys()])];
  const sources:Reference[]=[];let number=0;
  for(const id of order){
    const conflict=reqCounts.has(id),resolved=!conflict&&sourceCounts.get(id)===1;
    const r:Reference={id,kind:conflict?"ambiguous":"source",resolved,declared:declared.has(id),...(resolved?{number:++number}:{})};
    byId.set(id,r);sources.push(r);
  }
  return {byId,sources};
}
export function resolveReference(index:ReferenceIndex,id:string):Reference|undefined{
  return index.byId.get(id)??(reqId.test(id)?{id,kind:"requirement",resolved:false}:chunkId.test(id)?{id,kind:"source",resolved:false}:undefined);
}
export function referenceLabel(ref:Reference){
  return ref.kind==="requirement"?"["+ref.id+(ref.resolved?"":"?")+"]":ref.number!==undefined?"["+ref.number+"]":"[?]";
}
export function referenceParts(text:string,index:ReferenceIndex):ReferencePart[]{
  const parts:ReferencePart[]=[];let cursor=0;
  for(const m of text.matchAll(explicit)){
    const ids=(m[1]??m[2]).split(/\s*,\s*/).map(s=>s.trim());
    const refs=ids.map(id=>resolveReference(index,id));
    // Keep ordinary parenthetical prose and mixed groups verbatim.
    if(!refs.length||refs.some(r=>!r))continue;
    const start=m.index!;
    if(start>cursor)parts.push({text:text.slice(cursor,start)});
    refs.forEach((ref,i)=>{if(i)parts.push({text:", "});parts.push({text:referenceLabel(ref!),reference:ref});});
    cursor=start+m[0].length;
  }
  if(cursor<text.length)parts.push({text:text.slice(cursor)});
  return parts;
}
