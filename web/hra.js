// Nemocnica HalušKóderi – herná logika (frontend). Backend: hra/server.py

const AVATAR = { clovek: "🤒", server: "🖥️", rozvadzac: "⚡", ucet: "💳", auto: "🚗" };
const S = {}; // stav hry

const $ = (sel) => document.querySelector(sel);
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(cesta, telo) {
  const r = await fetch(cesta, telo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(telo) } : {});
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

function obrazovka(id) {
  document.querySelectorAll(".obrazovka").forEach((o) => o.classList.toggle("aktivna", o.id === id));
}

function dialog(kto, text) {
  $("#dialog-kto").textContent = kto;
  $("#dialog-text").textContent = text;
}

// ------------------------------------------------------------------ úvod
async function nacitajCakaren() {
  const info = await api("/api/info");
  if (info.mock) $("#mock-info").textContent = "⚠️ Mock režim: AI pacient a tím odpovedajú bez modelu (chýba LLM_API_KEY v .env).";
  const pacienti = await api("/api/pacienti");
  $("#cakaren").innerHTML = pacienti.map((p) => `
    <button class="karta-pacienta" onclick="zacni('${p.id}')">
      <div class="avatar">${AVATAR[p.typ] || "❓"}</div>
      <b>${esc(p.meno)}</b><span class="male">${esc(p.domena)}</span>
    </button>`).join("");
}

async function zacni(pid) {
  Object.assign(S, {
    hrac: $("#meno").value.trim() || "Dr. Anonym",
    p: await api(`/api/pacient/${pid}`),
    akcie: [], cena: 0, cas: 0, rady: [], superKrok: 0, hypoteza: "", miestnost: "ambulancia", koniec: false,
  });
  $("#hud-limit").textContent = S.p.cas_limit;
  $("#zapisnik").innerHTML = "";
  $("#hud-meno").textContent = S.hrac;
  obrazovka("hra");
  aktualizujHud();
  chod("ambulancia");
  dialog(S.p.pacient.meno, S.p.pacient.uvod);
}

// ------------------------------------------------------------------ HUD + súper
function aktualizujHud() {
  $("#hud-kroky").textContent = S.akcie.length;
  $("#hud-cena").textContent = S.cena;
  $("#hud-rady").textContent = S.rady.length;
  $("#hud-cas").textContent = S.cas;
  const casPct = Math.min(100, Math.round((100 * S.cas) / S.p.cas_limit));
  $("#cas-pruh").style.width = casPct + "%";
  $(".hodiny").classList.toggle("malo", casPct >= 80);
  const kroky = S.p.super;
  const k = Math.min(S.superKrok, kroky.length);
  const posledny = k > 0 ? kroky[k - 1] : null;
  const pct = posledny ? Math.round(posledny.istota * 100) : 0;
  $("#super-pruh").style.width = pct + "%";
  $("#super-pct").textContent = pct + " % vyriešené";
  $("#super-akcia").textContent = posledny ? posledny.popis : "čaká na prvý ťah";
}

function tahSupera() {
  if (S.superKrok >= S.p.super.length) return;
  S.superKrok++;
  aktualizujHud();
  const s = S.p.super[S.superKrok - 1];
  if (s.akcia === "diagnoza") {
    setTimeout(() => dialog("🏥 Nemocnica sv. Moriartyho", "Súper práve stanovil diagnózu! Ešte stále môžeš byť lepší: správnejší, rýchlejší alebo lacnejší."), 400);
  }
}

// ------------------------------------------------------------------ čas
function minCas(minuty) {
  S.cas += minuty;
  if (S.cas >= S.p.cas_limit && !S.koniec) {
    S.koniec = true;
    aktualizujHud();
    chod("diagnoza");
    dialog("⏱ Primár", "Čas vypršal! Pacient už nemôže čakať. Okamžite stanov diagnózu z toho, čo vieš.");
    return false;
  }
  return true;
}

function mozemKonat() {
  if (S.koniec) {
    dialog("⏱ Primár", "Čas vypršal, už len diagnóza!");
    chod("diagnoza");
    return false;
  }
  return true;
}

// ------------------------------------------------------------------ akcie
function pridajNalez(typ, nazov, text) {
  const d = document.createElement("div");
  d.className = `nalez ${typ}`;
  d.innerHTML = `<b>${esc(nazov)}</b>${esc(text)}`;
  $("#zapisnik").prepend(d);
}

async function akcia(id) {
  if (S.akcie.includes(id) || !mozemKonat()) return;
  const r = await api("/api/akcia", { pacient: S.p.id, id });
  S.akcie.push(id);
  S.cena += r.cena;
  if (r.typ === "otazka") {
    dialog(S.p.pacient.meno, r.text);
    pridajNalez("otazka", r.nazov, r.text);
  } else {
    dialog(r.typ === "archiv" ? "🗄️ Archív" : "🔬 Laborant", `${r.nazov}: ${r.text}`);
    pridajNalez(r.typ, `${r.nazov} (${r.cena} €)`, r.text);
  }
  tahSupera();
  aktualizujHud();
  chod(S.miestnost);
  if (minCas(r.cas)) aktualizujHud();
}

async function volnaOtazka() {
  const inp = $("#volna-text");
  const text = inp.value.trim();
  if (!text || !mozemKonat()) return;
  inp.value = "";
  dialog("Ty", text);
  const r = await api("/api/otazka", { pacient: S.p.id, text });
  dialog(S.p.pacient.meno, r.odpoved);
  if (r.otazka_id && !S.akcie.includes(r.otazka_id)) {
    S.akcie.push(r.otazka_id); // nová informácia = krok
    tahSupera();
  }
  pridajNalez("otazka", `„${text}“`, r.odpoved);
  aktualizujHud();
  chod("ambulancia");
  if (minCas(S.p.cas_otazka)) aktualizujHud(); // aj rozhovor stojí čas
}

async function porada(doktor, uroven) {
  if (!mozemKonat()) return;
  S.hypoteza = ($("#hypoteza")?.value || S.hypoteza).trim();
  dialog("Zasadačka", "Doktor premýšľa…");
  const r = await api("/api/tim", { pacient: S.p.id, doktor, videne: S.akcie, hypoteza: S.hypoteza, uroven });
  S.rady.push(uroven);
  dialog(r.doktor, r.rada);
  pridajNalez("rada", `${r.doktor} · ${S.p.urovne_rady[uroven].nazov} (−${r.trest} b, ${r.cas} min)`, r.rada);
  aktualizujHud();
  if (minCas(r.cas)) aktualizujHud();
}

async function stanovDiagnozu() {
  const text = $("#diag-text").value.trim();
  if (!text) return dialog("Primár", "Najprv napíš, čo pacientovi je.");
  $("#diag-btn").disabled = true;
  dialog("Primár", "Vyhodnocujem…");
  const v = await api("/api/diagnoza", { pacient: S.p.id, text, akcie: S.akcie, rady: S.rady, cas: S.cas, hrac: S.hrac });
  ukazVysledok(v);
}

// ------------------------------------------------------------------ miestnosti
function chod(m) {
  S.miestnost = m;
  document.querySelectorAll(".dvere button").forEach((b) => b.classList.toggle("aktivne", b.dataset.m === m));
  const sc = $("#scena");
  sc.className = `scena m-${m}`;
  sc.innerHTML = MIESTNOSTI[m]();
}

const urobene = (id) => S.akcie.includes(id);

const MIESTNOSTI = {
  ambulancia: () => {
    const pac = S.p.pacient;
    return `<h2>🪑 Ambulancia</h2>
      <div class="pacient-miesto">
        <div class="pacient-avatar">${AVATAR[pac.typ] || "❓"}</div>
        <div class="bublina">${esc(pac.uvod)}</div>
      </div>
      <div class="karta"><b>KARTA PACIENTA: ${esc(pac.meno)}</b><br>${pac.karta.map(esc).join("<br>")}</div>
      <div class="sprievod">${esc(pac.sprievod || "")}</div>
      <div class="tlacidla">${S.p.otazky.map((o) => `
        <button class="${urobene(o.id) ? "hotovo" : ""}" onclick="akcia('${o.id}')">💬 ${esc(o.otazka)} <span class="male">(${S.p.cas_otazka} min)</span></button>`).join("")}
      </div>
      <div class="volna"><input id="volna-text" placeholder="Opýtaj sa vlastnými slovami…" onkeydown="if(event.key==='Enter')volnaOtazka()">
        <button onclick="volnaOtazka()">Spýtať sa</button></div>`;
  },
  vysetrovna: () => mriezkaVysetreni("vysetrovna", "🔬 Vyšetrovňa", "Každé vyšetrenie stojí peniaze a súper medzitým nespí."),
  archiv: () => mriezkaVysetreni("archiv", "🗄️ Archív", "Staré záznamy, denníky, logy. Lacné, ale treba vedieť, čo hľadať."),
  zasadacka: () => `<h2>👨‍⚕️ Zasadačka</h2>
      <p class="male">Tvoj tím ti poradí, ale porada stojí čas aj body. Čím viac chceš počuť, tým dlhšie to trvá. Rozhoduješ ty.</p>
      <label>Tvoja aktuálna hypotéza (pre Skeptika):</label>
      <input id="hypoteza" style="width:100%" value="${esc(S.hypoteza)}" placeholder="napr. preťaženie ohrievačmi">
      <div class="doktori">
        ${doktor("diagnostik", "🧑‍⚕️", "Diagnostik", "navrhne možné príčiny")}
        ${doktor("detektiv", "🔎", "Detektív", "hľadá súvislosti v nálezoch")}
        ${doktor("skeptik", "😈", "Skeptik", "rozbije tvoju hypotézu")}
      </div>`,
  diagnoza: () => `<h2>📋 Diagnóza</h2>
      <p>Čo je skutočnou príčinou ťažkostí pacienta <b>${esc(S.p.pacient.meno)}</b>? Napíš konkrétny mechanizmus, nie len príznak.</p>
      <textarea id="diag-text" placeholder="Príčinou je…"></textarea>
      <p class="male">Zatiaľ: ${S.akcie.length} krokov, ${S.cena} €, ${S.cas} z ${S.p.cas_limit} min, ${S.rady.length} rád od tímu.</p>
      <button id="diag-btn" onclick="stanovDiagnozu()">✅ Stanoviť diagnózu</button>`,
};

function doktor(id, tvar, meno, popis) {
  const u = S.p.urovne_rady;
  return `<div class="doktor"><div class="tvar">${tvar}</div><b>${meno}</b><p class="male">${popis}</p>
    <div class="urovne">${[1, 2, 3].map((n) => `
      <button onclick="porada('${id}', ${n})">${"💡".repeat(n)} ${esc(u[n].nazov)}<small>${u[n].cas} min · −${u[n].body} b</small></button>`).join("")}
    </div></div>`;
}

function mriezkaVysetreni(miestnost, nadpis, popis) {
  const zoznam = S.p.vysetrenia.filter((v) => v.miestnost === miestnost);
  return `<h2>${nadpis}</h2><p class="male">${popis}</p><div class="mriezka">${zoznam.map((v) => `
    <button class="vys-karta ${urobene(v.id) ? "hotovo" : ""}" onclick="akcia('${v.id}')" ${urobene(v.id) ? "disabled" : ""}>
      <span class="cena">${v.cena} € · ${v.cas} min</span><b>${esc(v.nazov)}</b><p>${esc(v.popis)}</p>
    </button>`).join("")}</div>`;
}

// ------------------------------------------------------------------ výsledok
function cestaHtml(cesta) {
  return `<ol>${cesta.map((c) => `<li>${esc(c.popis)}${c.cena ? ` (${c.cena} €)` : ""}</li>`).join("")}<li><b>diagnóza</b></li></ol>`;
}

function ukazVysledok(v) {
  const ja = v.ty, sup = v.super, opt = v.optimum;
  const porazilAI = v.spravne && (!sup.spravne || ja.body > sup.body);
  $("#vysledok-obsah").innerHTML = `
    <div class="verdikt ${v.spravne ? "ok" : "zle"}">${v.spravne ? "✅ Správna diagnóza!" : "❌ Vedľa. Pacient sa vráti…"}</div>
    ${porazilAI ? `<div class="verdikt ok">🏆 Porazil si nemocnicu sv. Moriartyho!</div>` : ""}
    <p class="male">${esc(v.komentar)}</p>
    <div class="pravda"><b>Skutočná príčina:</b> ${esc(v.pravda)}</div>
    <div class="lez"><b>Falošná stopa:</b> ${esc(v.falosna_stopa)}${ja.falosne_stopy ? ` · <b>naletel si na ňu (${ja.falosne_stopy}×)</b>` : ""}</div>
    ${v.rozhodujuce ? `<p>💡 <b>Rozhodujúci krok:</b> ${esc(v.rozhodujuce)}</p>` : ""}
    <div class="trojica">
      <div class="stlpec ja"><h3>🩺 Ty</h3><div class="znamka">${ja.znamka}</div><b>${ja.body} b</b>
        <p>${ja.kroky} krokov · ${ja.cena} € · ${ja.cas} min · ${ja.rady} rád</p>${cestaHtml(ja.cesta)}</div>
      <div class="stlpec sup"><h3>🏥 Sv. Moriarty</h3><div class="znamka">${sup.znamka}</div><b>${sup.body} b</b>
        <p>${sup.kroky} krokov · ${sup.cena} € · ${sup.cas} min · ${sup.spravne ? "správne" : "nesprávne"}</p>${cestaHtml(sup.cesta)}</div>
      <div class="stlpec opt"><h3>🧠 Optimálny postup (AI)</h3><div class="znamka">★</div><b>1000 b</b>
        <p>${opt.kroky} krokov · ${opt.cena} € · ${opt.cas} min</p>${cestaHtml(opt.cesta)}</div>
    </div>
    <p class="male">Bodovanie: správna diagnóza 500 · kroky oproti optimu až 300 · cena oproti optimu až 200 · porada s tímom −10 / −20 / −35 · časový limit ${v.cas_limit} min</p>
    <button onclick="obrazovka('uvod')">🔁 Ďalší pacient</button>
    <button class="odkaz" onclick="zobrazRebricek()">🏆 Rebríček</button>`;
  obrazovka("vysledok");
}

async function zobrazRebricek() {
  const [rb, st] = await Promise.all([api("/api/rebricek"), api("/api/statistiky")]);
  const n = (x) => (x === null || x === undefined ? "–" : x + " %");
  $("#rebricek-obsah").innerHTML = `<h1>🏆 Rebríček</h1>
    <div class="stat-mriezka">
      <div class="stat"><div class="velke-cislo">${st.hier}</div>odohraných hier</div>
      <div class="stat"><div class="velke-cislo">${n(st.spravne_pct)}</div>ľudia správne</div>
      <div class="stat"><div class="velke-cislo">${n(st.ai_spravne_pct)}</div>AI súper správne</div>
      <div class="stat"><div class="velke-cislo">${n(st.falosna_stopa_pct)}</div>ľudí naletelo na falošnú stopu</div>
    </div>
    <p>S tímom doktorov: <b>${n(st.s_timom_pct)}</b> správne · bez tímu: <b>${n(st.bez_timu_pct)}</b></p>
    <table><tr><th>#</th><th>Doktor</th><th>Pacient</th><th>Body</th><th>Kroky</th><th>Rady</th></tr>
    ${rb.map((h, i) => `<tr><td>${i + 1}</td><td>${esc(h.hrac)}</td><td>${esc(h.pacient)}</td><td>${h.body}</td><td>${h.kroky}</td><td>${h.rady}</td></tr>`).join("")}</table>
    <p><button onclick="obrazovka('uvod')">← Späť do čakárne</button></p>`;
  obrazovka("rebricek");
}

document.querySelectorAll(".dvere button").forEach((b) => b.addEventListener("click", () => chod(b.dataset.m)));
nacitajCakaren();
