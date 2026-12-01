// Copy as lighthouserc.cjs in a private client repo; use local-only filesystem output.
// Install and lock @lhci/cli@0.16.1 and an approved Chrome runner, adapt known pages.
// Set script test:performance to "lhci autorun --config=lighthouserc.cjs".
module.exports = {
  ci: {
    collect: {staticDistDir: "./dist", numberOfRuns: 3,
      url: ["http://localhost/", "http://localhost/services/", "http://localhost/contact/"]},
    assert: {assertions: {
      "categories:performance": ["error", {minScore: 0.8, aggregationMethod: "median"}],
      "categories:accessibility": ["error", {minScore: 0.9, aggregationMethod: "median"}],
      "categories:seo": ["error", {minScore: 0.9, aggregationMethod: "median"}]
    }},
    upload: {target: "filesystem", outputDir: "./private/lighthouse"}
  }
};
