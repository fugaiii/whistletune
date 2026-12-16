// Runs inside music.apple.com and reads what its player (MusicKit) is playing.
// It only reads: it never controls the player and never changes anything in your Apple account.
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

  // The cover's average colour, for the pause icon. Uses a tiny copy from the same Apple server as the cover itself.
  // Colourful parts count more than black, white and grey ones; otherwise nearly every cover would be grey.
  const colors = new Map();

  async function average(url) {
    const image = new Image();
    image.crossOrigin = "anonymous";
    image.src = url.replace(/\/1024x1024(\w*)\./, "/32x32$1.");
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 32;
    const context = canvas.getContext("2d");
    context.drawImage(image, 0, 0, 32, 32);
    const { data } = context.getImageData(0, 0, 32, 32);
    const sum = [0, 0, 0];
    let all = 0;
    for (let i = 0; i < data.length; i += 4) {
      const pixel = data.slice(i, i + 3);
      const weight = 0.02 + (Math.max(...pixel) - Math.min(...pixel)) / 255;
      all += weight;
      pixel.forEach((value, c) => (sum[c] += weight * value ** 2)); // squared: closer to how eyes mix light
    }
    return sum.map((total) => Math.round(Math.sqrt(total / all)).toString(16).padStart(2, "0")).join("");
  }

  function color(url, fallback = null) {
    if (!url) return null;
    if (!colors.has(url)) {
      if (colors.size > 50) colors.clear();
      colors.set(url, fallback);
      average(url).then((value) => colors.set(url, value), () => {}); // can't be read: keep Apple's own background colour
    }
    return colors.get(url);
  }

  // Is this song one of your favourites? Only looked up if you turned the star on in the popup.
  // Apple's own star in the player bar isn't enough: the page only fills it in once the mouse has been over it.
  let starOn = false;
  const favourite = { id: null, value: false, button: null, since: 0 };

  async function askApple(kit, id) {
    const kind = /^\d+$/.test(id) ? "songs" : "library-songs";
    const answer = await kit.api.music(`/v1/me/ratings/${kind}/${encodeURIComponent(id)}`);
    if (favourite.id !== id || !starOn) return; // already another song
    favourite.value = answer?.data?.data?.[0]?.attributes?.value === 1;
    report();
  }

  function isFavourite(kit, item) {
    const id = item.attributes.playParams?.catalogId ?? item.id;
    if (!starOn || !kit.isAuthorized || typeof id !== "string" || !id) {
      favourite.id = null;
      return false;
    }
    const button = document.querySelector('[data-testid="player-bar"] [data-testid="favorite-button"]')?.classList.contains("is-favorited") ?? null;
    if (favourite.id !== id) {
      Object.assign(favourite, { id, value: false, button, since: Date.now() });
      askApple(kit, id).catch(() => {}); // no rating, or no answer: no star
    } else if (button !== favourite.button) {
      // You clicked the star. Right after a song change, it's only the page catching up.
      if (button !== null && favourite.button !== null && Date.now() - favourite.since > 3000) favourite.value = button;
      favourite.button = button;
    }
    return favourite.value;
  }

  window.addEventListener("message", (event) => {
    if (event.source !== window || event.origin !== location.origin || event.data?.kind !== "whistletune-star") return;
    starOn = event.data.on === true;
    favourite.id = null;
    report();
  });

  function fromPlayer(kit) {
    const item = kit.nowPlayingItem;
    const about = item?.attributes;
    const on = PLAYING.has(kit.playbackState);
    if (!about?.name || !(on || kit.playbackState === PAUSED)) return { state: "stopped" };
    const live = about.isLive === true;
    const art = picture(about.artwork);
    return {
      state: on ? "playing" : "paused",
      title: about.name,
      artist: about.artistName ?? null,
      album: about.albumName ?? null,
      released: about.releaseDate ?? null,
      art,
      color: color(art, about.artwork?.bgColor ?? null),
      url: about.url ?? null,
      position: live ? null : number(kit.currentPlaybackTime),
      duration: live ? null : number(kit.currentPlaybackDuration) || number(about.durationInMillis / 1000),
      live,
      favourite: !live && isFavourite(kit, item),
    };
  }

  // In case Apple renames things in its player: the standard information every website gives the browser
  function fromBrowser() {
    const about = navigator.mediaSession?.metadata;
    const sound = [...document.querySelectorAll("audio")].find((audio) => audio.currentSrc && audio.readyState > 0);
    if (!about?.title || !sound || sound.ended) return { state: "stopped" };
    const live = sound.duration === Infinity;
    const art = about.artwork?.[0]?.src?.replace(/\/\d+x\d+bb\./, "/1024x1024bb.") ?? null;
    return {
      state: sound.paused ? "paused" : "playing",
      title: about.title,
      artist: about.artist || null,
      album: about.album || null,
      released: null,
      art,
      color: color(art),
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
    const changed = ["state", "title", "artist", "album", "duration", "favourite"].some((key) => now[key] !== last[key]);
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
  window.postMessage({ kind: "whistletune-hello" }, location.origin); // asks content.js whether the star is on
  setInterval(tick, 1000);
  tick();
})();
