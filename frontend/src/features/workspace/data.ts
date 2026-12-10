import {useCallback,useEffect,useState} from "react";
import {ApiFailure,PlanForgeApi} from "../../api/client.ts";
import type {ProjectSummary,RunSummary} from "../../api/generated.ts";
import {WorkspaceCommands} from "./commands.ts";

// One per browser application lifetime, not recreated on navigation.
export const api=new PlanForgeApi();
export const commands=new WorkspaceCommands(api);
export type Load<T>={kind:"loading"}|{kind:"error";message:string}|{kind:"ready";data:T};
export function useRead<T>(load:(signal:AbortSignal)=>Promise<T>,key:string){
  const [version,setVersion]=useState(0);
  const [entry,setEntry]=useState<{key:string;version:number;state:Load<T>}>({key,version,state:{kind:"loading"}});
  useEffect(()=>{
    const controller=new AbortController();
    setEntry({key,version,state:{kind:"loading"}});
    load(controller.signal).then(data=>{
      if(!controller.signal.aborted)setEntry({key,version,state:{kind:"ready",data}});
    },error=>{
      if(!controller.signal.aborted)setEntry({key,version,state:{kind:"error",message:error instanceof ApiFailure?error.message:"Local data unavailable."}});
    });
    return ()=>controller.abort();
  },[key,version,load]);
  const refresh=useCallback(()=>setVersion(v=>v+1),[]);
  const state:Load<T>=entry.key===key&&entry.version===version?entry.state:{kind:"loading"};
  return {state,refresh};
}
export const PAGE_SIZE=10;
export function nextCursor<T>(rows:T[],limit:number,identity:(row:T)=>string):string|null {
  if(rows.length!==limit)return null;
  const ids=rows.map(identity);
  if(new Set(ids).size!==ids.length||ids.some(id=>!(/^[A-Za-z0-9_-]{1,64}$/.test(id))))return null;
  return ids[ids.length-1];
}
export function useKeyset<T>(load:(cursor:string|null,signal:AbortSignal)=>Promise<T[]>,identity:(row:T)=>string,key:string){
  const [selection,setSelection]=useState<{key:string;anchors:(string|null)[]}>({key,anchors:[null]});
  const anchors=selection.key===key?selection.anchors:[null];
  const anchor=anchors[anchors.length-1];
  const get=useCallback((signal:AbortSignal)=>load(anchor,signal),[load,anchor]);
  const {state,refresh}=useRead(get,key+":"+String(anchor));
  const next=state.kind==="ready"?nextCursor(state.data,PAGE_SIZE,identity):null;
  return {state,page:anchors.length,hasPrevious:anchors.length>1,hasNext:next!==null&&next!==anchor,
    previous:()=>setSelection({key,anchors:anchors.length>1?anchors.slice(0,-1):anchors}),
    next:()=>{if(next&&next!==anchor)setSelection({key,anchors:[...anchors,next]});},
    reset:()=>{setSelection({key,anchors:[null]});refresh();},refresh};
}
export const projectIdentity=(row:ProjectSummary)=>row.id;
export const runIdentity=(row:RunSummary)=>row.run_id;
