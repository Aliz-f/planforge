export function routeIdentity(pathname) {
  const match = /^\/projects\/([^/]+)\/runs\/([^/]+)\/(?:execution|roadmap)(?:\/[^/]+)?\/?$/.exec(pathname);
  if (!match) return null;
  try {
    const projectId = decodeURIComponent(match[1]);
    const runId = decodeURIComponent(match[2]);
    if (!projectId || !runId || /[\/\\\u0000-\u001f\u007f]/.test(projectId + runId)) return null;
    return { projectId, runId };
  } catch { return null; }
}
export function runPath(identity, section) {
  if (!identity || !["execution", "roadmap"].includes(section)) return null;
  return `/projects/${encodeURIComponent(identity.projectId)}/runs/${encodeURIComponent(identity.runId)}/${section}`;
}
