if (!process.env.CHROME_PATH) throw new Error("Runner-provided sandbox-capable Chrome is required");
module.exports = {ci:{
  collect:{url:["http://127.0.0.1:8766/","http://127.0.0.1:8767/"],numberOfRuns:3,chromePath:process.env.CHROME_PATH},
  assert:{assertions:{
    "categories:performance":["error",{minScore:0.8,aggregationMethod:"median"}],
    "categories:accessibility":["error",{minScore:0.9,aggregationMethod:"median"}]
  }},
  upload:{target:"filesystem",outputDir:"./dist/lighthouse"}
}};
