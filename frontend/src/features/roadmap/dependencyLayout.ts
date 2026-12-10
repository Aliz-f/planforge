import type {Task} from "../../api/generated";
type DependencyTask=Pick<Task,"id"|"depends_on">;
export const nodeWidth=200,nodeHeight=108,columnGap=76,rowGap=22;
const natural=(a:string,b:string)=>a.localeCompare(b,"en",{numeric:true});
export function dependencyLayout(all:readonly DependencyTask[],visible:readonly DependencyTask[]){
  const byId=new Map(all.map(t=>[t.id,t])),rank=new Map<string,number>(),remaining=new Set(byId.keys());
  // Stable topological layers from the complete recorded graph, not the filtered page.
  while(remaining.size){
    const ready=[...remaining].filter(id=>byId.get(id)!.depends_on.every(dep=>!byId.has(dep)||rank.has(dep))).sort(natural);
    if(!ready.length)break;
    for(const id of ready){rank.set(id,Math.max(0,...byId.get(id)!.depends_on.filter(dep=>rank.has(dep)).map(dep=>rank.get(dep)!+1)));remaining.delete(id);}
  }
  const unresolved=visible.filter(t=>remaining.has(t.id)).map(t=>t.id);
  const levels=[...new Set(visible.map(t=>rank.get(t.id)??-1))].sort((a,b)=>a===-1?1:b===-1?-1:a-b);
  const columns=levels.map(level=>visible.filter(t=>(rank.get(t.id)??-1)===level).sort((a,b)=>natural(a.id,b.id)));
  const visibleIds=new Set(visible.map(t=>t.id));
  const rawEdges=visible.flatMap(t=>t.depends_on.filter(dep=>visibleIds.has(dep)&&rank.has(dep)&&rank.has(t.id)&&rank.get(dep)!<rank.get(t.id)!).map(dep=>({from:dep,to:t.id})));
  const col=new Map(columns.flatMap((ts,i)=>ts.map(t=>[t.id,i] as const)));
  const long=rawEdges.filter(e=>col.get(e.to)!-col.get(e.from)!>1);
  const top=30+long.length*8,maxRows=Math.max(1,...columns.map(ts=>ts.length));
  const positions=new Map(columns.flatMap((ts,i)=>ts.map((t,j)=>[t.id,{x:20+i*(nodeWidth+columnGap),y:top+(maxRows-ts.length)*(nodeHeight+rowGap)/2+j*(nodeHeight+rowGap),layer:levels[i]}] as const)));
  const edges=rawEdges.map(e=>{
    const a=positions.get(e.from)!,b=positions.get(e.to)!,x=a.x+nodeWidth,y=a.y+nodeHeight/2,z=b.x,w=b.y+nodeHeight/2;
    const lane=long.indexOf(e);
    const path=lane>=0?`M ${x} ${y} H ${x+24} V ${14+lane*8} H ${z-24} V ${w} H ${z-3}`:`M ${x} ${y} H ${(x+z)/2} V ${w} H ${z-3}`;
    return {...e,path};
  });
  return {positions,edges,unresolved,width:Math.max(nodeWidth+40,columns.length*(nodeWidth+columnGap)-columnGap+40),height:top+maxRows*(nodeHeight+rowGap)+10};
}
