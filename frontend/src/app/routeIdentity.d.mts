export interface RunIdentity { projectId: string; runId: string; }
export function routeIdentity(pathname: string): RunIdentity | null;
export function runPath(identity: RunIdentity | null, section: "execution" | "roadmap"): string | null;
