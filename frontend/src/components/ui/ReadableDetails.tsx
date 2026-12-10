// Present recorded values as text, lists and labeled fields, never executable HTML.
export function fieldLabel(key:string){const s=key.replaceAll("_"," ").replace(/([a-z])([A-Z])/g,"$1 $2");return s.charAt(0).toUpperCase()+s.slice(1);}
export function ReadableValue({value}:{value:unknown}){
  if(value===null||value===undefined)return <span className="text-slate">Unavailable</span>;
  if(typeof value==="string")return <span className="whitespace-pre-wrap break-words">{value||"Empty text"}</span>;
  if(typeof value==="number")return <span>{value.toLocaleString("en-US",{maximumFractionDigits:20})}</span>;
  if(typeof value==="boolean")return <span>{value?"Yes":"No"}</span>;
  if(Array.isArray(value))return value.length?<ul className="list-disc space-y-2 pl-4">{value.map((v,i)=><li key={i}><ReadableValue value={v}/></li>)}</ul>:<span className="text-slate">None recorded</span>;
  if(typeof value==="object"){const entries=Object.entries(value);return entries.length?<dl className="space-y-2">{entries.map(([key,v])=><div key={key} className="min-w-0 border-l-2 border-line pl-3"><dt className="text-xs font-semibold text-slate">{fieldLabel(key)}</dt><dd className="mt-1 min-w-0"><ReadableValue value={v}/></dd></div>)}</dl>:<span className="text-slate">No fields recorded</span>;}
  return <span className="text-slate">Unavailable</span>;
}
export function ReadableDetails({title,value}:{title:string;value:unknown}){return <section className="min-w-0 rounded-lg border border-line p-3 text-sm"><h3 className="mb-3 text-sm font-semibold">{title}</h3><ReadableValue value={value}/></section>;}
