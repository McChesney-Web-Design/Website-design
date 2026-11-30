import {readdirSync,readFileSync,writeFileSync,mkdirSync} from "node:fs";
import assert from "node:assert/strict";
const data = readdirSync(".lighthouseci").filter(n=>n.startsWith("lhr-")&&n.endsWith(".json")).map(n=>JSON.parse(readFileSync(".lighthouseci/"+n,"utf8")));
const groups={};
for (const r of data){
  const key=new URL(r.finalDisplayedUrl||r.finalUrl).port==="8766"?"field":"garden";
  (groups[key] ||= []).push({performance:r.categories.performance.score,accessibility:r.categories.accessibility.score,seo:r.categories.seo.score,
    lcp_ms:r.audits["largest-contentful-paint"].numericValue,cls:r.audits["cumulative-layout-shift"].numericValue});
}
const result={note:"Three mobile lab runs per fictional loopback homepage; noindex intended. Not field INP, rankings or conversion evidence.",sites:{}};
for(const key of ["field","garden"]){
  const runs=groups[key];assert.equal(runs?.length,3);
  const median=Object.fromEntries(Object.keys(runs[0]).map(k=>[k,runs.map(x=>x[k]).sort((a,b)=>a-b)[1]]));
  result.sites[key]={runs,median};
}
mkdirSync("dist/evidence",{recursive:true});
writeFileSync("dist/evidence/performance-summary.json",JSON.stringify(result,null,2)+"\n");
console.log(JSON.stringify(result,null,2));
