// How the extension reaches the Whistletune program. It runs on this computer; nothing here goes to the internet.
const DEFAULT_PORT = 47865;

async function program(path, data) {
  const { port = DEFAULT_PORT } = await chrome.storage.local.get("port");
  const answer = await fetch(`http://127.0.0.1:${port}/v1/${path}`, {
    method: data === undefined ? "GET" : "POST",
    headers: { "X-Whistletune": "1", "Content-Type": "application/json" },
    body: data === undefined ? undefined : JSON.stringify(data),
    cache: "no-store",
    credentials: "omit",
    signal: AbortSignal.timeout(3000),
  });
  if (!answer.ok) throw new Error(`the program answered ${answer.status}`);
  return answer.json();
}
