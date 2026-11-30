import { viewFor } from "./view.js";

const invoke = window.__TAURI__?.core?.invoke;
const app = document.getElementById("app");
const hint = document.getElementById("hint");
const toastEl = document.getElementById("toast");
const qEl = document.getElementById("q");
const favBtn = document.getElementById("favFilter");

const S = {
  colors: [],
  byIndex: new Map(),
  fav: { colors: [], combos: [] },
  favCombos: [],
  combinations: 0,
  query: "",
  results: null,
  selected: null,
  detail: null,
  favOnly: false,
  photo: null,
};

const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const pad = (n) => String(n).padStart(3, "0");

/* The book splits a few inks into variants ("Eugenia Red | A"). The pipe is a table
   artefact, so it renders as a small badge instead. */
const splitName = (name) => {
  const [base, ...rest] = String(name).split("|").map((s) => s.trim());
  return { base, variant: rest.join(" ") };
};
const nameHTML = (name) => {
  const { base, variant } = splitName(name);
  return `${esc(base)}${variant ? `<span class="variant">${esc(variant)}</span>` : ""}`;
};
const cmykOf = (c) => `C${c.cmyk[0]} M${c.cmyk[1]} Y${c.cmyk[2]} K${c.cmyk[3]}`;
const rgbOf = (c) => `R${c.rgb[0]} G${c.rgb[1]} B${c.rgb[2]}`;

/* A query that names one colour directly: the app may open it without asking. Names
   never do, because "pink" has many answers and the list is the answer. */
const isDirect = (q) =>
  /^#?[0-9a-f]{6}$/i.test(q.trim()) || /^\d{1,3}$/.test(q.trim()) || /\d\s*[,/]\s*\d/.test(q) || /^cmyk/i.test(q.trim());

let toastTimer;
function toast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("show"), 1600);
}

async function copy(text, msg) {
  try {
    await navigator.clipboard.writeText(text);
    toast(msg);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    toast(msg);
  }
}

async function call(cmd, args) {
  try {
    return await invoke(cmd, args);
  } catch (e) {
    toast(String(e));
    return null;
  }
}

/* ---------------- data ---------------- */

async function boot() {
  if (!invoke) {
    app.innerHTML = `<p class="empty">This window has to run inside the app: <code>cargo tauri dev</code>.</p>`;
    return;
  }
  const b = await call("boot");
  if (!b) {
    app.innerHTML = `<p class="empty">The dictionary could not be read.</p>`;
    return;
  }
  S.colors = b.colors;
  S.byIndex = new Map(b.colors.map((c) => [c.index, c]));
  S.fav = b.favourites;
  S.favCombos = b.favourite_combos || [];
  S.combinations = b.combinations;
  render();
}

async function search(q) {
  S.query = q.trim();
  S.photo = null;
  if (!S.query) {
    clearResults();
    render();
    return;
  }
  const hits = await call("search", { q: S.query });
  if (!hits) return;
  S.results = hits;
  S.selected = null;
  S.detail = null;
  if (hits.length && (hits.length === 1 || isDirect(S.query))) {
    await select(hits[0].index);
    return;
  }
  render();
}

function clearResults() {
  S.results = null;
  S.selected = null;
  S.detail = null;
}

async function select(index) {
  S.selected = index;
  S.detail = await call("detail", { index });
  render();
}

/* ---------------- markup ---------------- */

function member(c) {
  return `<button class="member" data-copy="${c.hex}" data-copy-msg="copied ${c.hex}" title="${esc(c.name)} — ${c.hex}">
    <span class="fill" style="background:${c.hex}"></span>
    <span class="nm">${nameHTML(c.name)}</span>
    <span class="hx">${c.hex}</span>
  </button>`;
}

function card({ label, en, ids, rank, optimised, id, starred }) {
  const colors = ids.map((i) => S.byIndex.get(i)).filter(Boolean);
  const starrable = id > 0;
  return `<article class="card">
    <div class="top">
      <div class="tag">${esc(label)}${en ? `<em>${esc(en)}</em>` : ""}${
        optimised ? `<span class="optimised"> · optimised</span>` : ""
      }</div>
      <div class="scores">${rank ? `<span class="rank" title="the engine's order for this colour">${rank}</span>` : ""}</div>
    </div>
    <div class="band">${colors.map(member).join("")}</div>
    <div class="foot">
      ${
        starrable
          ? `<button class="btn star" data-act="fav" data-kind="combo" data-id="${id}" aria-pressed="${
              starred ? "true" : "false"
            }" title="Favourite this combination">★</button>`
          : ""
      }
      <button class="btn" data-act="copy-palette" data-ids="${ids.join(",")}" data-label="${esc(label)}">copy</button>
      <button class="btn" data-act="png" data-ids="${ids.join(",")}" data-label="${esc(label)}">png</button>
    </div>
  </article>`;
}

function gridHTML(list) {
  if (!list.length) return "";
  return `<div class="grid">${list
    .map(
      (c) => `<button class="chip" data-select="${c.index}" ${S.selected === c.index ? 'aria-current="true"' : ""}>
      <span class="swatch" style="background:${c.hex}"></span>
      <span class="label" title="${esc(c.name)}">
        <span class="name">${nameHTML(c.name)}</span>
        <span class="no">No. ${pad(c.index)}</span>
        <span class="hx">${c.hex}</span>
      </span>
    </button>`
    )
    .join("")}</div>`;
}

function headHTML(c) {
  const starred = S.fav.colors.includes(c.index);
  const near = S.results?.length === 1 ? S.results[0].matched_from : null;
  return `<div class="head">
    <div class="plate" style="background:${c.hex}"></div>
    <div class="who">
      <h1>${nameHTML(c.name)}</h1>
      <div class="meta">
        <span>No. ${pad(c.index)}</span>
        <span>${c.hex}</span>
        <span>${rgbOf(c)}</span>
        <span>${cmykOf(c)}</span>
        <span>${c.use_count} combinations</span>
      </div>
      ${
        near !== null && near !== undefined && near > 0.6
          ? `<p class="hintline">Nearest printed ink to your value — ΔE ${Number(near).toFixed(1)}.</p>`
          : ""
      }
      <div class="actions">
        <button class="btn star" data-act="fav" data-kind="color" data-id="${c.index}" aria-pressed="${
          starred ? "true" : "false"
        }">★ favourite</button>
        <button class="btn" data-act="copy-colour" data-id="${c.index}">copy code</button>
        <button class="btn" data-act="back">← ${S.results ? "検索 results" : "索引 index"}</button>
      </div>
    </div>
  </div>`;
}

function detailHTML() {
  const d = S.detail;
  if (!d) return "";
  const combos = d.combinations
    .map((k) =>
      card({
        label: `No. ${pad(k.n)}`,
        en: "combination",
        ids: k.ids,
        id: k.n,
        starred: S.fav.combos.includes(k.n),
      })
    )
    .join("");
  const harms = d.harmonies
    .map((h, i) =>
      card({
        label: h.family_jp,
        en: h.family,
        ids: h.ids,
        rank: i + 1, // order, not probability: the engine's outputs are not calibrated
        optimised: h.optimised,
        id: 0, // harmonies are never numbered and never favourited
      })
    )
    .join("");
  return `${headHTML(d.color)}
    <section class="block">
      <div class="section-head"><h2>組み合わせ <em>combinations</em></h2><span class="note">${
        d.combinations.length
      } printed sets, from the book</span></div>
      <div class="cards">${
        combos || `<p class="empty">この色は単独です — this ink is never combined in the book.</p>`
      }</div>
    </section>
    <section class="block">
      <div class="section-head"><h2>調和 <em>harmonies</em></h2><span class="note">generated · never numbered · not from the book</span></div>
      <div class="cards">${harms}</div>
      <p class="hintline">Ranked by the engine — a learned guess at the book's taste (23,329 parameters trained on the 348 combinations), not a verdict. Harmonies reuse only the book's own 159 inks.</p>
    </section>`;
}

function photoHTML() {
  if (!S.photo) return "";
  const pairs = S.photo.extracted
    .map((hex, i) => {
      const c = S.byIndex.get(S.photo.matches[i]);
      if (!c) return "";
      return `<div class="pair">
        <span class="box" style="background:${hex}" title="from the photo"></span>
        <span class="arrow">→</span>
        <button class="member" data-select="${c.index}" title="${esc(c.name)}">
          <span class="box" style="background:${c.hex}"></span>
          <b>${esc(c.name)}</b><small>${c.hex} · from ${hex}</small>
        </button>
      </div>`;
    })
    .join("");
  return `<div class="photo-strip"><span class="note">写真 · photo</span>${pairs}
    <button class="btn" data-act="close-photo" title="Dismiss">×</button></div>`;
}

/* Results reuse the index grid. A single scrolling row left two thirds of the window empty
   and hid names behind a horizontal scrollbar; the grid is the shape this app already has. */
function resultsHTML() {
  const colors = (S.results || []).map((h) => S.byIndex.get(h.index)).filter(Boolean);
  if (!colors.length) return "";
  return `<section class="block"><div class="section-head"><h2>検索 <em>results</em></h2><span class="note">click one for its combinations</span></div>${gridHTML(
    colors
  )}</section>`;
}

function favouritesHTML() {
  const colors = S.colors.filter((c) => S.fav.colors.includes(c.index));
  if (!S.fav.colors.length && !S.favCombos.length) {
    return `<p class="empty">お気に入りなし — star a colour or a combination and it lands here.</p>`;
  }
  let html = "";
  if (S.favCombos.length) {
    html += `<section class="block"><div class="section-head"><h2>組み合わせ <em>starred</em></h2><span class="note">${
      S.favCombos.length
    } saved</span></div><div class="cards">${S.favCombos.map((k) =>
      card({ label: `No. ${pad(k.n)}`, en: "combination", ids: k.ids, id: k.n, starred: true })
    ).join("")}</div></section>`;
  }
  if (colors.length) {
    html += `<section class="block"><div class="section-head"><h2>色 <em>starred</em></h2><span class="note">${
      colors.length
    } saved</span></div>${gridHTML(colors)}</section>`;
  }
  return html;
}

function render() {
  favBtn.setAttribute("aria-pressed", String(S.favOnly));
  document.getElementById("favCount").textContent = S.fav.colors.length + S.fav.combos.length;
  const total = `${S.colors.length} colours · ${S.combinations} combinations · ${
    S.fav.colors.length + S.fav.combos.length
  } favourites`;
  hint.textContent = S.results
    ? `${S.results.length} ${S.results.length === 1 ? "match" : "matches"} for “${S.query}”`
    : total;

    let html = "";
  switch (viewFor(S)) {
    case "detail":
      html = photoHTML() + detailHTML();
      break;
    case "results":
      html = resultsHTML();
      break;
    case "empty":
      html = `<p class="empty">該当なし — nothing matches “${esc(
        S.query
      )}”. Try a name, #hex, rgb, cmyk or 1–159.</p>`;
      break;
    case "favourites":
      html =
        photoHTML() +
        `<div class="section-head"><h2>お気に入り <em>favourites</em></h2><span class="note">${
          S.fav.colors.length + S.fav.combos.length
        } saved</span></div>` +
        favouritesHTML();
      break;
    default:
      html =
        photoHTML() +
        `<section class="block"><div class="section-head"><h2>索引 <em>index</em></h2><span class="note">all 159 inks · click one for its combinations</span></div>` +
        gridHTML(S.colors) +
        `</section>`;
  }

  app.innerHTML = html;
}

/* ---------------- events ---------------- */

let debounce;
qEl.addEventListener("input", () => {
  clearTimeout(debounce);
  debounce = setTimeout(() => search(qEl.value), 90);
});

document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== qEl) {
    e.preventDefault();
    qEl.focus();
  }
  if (e.key === "Escape") {
    // Progressive: leave the page you are on, then the query, then the filter.
    if (S.selected) {
      S.selected = null;
      S.detail = null;
      render();
      return;
    }
    if (S.query || S.results) {
      qEl.value = "";
      S.query = "";
      clearResults();
      render();
      return;
    }
    if (S.favOnly) {
      S.favOnly = false;
      render();
    }
  }
});

favBtn.addEventListener("click", () => {
  S.favOnly = !S.favOnly;
  S.selected = null;
  S.detail = null;
  render();
});

document.getElementById("pick").addEventListener("click", async () => {
  const index = await call("sample_screen");
  if (!index) return;
  qEl.value = "";
  S.query = "";
  S.photo = null;
  S.results = [{ index, matched_from: null }];
  await select(index);
  toast("picked from screen");
});

document.getElementById("photo").addEventListener("click", async () => {
  const out = await call("read_photo");
  if (!out) return;
  const first = S.byIndex.get(out.matches[0]);
  if (!first) {
    toast("could not match the photo to an ink");
    return;
  }
  qEl.value = "";
  S.query = "";
  S.results = null;
  S.photo = out;
  await select(first.index);
});

app.addEventListener("click", async (e) => {
  const t = e.target.closest("[data-select],[data-copy],[data-act]");
  if (!t) return;

  if (t.dataset.copy) {
    await copy(t.dataset.copy, t.dataset.copyMsg || "copied");
    return;
  }

  if (t.dataset.select) {
    await select(Number(t.dataset.select));
    return;
  }

  const act = t.dataset.act;
  if (act === "back") {
    // Back means one step: out of the colour, back to its results if there are any.
    S.selected = null;
    S.detail = null;
    if (!S.results) {
      S.query = "";
      qEl.value = "";
    }
    render();
  } else if (act === "close-photo") {
    S.photo = null;
    render();
  } else if (act === "fav") {
    const id = Number(t.dataset.id);
    const next = await call("toggle_favourite", { kind: t.dataset.kind, id });
    if (!next) return;
    S.fav = next;
    S.favCombos = await call("favourite_combos", {}) || S.favCombos;
    toast(S.fav.combos.includes(id) || S.fav.colors.includes(id) ? "starred" : "unstarred");
    render();
  } else if (act === "copy-colour") {
    const c = S.byIndex.get(Number(t.dataset.id));
    if (c) await copy(`${c.name} — ${c.hex} · ${rgbOf(c)} · ${cmykOf(c)}`, "copied colour");
  } else if (act === "copy-palette") {
    const ids = t.dataset.ids.split(",").map(Number);
    const rows = ids.map((i) => S.byIndex.get(i)).filter(Boolean);
    const width = Math.max(...rows.map((c) => c.name.length));
    const body = rows
      .map((c) => `${c.name.padEnd(width)}  ${c.hex} · ${rgbOf(c)} · ${cmykOf(c)}`)
      .join("\n");
    await copy(`${t.dataset.label}\n${body}`, "copied palette");
  } else if (act === "png") {
    const ids = t.dataset.ids.split(",").map(Number);
    const path = await call("export_png", { ids, label: t.dataset.label || "Haishoku palette" });
    if (path) toast("saved");
  }
});

boot();


