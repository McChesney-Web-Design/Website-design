const {chromium} = require("playwright");
module.exports = {
  ci: {
    collect: {
      staticDistDir: "./site",
      url: ["http://localhost/"],
      numberOfRuns: 3,
      chromePath: chromium.executablePath()
    },
    assert: {assertions: {
      "categories:performance": ["error", {minScore:0.8,aggregationMethod:"median"}],
      "categories:accessibility": ["error", {minScore:0.9,aggregationMethod:"median"}],
      "categories:seo": ["error", {minScore:0.9,aggregationMethod:"median"}]
    }},
    upload: {target:"filesystem",outputDir:"./private/lighthouse"}
  }
};
