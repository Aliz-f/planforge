import {useState} from "react";
import {compactIdentity,displayDate} from "./format";
export function ReadableIdentity({value,label="identifier"}:{value:string|null|undefined;label?:string}){
  const [expanded,setExpanded]=useState(false);
  if(!value)return <span className="text-slate">Unavailable</span>;
  if(value.length<=16)return <span>{value}</span>;
  return <button type="button" className="max-w-full text-left [overflow-wrap:anywhere] underline decoration-dotted underline-offset-2" aria-label={(expanded?"Hide":"Show")+" full "+label} aria-expanded={expanded} title={value} onClick={()=>setExpanded(x=>!x)}>{expanded?value:compactIdentity(value)}</button>;
}
export function LocalDateTime({value}:{value:string|null|undefined}){
  const shown=displayDate(value);
  return shown==="Timestamp unavailable"?<span title={value??undefined}>{shown}</span>:<time dateTime={value!} title={value!} className="tabular-nums">{shown}</time>;
}
