import {useEffect,useState} from "react";
import {useLocation} from "react-router";
import {AppLayout} from "../components/layout/AppLayout";
import {CommandNotice,PendingGuard,useCommandState} from "../features/workspace/Shared";
import {routeIdentity,selectedProject,type RunIdentity} from "./routeIdentity.mjs";
export function WorkspaceLayout(){
  const state=useCommandState(),loc=useLocation(),exact=routeIdentity(loc.pathname);
  const [recent,setRecent]=useState<RunIdentity|null>(null);
  useEffect(()=>{if(exact)setRecent(exact);},[loc.pathname]);
  useEffect(()=>{if(state.phase==="accepted")setRecent({projectId:state.projectId,runId:state.run.run_id});},[state]);
  const project=selectedProject(loc.pathname,loc.search);
  const explicitContext=loc.pathname==="/planning/new"||loc.pathname.startsWith("/projects/")||new URLSearchParams(loc.search).has("project");
  const navigationRun=exact??(recent&&(!explicitContext||recent.projectId===project)?recent:null);
  return <><PendingGuard/><AppLayout navigationRun={navigationRun} notice={state.phase!=="idle"?<div className="mx-auto max-w-[1208px] px-5 pt-3 sm:px-7"><CommandNotice/></div>:null}/></>;
}
