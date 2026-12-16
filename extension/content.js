// Passes messages from page.js to background.js, because a page can't talk to an extension directly.
const tell = (song) => {
  try {
    chrome.runtime.sendMessage({ song }).catch(() => {});
  } catch {
    // the extension was updated or removed while this page stayed open
  }
};

// page.js can't read the extension's settings
async function tellStar() {
  const { star = false } = await chrome.storage.local.get("star");
  window.postMessage({ kind: "whistletune-star", on: star }, location.origin);
}
chrome.storage.onChanged.addListener((changes) => changes.star && tellStar());

let shown = false;

window.addEventListener("message", (event) => {
  if (event.source !== window || event.origin !== location.origin) return;
  if (event.data?.kind === "whistletune-hello") return tellStar();
  if (event.data?.kind !== "whistletune") return;
  shown = event.data.song?.state !== "stopped";
  tell(event.data.song);
});

window.addEventListener("pagehide", () => shown && tell({ state: "stopped" }));
