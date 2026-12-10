import {useState,useCallback,type FormEvent} from "react";
import {Link} from "react-router";
import {Card} from "../../components/ui/Card";
import {Button} from "../../components/ui/Button";
import {Dialog} from "../../components/ui/Dialog";
import {commands,api,useRead} from "../workspace/data";
import {answerBody,blocked,canCancel,canRetry,clarificationQuestions,planningBody} from "../workspace/commands";
import {inputStyle,linkStyle,ReadState,useCommandState} from "../workspace/Shared";
import {runPath} from "../../app/routeIdentity.mjs";
import type {RunRecord,RunDetails} from "../../api/generated";
import type {WorkspaceInfo} from "../../api/client";
import type {Evidence} from "./useEvidence";

export function LiveControls({evidence,run}:{evidence:Evidence;run:RunRecord}){
  const detail=evidence.detail;
  const command=useCommandState();
  const locked=blocked(command)||command.phase==="accepted"||command.phase==="control";
  const [confirm,setConfirm]=useState(false),[retry,setRetry]=useState(false);
  const target={runId:run.run_id,projectId:run.project_id};
  const page=evidence.page?.status;
  // Only current, matching backend state can offer controls. Revalidate at dispatch.
  if(!detail||evidence.error||detail.run.run_id!==run.run_id||detail.run.project_id!==run.project_id)return <Card className="p-4 text-sm">Exact live controls unavailable. Refresh recorded state.</Card>;
  const current:RunDetails={...detail,run,control:page?.control??detail.control,live_pending:page?.live_pending??detail.live_pending,successor_run_id:page?.successor_run_id??detail.successor_run_id,operation_settlement_unknown:page?.operation_settlement_unknown??detail.operation_settlement_unknown};
  const questions=clarificationQuestions(current);
  const successor=current.successor_run_id;
  return <Card className="p-4"><h2 className="font-semibold">Session control</h2><p className="mt-2 text-xs text-slate">Exact target {run.run_id}. Admission, cooperative cancellation and terminal completion are distinct. No navigation-triggered write.</p>
    {successor&&<p className="mt-3 break-all text-sm">Separate automatic recovery successor: <Link className="text-brand underline" to={runPath({projectId:run.project_id,runId:successor},"execution")!+"/live"}>{successor}</Link>. Old run remains exact.</p>}
    <div className="mt-3 flex flex-wrap gap-2"><Button variant="secondary" disabled={locked||!canCancel(current)} onClick={()=>setConfirm(true)}>Request cancellation</Button><Button variant="secondary" disabled={locked||!canRetry(current)} onClick={()=>setRetry(v=>!v)}>{retry?"Close retry form":"Prepare explicit retry"}</Button></div>
    {!canCancel(current)&&!canRetry(current)&&!questions.length&&<p className="mt-2 text-xs text-slate">No eligible live command is reported for this run.</p>}
    {questions.length>0&&<Clarification key={JSON.stringify(questions)} questions={questions} target={target} locked={locked}/>}
    {current.control?.session_state==="waiting_for_input"&&!questions.length&&<p className="mt-2 text-xs text-slate">Waiting session questions unavailable; never reconstruct from diagnostic artifacts.</p>}
    {retry&&canRetry(current)&&<RetryForm target={target} locked={locked}/>}
    <Dialog open={confirm} title="Request cooperative cancellation?" onClose={()=>setConfirm(false)}><p className="text-sm break-all">Cancel exact run {run.run_id}? This requests cooperative cancellation. Remote provider processing may continue; inspect recorded state afterward.</p><div className="mt-4 flex gap-2"><Button variant="secondary" onClick={()=>setConfirm(false)}>Keep running</Button><Button disabled={locked||!canCancel(current)} onClick={()=>{setConfirm(false);void commands.cancel(target);}}>Confirm cancellation</Button></div></Dialog>
  </Card>;
}
type Target={runId:string;projectId:string|null};
function Clarification({questions,target,locked}:{questions:string[];target:Target;locked:boolean}){
  const [answers,setAnswers]=useState<string[]>(()=>questions.map(()=>""));
  return <form className="mt-4 space-y-3 rounded-lg border border-line p-3" onSubmit={e=>{e.preventDefault();if(!locked&&answerBody(answers,questions))void commands.answer(target,questions,answers);}}><h3 className="font-semibold">Current clarification questions</h3>{questions.map((q,i)=><label className="block text-xs" key={i}>{i+1}. {q}<input required className={inputStyle+" mt-1"} value={answers[i]} maxLength={1000} disabled={locked} onChange={e=>setAnswers(old=>old.map((v,j)=>j===i?e.target.value:v))}/></label>)}<p className="text-xs text-slate">Answer each question with up to 1,000 printable characters. Answers start a linked child run, not a new unrelated session.</p><Button type="submit" disabled={locked||!answerBody(answers,questions)}>Submit clarification answers</Button></form>;
}
function RetryForm({target,locked}:{target:Target;locked:boolean}){
  const load=useCallback((signal:AbortSignal)=>api.workspace(signal),[]);
  const {state,refresh}=useRead(load,"retry-policy");
  return <div className="mt-4 rounded-lg border border-line p-3"><h3 className="mb-2 font-semibold">Retry with an explicit new request</h3><ReadState state={state} refresh={refresh}>{info=><RetryFields target={target} locked={locked} info={info}/>}</ReadState></div>;
}
function RetryFields({target,locked,info}:{target:Target;locked:boolean;info:WorkspaceInfo}){
  const [request,setRequest]=useState(""),[hours,setHours]=useState(""),[critic,setCritic]=useState(false),[interactive,setInteractive]=useState(false),[capture,setCapture]=useState<"detailed"|"metadata">(info.limits.capture_mode);
  const draft=planningBody({request,hours,critic,interactive,capture,projectId:target.projectId},info.limits);
  function submit(e:FormEvent){e.preventDefault();if(draft&&!locked&&info.provider_ready)void commands.retry(target,draft);}
  return <form className="space-y-3" onSubmit={submit}><p className="text-xs text-slate">Retype the intended request and options. Historical diagnostic text is never loaded as agent instructions. Context remains {target.projectId??"standalone"}.</p><fieldset disabled={locked} className="space-y-2"><label className="block text-xs">New request<textarea className={inputStyle} value={request} onChange={e=>setRequest(e.target.value)} required/></label><label className="block text-xs">Available effort (hours)<input className={inputStyle} type="number" step="any" value={hours} onChange={e=>setHours(e.target.value)} required/></label><label className="block text-xs"><input type="checkbox" checked={critic} onChange={e=>setCritic(e.target.checked)}/> Critic enabled</label><label className="block text-xs"><input type="checkbox" checked={interactive&&!target.projectId} disabled={!!target.projectId} onChange={e=>setInteractive(e.target.checked)}/> Interactive clarification</label><label className="block text-xs">Capture<select className={inputStyle} value={capture} onChange={e=>setCapture(e.target.value==="metadata"?"metadata":"detailed")}><option value="metadata">Metadata only</option>{info.limits.capture_mode==="detailed"&&<option value="detailed">Detailed</option>}</select></label></fieldset>{!info.provider_ready&&<p className="text-xs text-slate">Provider not configured.</p>}<Button type="submit" disabled={!draft||locked||!info.provider_ready}>Submit linked retry</Button></form>;
}
