import { schemas } from "./generated.ts";
import type * as Types from "./generated.ts";

type Schema = {
  $ref?: string; type?: string; const?: unknown; enum?: readonly unknown[];
  anyOf?: readonly Schema[]; properties?: Readonly<Record<string, Schema>>;
  required?: readonly string[]; additionalProperties?: boolean | Schema; items?: Schema;
  pattern?: string; minimum?: number; maximum?: number; exclusiveMinimum?: number;
  exclusiveMaximum?: number; minLength?: number; maxLength?: number;
  minItems?: number; maxItems?: number;
};
export type ContractSchema = Schema;
const registry: Readonly<Record<string,Schema>> = schemas;
export function isObject(value: unknown): value is Record<string,unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function safeJson(value: unknown, depth = 0): boolean {
  if(depth>100) return false;
  if(value===null||typeof value==="boolean"||typeof value==="string") return true;
  if(typeof value==="number") return Number.isFinite(value)&&(!Number.isInteger(value)||Number.isSafeInteger(value));
  if(Array.isArray(value)) return value.every(v=>safeJson(v,depth+1));
  return isObject(value)&&Object.values(value).every(v=>safeJson(v,depth+1));
}
function matches(s: Schema, value: unknown): boolean {
  if(s.$ref) {
    const target=registry[s.$ref.split("/").at(-1)!];
    return !!target&&matches(target,value);
  }
  if(Object.hasOwn(s,"const")&&value!==s.const) return false;
  if(s.enum&&!s.enum.includes(value)) return false;
  if(s.anyOf&&!s.anyOf.some(v=>matches(v,value))) return false;
  switch(s.type) {
    case undefined: return true;
    case "null": return value===null;
    case "boolean": return typeof value==="boolean";
    case "string": {
      if(typeof value!=="string") return false;
      const length=Array.from(value).length;
      return (s.minLength===undefined||length>=s.minLength)&&(s.maxLength===undefined||length<=s.maxLength)&&(!s.pattern||new RegExp(s.pattern).test(value));
    }
    case "integer":
    case "number":
      return typeof value==="number"&&Number.isFinite(value)&&(s.type!=="integer"||Number.isSafeInteger(value))&&
        (s.minimum===undefined||value>=s.minimum)&&(s.maximum===undefined||value<=s.maximum)&&
        (s.exclusiveMinimum===undefined||value>s.exclusiveMinimum)&&(s.exclusiveMaximum===undefined||value<s.exclusiveMaximum);
    case "array": return Array.isArray(value)&&(s.minItems===undefined||value.length>=s.minItems)&&(s.maxItems===undefined||value.length<=s.maxItems)&&(!s.items||value.every(v=>matches(s.items!,v)));
    case "object":
      return isObject(value)&&(s.required??[]).every(k=>Object.hasOwn(value,k))&&Object.entries(value).every(([k,v])=>{
        const prop=s.properties&&Object.hasOwn(s.properties,k)?s.properties[k]:undefined;
        if(prop) return matches(prop,v);
        return s.additionalProperties!==false&&(typeof s.additionalProperties!=="object"||matches(s.additionalProperties,v));
      });
    default: return false;
  }
}
export function conforms(schema: Schema, value: unknown): boolean {
  return safeJson(value)&&matches(schema,value);
}
export function eventPage(value: unknown): value is Types.EventPage { return conforms(schemas.EventPage,value); }
