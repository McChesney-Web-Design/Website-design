if (!process.env.CHROME_PATH) throw new Error("An approved sandbox-capable Chrome is required");
module.exports = {
  ci: {
    collect: {
      staticDistDir: "./site",
      url: ["http://localhost/"],
      numberOfRuns: 3,
      chromePath: process.env.CHROME_PATH
    },
    assert: {assertions: {
      "categories:performance": ["error", {minScore:0.8,aggregationMethod:"median"}],
      "categories:accessibility": ["error", {minScore:0.9,aggregationMethod:"median"}],
      "categories:seo": ["error", {minScore:0.9,aggregationMethod:"median"}]
    }},
    upload: {target:"filesystem",outputDir:"./private/lighthouse"}
  }
};
