// Attach to a same-origin form after configuring the official Turnstile widget.
// The action must be "estimate"; preserve the ID for retries with unchanged fields.
export function connectEstimateForm(form, status, turnstileReset) {
  let id = crypto.randomUUID();
  let lastPayload = "";
  let pending = false;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    if (pending) return;
    const f = new FormData(form);
    const payload = {
      name: String(f.get("name") ?? ""), email: String(f.get("email") ?? ""),
      phone: String(f.get("phone") ?? ""), service: String(f.get("service") ?? ""),
      zip: String(f.get("zip") ?? ""), description: String(f.get("description") ?? ""),
      consent: f.get("consent") === "on", website: String(f.get("website") ?? "")
    };
    const serialized = JSON.stringify(payload);
    if (lastPayload && lastPayload !== serialized) id = crypto.randomUUID();
    lastPayload = serialized;
    pending = true;
    const button = form.querySelector("button[type=submit]");
    if (button) button.disabled = true;
    status.textContent = "Submitting…";
    try {
      const response = await fetch("/api/estimate", {method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({...payload, submissionId: id, token: String(f.get("cf-turnstile-response") ?? "")})});
      const result = await response.json();
      if (response.status === 202 && result.status === "accepted") {
        status.textContent = result.message;
        form.reset(); id = crypto.randomUUID(); lastPayload = "";
      } else {
        status.textContent = result.message || "Unable to confirm acceptance. Please try again or call.";
      }
    } catch { status.textContent = "Unable to confirm acceptance. Please try again or call."; }
    finally {
      pending = false;
      if (button) button.disabled = false;
      turnstileReset?.();
    }
  });
}
