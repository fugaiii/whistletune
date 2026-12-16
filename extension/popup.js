const $ = (id) => document.getElementById(id);
const toggle = document.querySelector("#sharing [role=switch]");
const star = document.querySelector("#star [role=switch]");
const SITE = { origins: ["https://music.apple.com/*", "http://127.0.0.1/*"] };

function say(status, { good = false, song = "", help = [] } = {}) {
  $("status").textContent = status;
  $("status").classList.toggle("good", good);
  $("song").textContent = song;
  $("song").hidden = !song;
  $("help").replaceChildren(...help.map((part) => (typeof part === "string" ? part : Object.assign(document.createElement("code"), part))));
  $("help").hidden = help.length === 0;
}

const command = (textContent) => ({ textContent });

function show(answer) {
  $("sharing").hidden = $("star").hidden = !answer.ready;
  toggle.checked = answer.sharing;
  if (!answer.ready) return say("Almost there", { help: ["Open a terminal and run ", command("whistletune setup")] });
  if (!answer.sharing) return say("Sharing is off");
  if (answer.discord === "rejected") return say("Discord refused your Application ID", { help: ["Check it with ", command("whistletune setup")] });
  if (answer.discord === "waiting") return say("Discord isn't open", { help: ["Open Discord's desktop app. This can't work with Discord in a browser tab."] });
  if (!answer.song) return say("Ready. Play something on Apple Music.", { good: true });
  const song = [answer.song.title, answer.song.artist].filter(Boolean).join(" – ");
  say(answer.song.playing ? "On your Discord profile" : "Paused", { good: answer.song.playing, song });
}

async function refresh() {
  const allowed = await chrome.permissions.contains(SITE);
  $("access").hidden = allowed;
  if (!allowed) {
    $("sharing").hidden = $("star").hidden = true;
    return say("Your browser hasn't allowed this yet", { help: ["Whistletune needs to see which song plays on music.apple.com."] });
  }
  try {
    show(await program("status"));
  } catch {
    $("sharing").hidden = $("star").hidden = true;
    say("The Whistletune program isn't running", { help: ["Start it with ", command("whistletune restart"), ", or see Help to install it."] });
  }
}

toggle.addEventListener("change", async () => {
  try {
    show(await program("sharing", { on: toggle.checked }));
  } catch {
    refresh();
  }
});

star.addEventListener("change", () => chrome.storage.local.set({ star: star.checked }));

$("access").addEventListener("click", async () => {
  await chrome.permissions.request(SITE);
  refresh();
});

$("port").addEventListener("change", async () => {
  const port = $("port").valueAsNumber;
  if (!$("port").checkValidity() || !port) return;
  await chrome.storage.local.set({ port });
  refresh();
});

chrome.storage.local.get(["port", "star"]).then((saved) => {
  $("port").value = saved.port ?? DEFAULT_PORT;
  star.checked = saved.star === true;
});
refresh();
setInterval(refresh, 2000);
