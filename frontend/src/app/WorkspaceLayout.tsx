import {AppLayout} from "../components/layout/AppLayout";
import {CommandNotice,PendingGuard,useCommandState} from "../features/workspace/Shared";
export function WorkspaceLayout(){
  const state=useCommandState();
  return <><PendingGuard/><AppLayout notice={state.phase!=="idle"?<div className="mx-auto max-w-[1208px] px-5 pt-3 sm:px-7"><CommandNotice/></div>:null}/></>;
}
