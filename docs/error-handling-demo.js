// Mintly error handling, in one runnable file.   Run:  node docs/error-handling-demo.js
//
// This is a small JavaScript copy of the three ideas used in the real project.
// Nothing here calls the network: failures are simulated, so it runs anywhere.
//
//   1. Every AI failure becomes ONE error type, caught in ONE place, and the
//      tutor shows lesson text instead (backend/app/services/tutor/llm.py and pipeline.py).
//   2. The API client turns any failure into a readable message, and a 401
//      logs the student out (frontend/src/api.ts).
//   3. A rate limiter answers 429 when someone tries too often (backend/app/ratelimit.py).

// ---------------------------------------------------------------- 1. AI failures
class LLMUnavailable extends Error {}

/** A fake Ollama call. `mode` picks which way it fails. */
async function askOllama(mode) {
  switch (mode) {
    case "down":
      throw Object.assign(new Error("connect ECONNREFUSED"), { kind: "network" });
    case "no-model":
      throw Object.assign(new Error("404"), { kind: "http", status: 404 });
    case "bad-reply":
      return { unexpected: "shape" }; // no message.content
    case "empty":
      return { message: { content: "   " } };
    default:
      return { message: { content: "An emergency fund is money kept aside for urgent costs." } };
  }
}

// Each library error is translated to LLMUnavailable (llm.py, OllamaProvider.generate).
async function generate(mode) {
  let reply;
  try {
    reply = await askOllama(mode);
  } catch (error) {
    if (error.kind === "http") throw new LLMUnavailable(`Ollama returned ${error.status} (is the model pulled?)`);
    throw new LLMUnavailable("Could not reach Ollama");
  }
  const text = reply?.message?.content?.trim();
  if (text === undefined) throw new LLMUnavailable("Ollama sent a reply in an unexpected format");
  if (!text) throw new LLMUnavailable("Ollama returned an empty answer");
  return text;
}

const BEST_LESSON_CHUNK = "An emergency fund is money you keep aside only for urgent costs that you did not plan for.";

// The ONE place that handles it (pipeline.py): fall back to the lesson text.
async function tutorAnswer(mode) {
  try {
    return { outcome: "answered", answer: await generate(mode) };
  } catch (error) {
    if (!(error instanceof LLMUnavailable)) throw error; // a real bug must not be hidden
    console.log(`   (logged: tutor is using the offline fallback: ${error.message})`);
    return { outcome: "offline", label: "Offline mode: showing the lesson text", answer: BEST_LESSON_CHUNK };
  }
}

// ---------------------------------------------------------------- 2. API client
const storage = { token: "abc.def.ghi" }; // stands in for localStorage

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

// FastAPI sends {detail: "text"} or {detail: [{msg: "..."}]} (api.ts, errorMessage).
function errorMessage(body, fallback) {
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) return (detail[0].msg ?? fallback).replace(/^Value error, /, "");
  return fallback;
}

/** `fakeFetch` returns {status, body} or throws, like the browser's fetch. */
async function request(fakeFetch) {
  let response;
  try {
    response = await fakeFetch();
  } catch {
    throw new ApiError(0, "Cannot reach the server. Is the backend running?");
  }
  if (response.status === 401 && storage.token) {
    storage.token = null; // our token is no longer valid: forget it, show the login page
    console.log("   (token cleared, student sent to the login page)");
  }
  if (response.status >= 400) throw new ApiError(response.status, errorMessage(response.body, `Request failed (${response.status})`));
  return response.body;
}

// ---------------------------------------------------------------- 3. Rate limiter
const requests = new Map();

function checkRateLimit(key, limit, windowSeconds, now = Date.now() / 1000) {
  const recent = (requests.get(key) ?? []).filter((t) => now - t <= windowSeconds);
  if (recent.length >= limit) {
    const retryAfter = Math.floor(windowSeconds - (now - recent[0])) + 1;
    requests.set(key, recent);
    return { status: 429, body: { detail: `Too many attempts. Try again in ${retryAfter} seconds.` } };
  }
  recent.push(now);
  requests.set(key, recent);
  return { status: 200, body: {} };
}

// ---------------------------------------------------------------- run the demo
async function show(title, work) {
  console.log(`\n${title}`);
  try {
    console.log("   result:", JSON.stringify(await work()));
  } catch (error) {
    console.log(`   student sees: "${error.message}"${error.status !== undefined ? `  [status ${error.status}]` : ""}`);
  }
}

(async () => {
  console.log("=== 1. AI failures: the tutor never breaks ===");
  for (const mode of ["ok", "down", "no-model", "bad-reply", "empty"]) {
    await show(`Ollama mode: ${mode}`, () => tutorAnswer(mode));
  }

  console.log("\n=== 2. API client: failures become readable messages ===");
  await show("Server unreachable", () => request(async () => { throw new Error("network"); }));
  storage.token = null; // someone logging in has no token yet, so a 401 here only shows the message
  await show("Wrong password at the login form (401)", () => request(async () => ({ status: 401, body: { detail: "Wrong email or password" } })));
  await show("Locked lesson (403)", () => request(async () => ({ status: 403, body: { detail: "Level 2 is locked. Score 70% or more on the Level 1 quiz to unlock it." } })));
  await show("Invalid input (422)", () => request(async () => ({ status: 422, body: { detail: [{ msg: "Value error, Password is too long" }] } })));
  storage.token = "abc.def.ghi";
  await show("Expired session (401 with a token)", () => request(async () => ({ status: 401, body: { detail: "Not logged in" } })));
  await show("Server crash with no JSON body (500)", () => request(async () => ({ status: 500, body: null })));

  console.log("\n=== 3. Rate limit: 8 login attempts per 5 minutes ===");
  const t0 = 1_000_000;
  for (let attempt = 1; attempt <= 10; attempt++) {
    const r = checkRateLimit("login:asha@example.com", 8, 300, t0 + attempt);
    console.log(`   attempt ${String(attempt).padStart(2)}: ${r.status}${r.status === 429 ? "  " + r.body.detail : ""}`);
  }
  const later = checkRateLimit("login:asha@example.com", 8, 300, t0 + 400);
  console.log(`   6 minutes later: ${later.status}  (the window has passed, so it works again)`);
})();
