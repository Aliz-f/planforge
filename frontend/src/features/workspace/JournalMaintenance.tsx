import {useCallback,useState,type FormEvent} from "react";
import {Link} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {api,commands,useRead} from "./data";
import {ReadState,inputStyle,useCommandState} from "./Shared";
import {canDeleteJournal} from "./commands";
import {validIdentity} from "../../app/routeIdentity.mjs";

export function JournalMaintenance({idle}:{idle:boolean}){
  const command=useCommandState(),locked=!idle||command.phase!=="idle";
  const [purge,setPurge]=useState(""),[id,setId]=useState(""),[selected,setSelected]=useState<string|null>(null);
  function lookup(e:FormEvent){e.preventDefault();if(validIdentity(id))setSelected(id);}
  return <Card className="mt-3 border-amber-300 p-4 space-y-4">
    <h2 className="font-semibold text-amber-900">Local journal maintenance</h2><p className="text-xs font-semibold text-amber-900">Destructive diagnostic-history actions</p>
    <p className="text-sm text-slate">These explicit operations may permanently remove diagnostic history, including evidence needed for replay, recovery or a live unsaved plan. They do not delete saved project revisions. Export needed evidence first. Retention settings are configured by the operator. Backend protection remains authoritative.</p>
    {!idle&&<p role="status" className="text-sm">Maintenance requires an idle workspace. Refresh workspace status when execution settles.</p>}
    <form className="space-y-2 border-t border-line pt-3" onSubmit={e=>{e.preventDefault();if(!locked&&purge==="PURGE"){setPurge("");void commands.purgeJournal(purge);}}}>
      <h3 className="font-semibold">Apply configured retention policy</h3>
      <label className="block text-xs font-semibold">Type PURGE to confirm retention<input className={inputStyle} value={purge} onChange={e=>setPurge(e.target.value)} maxLength={5} disabled={locked} autoComplete="off"/></label>
      <Button type="submit" variant="secondary" disabled={locked||purge!=="PURGE"}>Apply retention policy</Button>
    </form>
    <div className="space-y-2 border-t border-line pt-3">
      <h3 className="font-semibold">Delete one exact terminal journal record</h3>
      <p className="text-xs text-slate">Find the run ID in <Link to="/history" className="text-brand underline">run history</Link>. Inspect its current status before confirming deletion.</p>
      <form className="flex flex-wrap items-end gap-2" onSubmit={lookup}>
        <label className="flex-1 min-w-0 text-xs font-semibold">Journal run ID<input className={inputStyle} value={id} onChange={e=>{setId(e.target.value);setSelected(null);}} maxLength={64} autoComplete="off"/></label>
        <Button type="submit" variant="secondary" disabled={!validIdentity(id)}>Inspect journal record</Button>
      </form>
      {selected&&<ExactDeletion key={selected} id={selected} locked={locked}/>}
    </div>
  </Card>;
}
function ExactDeletion({id,locked}:{id:string;locked:boolean}){
  const load=useCallback((signal:AbortSignal)=>api.run(id,signal),[id]);
  const {state,refresh}=useRead(load,"journal-delete:"+id);
  const [confirm,setConfirm]=useState("");
  return <ReadState state={state} refresh={refresh}>{detail=>{
    const eligible=detail.run.run_id===id&&canDeleteJournal(detail);
    return <form className="space-y-2 rounded-lg border border-line p-3" onSubmit={e=>{e.preventDefault();if(!locked&&eligible&&confirm===id){setConfirm("");void commands.deleteJournal({runId:id,projectId:detail.run.project_id},confirm);}}}>
      <p className="break-all text-sm">Exact journal {detail.run.run_id} · {detail.run.project_id??"Standalone"} · {detail.run.state}</p>
      {!eligible&&<p role="status" className="text-xs">This record is not currently eligible for deletion (active, unsettled, protected or live save available). Refresh to inspect again.</p>}
      <Button variant="secondary" onClick={()=>{setConfirm("");refresh();}}>Refresh exact journal status</Button>
      <label className="block text-xs font-semibold">Type the exact run ID to confirm deletion<input className={inputStyle} value={confirm} onChange={e=>setConfirm(e.target.value)} maxLength={64} autoComplete="off" disabled={locked||!eligible}/></label>
      <Button type="submit" variant="secondary" disabled={locked||!eligible||confirm!==id}>Delete journal record</Button>
    </form>;
  }}</ReadState>;
}
