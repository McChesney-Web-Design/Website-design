import {test} from "node:test";
import assert from "node:assert/strict";
import {handle} from "../../operations/forms/worker.mjs";

const origin = "https://practice.example";
const data = {name: "Fictional Tester", email: "test@example.com", phone: "555-0100",
  service: "Testing", zip: "00000", description: "Synthetic only", consent: true,
  token: "synthetic", submissionId: "11111111-1111-4111-8111-111111111111", website: ""};
const env = {CLIENT_ID: "practice", ALLOWED_ORIGIN: origin, TURNSTILE_SECRET: "mock", RESEND_API_KEY: "mock",
  FORM_FROM: "forms@example.com", FORM_TO: "owner@example.com", FORM_LIMIT: {limit: async () => ({success:true})}};
function request(payload = data, headers = {}) {
  return new Request(origin + "/api/estimate", {method: "POST", body: JSON.stringify(payload),
    headers: {"Content-Type":"application/json", Origin:origin, "CF-Connecting-IP":"192.0.2.1", ...headers}});
}
const response = (value, status=200) => new Response(JSON.stringify(value), {status});
const verified = () => response({success:true, hostname:"practice.example", action:"estimate"});
const noFetch = () => { throw new Error("must not fetch"); };
test("accepts provider request, not delivery, with fixed recipient and idempotency", async () => {
  let calls = 0;
  const res = await handle(request(), env, async (url, options) => {
    calls++;
    if (calls === 1) return verified();
    assert.equal(url, "https://api.resend.com/emails");
    assert.deepEqual(JSON.parse(options.body).to, ["owner@example.com"]);
    assert.equal(options.headers["Idempotency-Key"], "practice/estimate/" + data.submissionId);
    return response({id:"mock-id"});
  });
  assert.equal(res.status, 202);
  assert.equal((await res.json()).status, "accepted");
  assert.equal(calls, 2);
});
test("invalid input, unexpected recipient, honeypot and consent fail", async () => {
  for (const changes of [{email:"bad"},{to:"other@example.com"},{website:"bot"},{consent:false},{description:"x".repeat(9000)}]) {
    assert.equal((await handle(request({...data,...changes}),env,noFetch)).status,400);
  }
});
test("wrong origin rejected", async () => assert.equal((await handle(request(data,{Origin:"https://other.example"}),env,noFetch)).status,403));
test("missing rate binding fails closed", async () => assert.equal((await handle(request(),{...env,FORM_LIMIT:undefined},noFetch)).status,503));
test("rate limit blocks request", async () => assert.equal((await handle(request(),{...env,FORM_LIMIT:{limit:async()=>({success:false})}},noFetch)).status,429));
test("Turnstile hostname/action mismatch",async()=>assert.equal((await handle(request(),env,async()=>response({success:true,hostname:"other.example",action:"estimate"}))).status,400));
test("Turnstile rejected",async()=>assert.equal((await handle(request(),env,async()=>response({success:false}))).status,400));
test("provider quota fails without success",async()=>{
  let calls=0;
  assert.equal((await handle(request(),env,async()=>++calls===1?verified():response({},429))).status,503);
  assert.equal(calls,2);
});
test("provider server failure retries with same key",async()=>{
  let calls=0, keys=[];
  const result=await handle(request(),env,async(_,opts)=>{
    if(++calls===1)return verified();
    keys.push(opts.headers["Idempotency-Key"]);return response({},500);
  });
  assert.equal(result.status,503); assert.equal(calls,3); assert.equal(keys[0],keys[1]);
});
test("unexpected success body cannot claim acceptance",async()=>{
  let calls=0;
  assert.equal((await handle(request(),env,async()=>++calls===1?verified():response({unexpected:true}))).status,503);
});
test("duplicate retries keep key",async()=>{
  const keys = [];
  for(let n=0;n<2;n++){
    let calls=0;
    await handle(request(),env,async(_,opts)=>{if(++calls===1)return verified();keys.push(opts.headers["Idempotency-Key"]);return response({id:"same"});});
  }
  assert.equal(keys[0],keys[1]);
});
