if (typeof importScripts === "function") importScripts("program.js"); // Chromium; Firefox loads it from the manifest

const FIELDS = ["state", "title", "artist", "album", "released", "art", "color", "url", "position", "duration", "live", "favourite"];

chrome.runtime.onMessage.addListener((message, sender, answer) => {
  if (sender.id !== chrome.runtime.id || !sender.tab || sender.tab.incognito || !message?.song) return false;
  const song = { tab: sender.tab.id };
  for (const field of FIELDS) song[field] = message.song[field] ?? null;
  program("state", song).catch(() => {}).finally(() => answer()); // not running: nothing to do, the popup says so
  return true;
});
