export function validIdentity(value) {
  return typeof value === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(value);
}
export function routeIdentity(pathname) {
  const match = /^(?:\/projects\/([^/]+))?\/runs\/([^/]+)\/(?:execution|roadmap)(?:\/[^/]+)?\/?$/.exec(pathname);
  if (!match) return null;
  try {
    const projectId = match[1] === undefined ? null : decodeURIComponent(match[1]);
    const runId = decodeURIComponent(match[2]);
    if ((projectId !== null && !validIdentity(projectId)) || !validIdentity(runId)) return null;
    return { projectId, runId };
  } catch { return null; }
}
export function runPath(identity, section) {
  if (!identity || !validIdentity(identity.runId) || (identity.projectId !== null && !validIdentity(identity.projectId)) || !["execution","roadmap"].includes(section)) return null;
  const prefix=identity.projectId===null?"":"/projects/"+encodeURIComponent(identity.projectId);
  return prefix+"/runs/"+encodeURIComponent(identity.runId)+"/"+section;
}
export function planningContext(search) {
  const params=new URLSearchParams(search);
  const contexts=params.getAll("context"),projects=params.getAll("project");
  if(contexts.length>1||projects.length>1)return {valid:false,projectId:null};
  const context=contexts[0]??"standalone",id=projects[0]??null;
  if(context==="standalone"&&id===null)return {valid:true,projectId:null};
  if(context==="project"&&validIdentity(id))return {valid:true,projectId:id};
  return {valid:false,projectId:null};
}
export function projectPath(id,revision) {
  if(!validIdentity(id)||!Number.isSafeInteger(revision)||revision<0)return null;
  return "/projects/"+encodeURIComponent(id)+"/revisions/"+revision+"/roadmap";
}
export function selectedProject(pathname,search) {
  const run=routeIdentity(pathname);
  if(run)return run.projectId;
  const match=/^\/projects\/([^/]+)\/revisions\/(?:compare|[0-9]+\/roadmap(?:\/[^/]+)?)\/?$/.exec(pathname);
  if(match){try{const id=decodeURIComponent(match[1]);return validIdentity(id)?id:null;}catch{return null;}}
  if(pathname==="/planning/new"){const c=planningContext(search);return c.valid?c.projectId:null;}
  if(pathname==="/"||pathname==="/history"){const p=new URLSearchParams(search).getAll("project");return p.length===1&&validIdentity(p[0])?p[0]:null;}
  return null;
}

export function dashboardPanel(pathname) {
  const path=pathname.replace(/\/+$/, "");
  return path==="/planning/new"?"new":path==="/history"?"runs":"projects";
}
export function settingsActive(pathname) {return pathname.replace(/\/+$/, "")==="/settings";}
