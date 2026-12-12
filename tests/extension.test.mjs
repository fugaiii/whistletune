// node --test tests/extension.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const read = (name) => readFileSync(new URL(`../extension/${name}`, import.meta.url), "utf8");
const manifest = (name) => JSON.parse(read(`manifest.${name}.json`));

const SULFUR = {
  attributes: {
    name: "Sulfur", artistName: "Slipknot", albumName: "All Hope Is Gone", releaseDate: "2008-07-07", durationInMillis: 277800,
    url: "https://music.apple.com/us/album/sulfur/1524813205?i=1524813577", artwork: { url: "https://is1-ssl.mzstatic.com/a/{w}x{h}bb.jpg", bgColor: "1a0404" },
  },
};

function page({ kit = null, metadata = null, audio = [], pixel = null } = {}) {
  const sent = [];
  const timers = [];
  const clock = { now: 1_000_000 };
  const window = { postMessage: (message, origin) => sent.push({ ...message.song, origin, kind: message.kind }), addEventListener() {} };
  if (kit) {
    kit.handlers = {};
    kit.addEventListener = (name, handler) => (kit.handlers[name] = handler);
    window.MusicKit = { getInstance: () => kit };
  }
  const pictures = [];
  class Image {
    set src(url) { pictures.push(url); }
    async decode() { if (!pixel) throw new Error("no picture"); }
  }
  const canvas = { getContext: () => ({ drawImage() {}, getImageData: () => ({ data: Array.from({ length: 32 * 32 }, () => [...pixel, 255]).flat() }) }) };
  vm.runInNewContext(read("page.js"), {
    Image,
    window, location: { origin: "https://music.apple.com" }, navigator: { mediaSession: { metadata } }, HTMLMediaElement: class {},
    document: { createElement: () => canvas, querySelectorAll: () => audio, addEventListener() {} }, setInterval: (f) => timers.push(f), Date: { now: () => clock.now },
  });
  return { sent, pictures, wait: (seconds) => { for (let i = 0; i < seconds; i++) { clock.now += 1000; timers.forEach((f) => f()); } } };
}

test("a playing song is read exactly", () => {
  const { sent } = page({ kit: { nowPlayingItem: SULFUR, playbackState: 2, currentPlaybackTime: 8, currentPlaybackDuration: 277.8 } });
  assert.deepEqual(sent, [{
    kind: "whistletune", origin: "https://music.apple.com", state: "playing", title: "Sulfur", artist: "Slipknot", album: "All Hope Is Gone",
    released: "2008-07-07", art: "https://is1-ssl.mzstatic.com/a/1024x1024bb.jpg", color: "1a0404", url: SULFUR.attributes.url, position: 8, duration: 277.8, live: false,
  }]);
});

test("reports every 5 s while playing, every 30 s while paused, and at once on a change", () => {
  const kit = { nowPlayingItem: SULFUR, playbackState: 2, currentPlaybackTime: 8, currentPlaybackDuration: 277.8 };
  const { sent, wait } = page({ kit });
  wait(10);
  assert.equal(sent.length, 3);
  kit.playbackState = 3;
  kit.handlers.playbackStateDidChange();
  assert.equal(sent.at(-1).state, "paused");
  wait(60);
  assert.equal(sent.length, 6);
  kit.playbackState = 4;
  wait(60);
  assert.equal(sent.at(-1).state, "stopped");
  assert.equal(sent.length, 7);
});

test("the cover's average colour is read once, from a tiny copy", async () => {
  const kit = { nowPlayingItem: SULFUR, playbackState: 2, currentPlaybackTime: 8, currentPlaybackDuration: 277.8 };
  const { sent, pictures, wait } = page({ kit, pixel: [90, 107, 8] });
  await new Promise(setImmediate);
  wait(10);
  assert.equal(sent.at(-1).color, "5a6b08");
  assert.deepEqual(pictures, ["https://is1-ssl.mzstatic.com/a/32x32bb.jpg"]);
  const grey = page({ kit, pixel: [40, 40, 40] });
  await new Promise(setImmediate);
  grey.wait(5);
  assert.equal(grey.sent.at(-1).color, "282828");
});

test("nothing is sent when nothing plays", () => {
  assert.equal(page({ kit: { nowPlayingItem: null, playbackState: 0 } }).sent.length, 0);
  assert.equal(page().sent.length, 0);
});

test("live radio has no length", () => {
  const { sent } = page({ kit: { nowPlayingItem: { attributes: { name: "Apple Music 1", isLive: true } }, playbackState: 2, currentPlaybackTime: 5, currentPlaybackDuration: Infinity } });
  assert.deepEqual([sent[0].title, sent[0].live, sent[0].position, sent[0].duration], ["Apple Music 1", true, null, null]);
});

test("still works when Apple's player object is gone", () => {
  const metadata = { title: "Sulfur", artist: "Slipknot", album: "X", artwork: [{ src: "https://is1-ssl.mzstatic.com/a/96x96bb.jpg" }] };
  const { sent } = page({ metadata, audio: [{ currentSrc: "x", readyState: 4, currentTime: 3, duration: 100, paused: false, ended: false }] });
  assert.deepEqual([sent[0].title, sent[0].position, sent[0].art], ["Sulfur", 3, "https://is1-ssl.mzstatic.com/a/1024x1024bb.jpg"]);
});

test("the background only passes on known fields, and nothing from private windows", async () => {
  let listener;
  const asked = [];
  vm.runInNewContext(`${read("program.js")}\n${read("background.js")}`, {
    AbortSignal, JSON, Error, fetch: async (url, options) => (asked.push({ url, ...options }), { ok: true, json: async () => ({}) }),
    chrome: { runtime: { id: "me", onMessage: { addListener: (f) => (listener = f) } }, storage: { local: { get: async () => ({}) } } },
  });
  const send = (message, sender) => new Promise((done) => listener(message, sender, done) || done("ignored"));
  const song = { state: "playing", title: "Sulfur", cookies: "secret" };
  assert.equal(await send({ song }, { id: "me", tab: { id: 4, incognito: true } }), "ignored");
  assert.equal(await send({ song }, { id: "somebody else", tab: { id: 4 } }), "ignored");
  await send({ song }, { id: "me", tab: { id: 4, incognito: false } });
  assert.equal(asked.length, 1);
  assert.equal(asked[0].url, "http://127.0.0.1:47865/v1/state");
  assert.equal(asked[0].headers["X-Whistletune"], "1");
  const body = JSON.parse(asked[0].body);
  assert.deepEqual([body.tab, body.title, "cookies" in body], [4, "Sulfur", false]);
});

test("the two manifests only differ where the browsers do", () => {
  const { browser_specific_settings, background: a, ...firefox } = manifest("firefox");
  const { minimum_chrome_version, background: b, ...chromium } = manifest("chromium");
  assert.deepEqual(firefox, chromium);
  assert.deepEqual(firefox.permissions, ["storage"]);
  assert.deepEqual(firefox.host_permissions, ["https://music.apple.com/*", "http://127.0.0.1/*"]);
  assert.deepEqual(browser_specific_settings.gecko.data_collection_permissions.required, ["websiteContent"]);
});
