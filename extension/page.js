// Runs inside music.apple.com and reads what its player (MusicKit) is playing.
// It only reads: it never controls the player and never touches your Apple account.
(() => {
  const KIND = "whistletune";
  const PLAYING = new Set([1, 2, 6, 8, 9]); // loading, playing, seeking, waiting, stalled: the song is "on"
  const PAUSED = 3;
  const EVENTS = ["nowPlayingItemDidChange", "playbackStateDidChange", "playbackDurationDidChange", "queueItemsDidChange"];
  const REPEAT_PLAYING = 5000;
  const REPEAT_PAUSED = 30000;

  const number = (value) => (typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : null);

  function player() {
    try {
      return window.MusicKit?.getInstance?.() ?? null;
    } catch {
      return null; // not ready yet
    }
  }

  function picture(artwork) {
    const url = typeof artwork === "string" ? artwork : artwork?.url;
    return typeof url === "string" ? url.replace("{w}", "1024").replace("{h}", "1024").replace("{c}", "bb").replace("{f}", "jpg") : null;
  }

  function fromPlayer(kit) {
    const item = kit.nowPlayingItem;
    const about = item?.attributes;
    const on = PLAYING.has(kit.playbackState);
    if (!about?.name || !(on || kit.playbackState === PAUSED)) return { state: "stopped" };
    const live = about.isLive === true;
    return {
      state: on ? "playing" : "paused",
      title: about.name,
      artist: about.artistName ?? null,
      album: about.albumName ?? null,
      released: about.releaseDate ?? null,
      art: picture(about.artwork),
      url: about.url ?? null,
      position: live ? null : number(kit.currentPlaybackTime),
      duration: live ? null : number(kit.currentPlaybackDuration) || number(about.durationInMillis / 1000),
      live,
    };
  }

  // In case Apple renames things in its player: the standard information every website gives the browser
  function fromBrowser() {
    const about = navigator.mediaSession?.metadata;
    const sound = [...document.querySelectorAll("audio")].find((audio) => audio.currentSrc && audio.readyState > 0);
    if (!about?.title || !sound || sound.ended) return { state: "stopped" };
    const live = sound.duration === Infinity;
    return {
      state: sound.paused ? "paused" : "playing",
      title: about.title,
      artist: about.artist || null,
      album: about.album || null,
      released: null,
      art: about.artwork?.[0]?.src?.replace(/\/\d+x\d+bb\./, "/1024x1024bb.") ?? null,
      url: null,
      position: live ? null : number(sound.currentTime),
      duration: live ? null : number(sound.duration),
      live,
    };
  }

  let last = { state: "stopped" };
  let lastSent = 0;

  function report(force = false) {
    const kit = player();
    const now = kit ? fromPlayer(kit) : fromBrowser();
    const wait = now.state === "playing" ? REPEAT_PLAYING : REPEAT_PAUSED;
    const changed = ["state", "title", "artist", "album", "duration"].some((key) => now[key] !== last[key]);
    if (!changed && !force && (now.state === "stopped" || Date.now() - lastSent < wait)) return;
    last = now;
    lastSent = Date.now();
    window.postMessage({ kind: KIND, song: now }, location.origin);
  }

  let listening = null;
  function tick() {
    const kit = player();
    if (kit && kit !== listening) {
      listening = kit;
      for (const event of EVENTS) kit.addEventListener(event, () => report());
    }
    report();
  }

  // Jumping to another place in the song
  document.addEventListener("seeked", (event) => event.target instanceof HTMLMediaElement && last.state !== "stopped" && report(true), true);
  window.addEventListener("pageshow", (event) => event.persisted && report(true));
  setInterval(tick, 1000);
  tick();
})();
