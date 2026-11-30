// Demonstration only: presets, no PII, no network, no collection.
const action = document.getElementById("estimate-action");
if (action) action.addEventListener("click", () => {
  const selection = document.getElementById("project-type").value;
  document.getElementById("estimate-status").textContent = selection + " — example inquiry only. No inquiry was sent.";
});
