// Fictional local reports only; print measured per-run category scores.
import {readdirSync,readFileSync} from "node:fs";
import assert from "node:assert/strict";
const reports = readdirSync(".lighthouseci").filter(name=>name.startsWith("lhr-")&&name.endsWith(".json"))
  .map(name=>JSON.parse(readFileSync(".lighthouseci/"+name,"utf8")));
assert.equal(reports.length,3);
const scores = reports.map(report=>({
  performance: report.categories.performance.score,
  accessibility: report.categories.accessibility.score,
  seo: report.categories.seo.score,
}));
const median = key=>scores.map(s=>s[key]).sort((a,b)=>a-b)[1];
console.log(JSON.stringify({fixture:"fictional homepage, local runner",runs:scores,
  median:{performance:median("performance"),accessibility:median("accessibility"),seo:median("seo")}},null,2));
