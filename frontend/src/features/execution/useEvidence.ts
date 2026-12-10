import {useEffect,useRef,useState} from "react";
import {ApiFailure} from "../../api/client";
import {EventAccumulator,observeRun,settled} from "../../api/events";
import type {Artifact,EventPage,JournalEvent,RunDetails} from "../../api/generated";
import type {RunIdentity} from "../../app/routeIdentity.mjs";
import {api} from "../workspace/data";
import {useCommandState} from "../workspace/Shared";
export type Evidence={detail:RunDetails|null;page:EventPage|null;events:readonly JournalEvent[];artifacts:readonly Artifact[];source:string;error:string|null};
const empty:Evidence={detail:null,page:null,events:[],artifacts:[],source:"Connecting",error:null};
export function useEvidence(identity:RunIdentity){
  const {runId,projectId}=identity;
  const [evidence,setEvidence]=useState<Evidence>(empty);
  const [generation,setGeneration]=useState(0);
  const acc=useRef<EventAccumulator|null>(null);
  const command=useCommandState();
  const control=command.phase==="control"?command.run.run.run_id:null;
  const identityChecked=(d:RunDetails|EventPage)=>{
    if(d.run.run_id!==runId||d.run.project_id!==projectId)throw new ApiFailure(0,"identity_mismatch","This run does not belong to the requested project context.");
  };
  useEffect(()=>{
    const abort=new AbortController();
    const state=acc.current??new EventAccumulator(runId);acc.current=state;
    const update=(patch:Partial<Evidence>)=>{if(!abort.signal.aborted)setEvidence(old=>({...old,...patch}));};
    update({source:"Connecting",error:null});
    void (async()=>{
      try{
        const detail=await api.run(runId,abort.signal);identityChecked(detail);
        update({detail});
        for await(const received of observeRun(api,state,abort.signal,{onStatus:status=>update({source:status==="reconnecting"?"Reconnecting from last verified cursor":status==="polling"?"Bounded read-only polling":"Connecting"})})){
          if(abort.signal.aborted)return;
          identityChecked(received.page);
          update({page:received.page,events:state.events,artifacts:state.artifacts,source:received.source==="stream"?"SSE observation":"Polling observation"});
        }
        if(abort.signal.aborted)return;
        if(state.page&&settled(state.page)){
          const final=await api.run(runId,abort.signal);identityChecked(final);
          update({detail:final,source:"Retained settled record"});
        }
      }catch(error){
        if(abort.signal.aborted)return;
        if(error instanceof ApiFailure&&(error.code==="identity_mismatch"||error.status===404||error.code==="invalid_event_page")){
          acc.current=null;setEvidence({...empty,source:"Unavailable",error:error.message});return;
        }
        update({source:"Observation paused",error:error instanceof ApiFailure?error.message:"Execution evidence unavailable."});
      }
    })();
    return ()=>abort.abort();
    // Exact identity remounts this component; refresh is an explicit new read.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[runId,projectId,generation]);
  useEffect(()=>{if(control===runId){acc.current=null;setEvidence(empty);setGeneration(n=>n+1);}},[control,runId]);
  function refresh(){acc.current=null;setEvidence(empty);setGeneration(n=>n+1);}
  function resume(){setGeneration(n=>n+1);}
  return {evidence,refresh,resume};
}
