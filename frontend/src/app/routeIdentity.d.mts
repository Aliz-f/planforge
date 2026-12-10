export interface RunIdentity { projectId: string | null; runId: string; }
export function validIdentity(value: unknown): value is string;
export function routeIdentity(pathname: string): RunIdentity | null;
export function runPath(identity: RunIdentity | null, section: "execution" | "roadmap"): string | null;
export function planningContext(search: string): {valid:boolean;projectId:string|null};
export function projectPath(id:string,revision:number):string|null;
export function selectedProject(pathname:string,search:string):string|null;

export function dashboardPanel(pathname:string):"projects"|"runs"|"new";
export function settingsActive(pathname:string):boolean;
