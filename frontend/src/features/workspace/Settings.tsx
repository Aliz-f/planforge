import {useCallback} from "react";
import {PageHeader} from "../../components/layout/PageHeader";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {api,useRead} from "./data";
import {ReadState} from "./Shared";

export function SettingsPage(){
  const load=useCallback((signal:AbortSignal)=>api.workspace(signal),[]);
  const {state,refresh}=useRead(load,"settings");
  return <section className="mx-auto max-w-[1208px] p-5 pt-16 sm:p-7"><PageHeader crumb="Settings & help" title="Settings & help" description="Read-only local workspace status and operator policy."/>
    <Card className="mt-4 p-4"><Button variant="secondary" onClick={refresh}>Refresh workspace status</Button><ReadState state={state} refresh={refresh}>{info=><div className="mt-3 space-y-4"><dl className="grid gap-3 sm:grid-cols-2">{[
      ["Workspace",info.idle?"Idle":"Busy"],["Provider credential",info.credential_configured?"Configured":"Not configured"],["Supported provider mode",info.provider_ready?"Configured":"Not configured"],["Capture policy",info.limits.capture_mode]
    ].map(([label,value])=><div key={label} className="rounded-lg bg-canvas p-3"><dt className="text-xs text-slate">{label}</dt><dd className="mt-1 font-semibold">{value}</dd></div>)}</dl><p className="text-xs text-slate">Provider configuration is not a connectivity test. No credential values or private paths are exposed here.</p><h2 className="font-semibold">Execution limits</h2><dl className="grid gap-2 sm:grid-cols-2">{Object.entries(info.limits).map(([k,v])=><div key={k} className="flex flex-wrap justify-between gap-2 rounded-lg border border-line p-2 text-sm"><dt>{k.replaceAll("_"," ")}</dt><dd>{v}</dd></div>)}</dl><h2 className="font-semibold">Journal status</h2><dl className="grid gap-2 sm:grid-cols-2">{Object.entries(info.journal).map(([k,v])=><div key={k} className="flex flex-wrap justify-between gap-2 rounded-lg border border-line p-2 text-sm"><dt>{k.replaceAll("_"," ")}</dt><dd>{v.toLocaleString()}</dd></div>)}</dl></div>}</ReadState></Card>
    <Card className="mt-3 p-4"><h2 className="font-semibold">Using PlanForge safely</h2><p className="mt-2 text-sm text-slate">Use only the local workspace. Select a project or start standalone, submit explicitly, inspect execution evidence, then review and authorize saving separately. A failed or lost response may have an unknown outcome; inspect retained records first. Settings are configured by the operator outside this application. Review exact execution evidence and accepted plans in their respective workspaces. Journal maintenance controls remain pending in the replacement frontend.</p></Card></section>;
}
