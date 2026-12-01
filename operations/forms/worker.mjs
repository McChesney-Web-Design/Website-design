// One Worker and approved recipient per client. No database or request-body logs.
const json = (body, status = 200) => new Response(JSON.stringify(body), {
  status, headers: {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"}
});
const unavailable = () => json({status: "unavailable", message: "Unable to confirm acceptance. Please try again or call the business."}, 503);
const email = v => typeof v === "string" && v.length <= 254 && /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(v);
const uuid = v => typeof v === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v);

async function readBody(request) {
  const reader = request.body?.getReader();
  if (!reader) throw new Error("empty");
  let bytes = 0;
  const decoder = new TextDecoder("utf-8", {fatal: true});
  let text = "";
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      bytes += value.length;
      if (bytes > 8192) throw new Error("too large");
      text += decoder.decode(value, {stream: true});
    }
    return JSON.parse(text + decoder.decode());
  } finally { await reader.cancel().catch(() => {}); }
}

function clean(value, max, min = 0) {
  if (typeof value !== "string") throw new Error("invalid field");
  const result = value.trim().replace(/\r\n/g, "\n");
  if (result.length > max || result.length < min || /[\u0000-\u0009\u000b-\u001f\u007f]/.test(result))
    throw new Error("invalid field");
  return result;
}

function validate(body) {
  if (!body || Array.isArray(body) || typeof body !== "object") throw new Error("invalid body");
  const allowed = new Set(["name", "email", "phone", "service", "zip", "description", "consent", "token", "submissionId", "website"]);
  if (Object.keys(body).some(k => !allowed.has(k))) throw new Error("unexpected field");
  if (body.consent !== true || !uuid(body.submissionId) || !email(body.email) || body.website)
    throw new Error("invalid submission");
  const fields = {
    name: clean(body.name, 100, 1), email: clean(body.email, 254, 3),
    phone: clean(body.phone ?? "", 40), service: clean(body.service, 100, 1),
    zip: clean(body.zip ?? "", 20), description: clean(body.description, 2000, 1)
  };
  if (fields.phone && !/^[+0-9() .-]+$/.test(fields.phone)) throw new Error("invalid phone");
  const token = clean(body.token, 2048, 1);
  return {fields, token, id: body.submissionId.toLowerCase()};
}

export async function handle(request, env, fetcher = fetch) {
  const url = new URL(request.url);
  if (url.pathname !== "/api/estimate") {
    return env.ASSETS ? env.ASSETS.fetch(request) : json({status: "not_found"}, 404);
  }
  if (request.method !== "POST") return json({status: "method_not_allowed"}, 405);
  if (!env.CLIENT_ID || !env.ALLOWED_ORIGIN || !env.TURNSTILE_SECRET || !env.RESEND_API_KEY ||
      !email(env.FORM_TO) || !email(env.FORM_FROM) || typeof env.FORM_LIMIT?.limit !== "function") return unavailable();
  if (url.origin !== env.ALLOWED_ORIGIN || request.headers.get("Origin") !== env.ALLOWED_ORIGIN)
    return json({status: "forbidden"}, 403);
  if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get("content-type") ?? ""))
    return json({status: "invalid_content_type"}, 415);
  if (Number(request.headers.get("content-length")) > 8192) return json({status: "too_large"}, 413);
  const ip = request.headers.get("CF-Connecting-IP");
  if (!ip) return unavailable();
  let submission;
  try { submission = validate(await readBody(request)); }
  catch { return json({status: "invalid", message: "Please check the requested fields."}, 400); }

  try {
    // Approximate edge rate limit. Use a stricter provider budget/alert if required.
    if (!(await env.FORM_LIMIT.limit({key: `${env.CLIENT_ID}:ip:${ip}`})).success ||
        !(await env.FORM_LIMIT.limit({key: `${env.CLIENT_ID}:total`})).success)
      return json({status: "rate_limited", message: "Please wait before trying again."}, 429);
    const turnstile = await fetcher("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({secret: env.TURNSTILE_SECRET, response: submission.token, remoteip: ip}),
      signal: AbortSignal.timeout(7000)
    });
    if (!turnstile.ok) return unavailable();
    const verification = await turnstile.json();
    if (verification.success !== true || verification.hostname !== url.hostname || verification.action !== "estimate")
      return json({status: "verification_failed", message: "Please refresh the verification and try again."}, 400);
    const fields = submission.fields;
    const body = {
      from: env.FORM_FROM, to: [env.FORM_TO], reply_to: fields.email, subject: "Website estimate request",
      text: Object.entries(fields).map(([k, v]) => `${k}: ${v}`).join("\n")
    };
    const options = {
      method: "POST", headers: {"Content-Type": "application/json", Authorization: `Bearer ${env.RESEND_API_KEY}`,
        "Idempotency-Key": `${env.CLIENT_ID}/estimate/${submission.id}`}, body: JSON.stringify(body)
    };
    // A bounded retry uses the same idempotency key. Do not retry 4xx except rate limits.
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const response = await fetcher("https://api.resend.com/emails", {...options, signal: AbortSignal.timeout(7000)});
        if (response.ok) {
          const result = await response.json();
          if (typeof result.id !== "string" || !result.id) return unavailable();
          return json({status: "accepted", message: "Your request was accepted for delivery. If you do not hear back, please call the business."}, 202);
        }
        if (response.status !== 429 && response.status < 500) return unavailable();
        // Avoid immediately repeating quota/rate-limit failures; preserve the submission ID on user retry.
        if (response.status === 429) return unavailable();
      } catch { /* timeout/unexpected response: retry once, same key */ }
    }
    return unavailable();
  } catch { return unavailable(); }
}

export default { fetch(request, env) { return handle(request, env); } };
