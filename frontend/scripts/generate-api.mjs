// Deterministic generator for the JSON Schema subset in PlanForge's committed OpenAPI 3.1.
// Unsupported shapes fail rather than silently widening a typed field.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function generate(document) {
  if (!document.openapi.startsWith("3.1.")) throw Error("Expected OpenAPI 3.1");
  const schemas = document.components.schemas;
  const quote = JSON.stringify;
  function render(s) {
    for (const k of ["allOf", "oneOf", "not", "prefixItems", "if", "patternProperties", "unevaluatedProperties"])
      if (k in s) throw Error("Unsupported schema keyword " + k);
    if (s.$ref) {
      const name = s.$ref.split("/").at(-1);
      if (!s.$ref.startsWith("#/components/schemas/") || !Object.hasOwn(schemas, name)) throw Error("Unknown schema reference");
      return name;
    }
    if (Object.hasOwn(s, "const")) return quote(s.const);
    if (s.enum) return s.enum.map(quoteValue => quote(quoteValue)).join(" | ");
    if (s.anyOf) return s.anyOf.map(render).join(" | ");
    if (!s.type) return "unknown";
    if (s.type === "integer" || s.type === "number") return "number";
    if (["string", "boolean", "null"].includes(s.type)) return s.type;
    if (s.type === "array") return "Array<" + render(s.items) + ">";
    if (s.type !== "object") throw Error("Unsupported schema type " + s.type);
    const fields = Object.entries(s.properties ?? {}).map(([k, v]) =>
      quote(k) + ((s.required ?? []).includes(k) ? "" : "?") + ": " + render(v) + ";");
    if (s.additionalProperties && typeof s.additionalProperties === "object")
      fields.push("[key: string]: " + render(s.additionalProperties) + ";");
    else if (!fields.length && s.additionalProperties !== false) fields.push("[key: string]: unknown;");
    return fields.length ? "{ " + fields.join(" ") + " }" : "Record<string, never>";
  }
  // Remove descriptive metadata; preserve the validation-relevant subset, including unconstrained payloads.
  function project(s) {
    render(s);
    const result = {};
    for (const k of ["$ref","type","const","enum","required","pattern","minimum","maximum","exclusiveMinimum","exclusiveMaximum","minLength","maxLength","minItems","maxItems"])
      if (Object.hasOwn(s,k)) result[k]=s[k];
    if (s.properties) result.properties=Object.fromEntries(Object.entries(s.properties).map(([k,v])=>[k,project(v)]));
    if (s.items) result.items=project(s.items);
    if (s.anyOf) result.anyOf=s.anyOf.map(project);
    if (Object.hasOwn(s,"additionalProperties")) result.additionalProperties=typeof s.additionalProperties==="boolean"?s.additionalProperties:project(s.additionalProperties);
    return result;
  }
  const lines=["// GENERATED from docs/openapi.json. Do not edit; run node scripts/generate-api.mjs.", ""];
  for (const [name, s] of Object.entries(schemas)) {
    if (!/^[A-Za-z][A-Za-z0-9_]*$/.test(name)) throw Error("Invalid schema name");
    lines.push("export type " + name + " = " + render(s) + ";");
  }
  const specs={};
  lines.push("", "export type Operations = {");
  for (const [path, methods] of Object.entries(document.paths)) for (const [method, op] of Object.entries(methods)) {
    if (!["get","post"].includes(method)) throw Error("Unsupported HTTP method");
    const key=method.toUpperCase()+" "+path;
    const params=where=>{const p=(op.parameters??[]).filter(v=>v.in===where); return {type:"object",properties:Object.fromEntries(p.map(v=>[v.name,v.schema])),required:p.filter(v=>v.required).map(v=>v.name),additionalProperties:false};};
    const request=op.requestBody?.content?.["application/json"]?.schema;
    const successes=Object.entries(op.responses).filter(([k])=>/^2\d\d$/.test(k));
    if(successes.length!==1) throw Error("Ambiguous success response");
    const [status, response]=successes[0];
    const content=response.content;
    const json=content["application/json"]?.schema;
    const mode=content["text/event-stream"]?"stream":content["application/x-ndjson"]?"export":"json";
    if(mode==="json"&&!json) throw Error("Missing JSON schema");
    lines.push("  "+quote(key)+": { path: "+render(params("path"))+"; query: "+render(params("query"))+"; body: "+(request?render(request):"never")+"; response: "+(mode==="json"?render(json):mode==="stream"?"ReadableStream<Uint8Array>":"Blob")+" };");
    specs[key]={method:method.toUpperCase(),path,status:Number(status),mode,pathParams:project(params("path")),query:project(params("query")),...(request?{body:project(request)}:{}),...(mode==="json"?{response:project(json)}:{})};
  }
  lines.push("};","export type OperationKey = keyof Operations;","");
  lines.push("export const schemas = "+JSON.stringify(Object.fromEntries(Object.entries(schemas).map(([k,v])=>[k,project(v)])),null,2)+" as const;");
  lines.push("export const operations = "+JSON.stringify(specs,null,2)+" as const;","");
  return lines.join("\n");
}
if (process.argv[1] && fileURLToPath(import.meta.url)===process.argv[1]) {
  const input=new URL("../../docs/openapi.json",import.meta.url);
  const target=new URL("../src/api/generated.ts",import.meta.url);
  const output=generate(JSON.parse(readFileSync(input,"utf8")));
  if (process.argv.includes("--check")) {
    if(readFileSync(target,"utf8")!==output) throw Error("Generated frontend API contract is stale");
    console.log("Generated frontend API contract matches OpenAPI.");
  } else writeFileSync(target,output);
}
