const $ = (id) => document.getElementById(id);
let data = null;

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function mine() {
  const id = $("server").value.trim();
  if (!data || !/^\d{15,20}$/.test(id)) return null;
  return Number((BigInt(id) >> 22n) % BigInt(data.shard_count));
}

function draw() {
  if (!data) return;
  const own = mine();
  $("found").textContent = own === null ? "" : `Your server is on shard ${own}.`;
  $("totals").replaceChildren(...[
    ["Shards online", `${data.online}/${data.shard_count}`],
    ["Average latency", data.latency === null ? "-" : `${data.latency} ms`],
    ["Servers", data.guilds.toLocaleString()],
    ["Members", data.members.toLocaleString()],
  ].map(([k, v]) => {
    const box = el("div");
    box.append(el("dt", k), el("dd", v));
    return box;
  }));
  if (!data.shards.length) {
    $("shards").textContent = "devBot is still connecting.";
    return;
  }
  $("shards").replaceChildren(...data.shards.map((s) => {
    const card = el("article", undefined, "shard" + (s.online ? "" : " off") + (s.id === own ? " mine" : ""));
    const head = el("h3", `Shard ${s.id}`);
    head.append(el("span", s.online ? "Online" : "Offline"));
    const up = s.since ? Math.max(0, Math.floor((Date.now() / 1000 - s.since) / 60)) : null;
    card.append(head, el("p", [
      `Latency: ${s.latency === null ? "-" : s.latency + " ms"}`,
      `Servers: ${s.guilds.toLocaleString()}`,
      `Members: ${s.members.toLocaleString()}`,
      `Uptime: ${up === null ? "-" : `${Math.floor(up / 60)}h ${up % 60}m`}`,
    ].join("\n")));
    return card;
  }));
}

async function load() {
  try {
    const r = await fetch("/api/status", { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    data = await r.json();
    draw();
  } catch {
    data = null;
    $("totals").replaceChildren();
    $("shards").textContent = "Can't reach devBot. It may be offline; retrying.";
  }
}

$("server").addEventListener("input", draw);
load();
setInterval(load, 10000);
