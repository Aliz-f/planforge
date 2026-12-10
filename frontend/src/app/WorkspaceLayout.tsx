import {AppLayout} from "../components/layout/AppLayout";
import {CommandNotice,PendingGuard} from "../features/workspace/Shared";
export function WorkspaceLayout(){
  return <><PendingGuard/><AppLayout notice={<div className="mx-auto max-w-[1208px] px-5 pt-3 sm:px-7"><CommandNotice/></div>}/></>;
}
