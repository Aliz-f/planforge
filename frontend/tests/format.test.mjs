import {test} from "node:test";
import assert from "node:assert/strict";
import {compactIdentity,displayDate,displayDuration,displayStatus} from "../src/components/ui/format.ts";
test("friendly identity is display only and keeps both ends",()=>{assert.equal(compactIdentity("3c44f1ee998a422ebdd229138cd68286"),"3c44f1ee…d68286");assert.equal(compactIdentity("T1"),"T1");assert.equal(compactIdentity(null),"Unavailable");});
test("timestamp formatting preserves offset and uses explicit time zone",()=>{assert.match(displayDate("2026-12-09T19:36:17.614+00:00","Europe/Helsinki"),/^9 Dec 2026 · 21:36:17 (EET|GMT\+2)$/);assert.equal(displayDate("not a date"),"Timestamp unavailable");assert.equal(displayDate("2026-12-09T19:36:17"),"Timestamp unavailable");});
test("durations and states are readable without altering stored records",()=>{assert.equal(displayDuration(50674),"50.67 s");assert.equal(displayDuration(60001),"1 min 0 s");assert.equal(displayDuration(10),"10 ms");assert.equal(displayDuration(null),"Unavailable");assert.equal(displayStatus("waiting_for_input"),"Waiting for input");});
