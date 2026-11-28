// HalušKóderi Hospital game logic. Backend: hra/server.py

const AVATAR = new Map([
  ["clovek", "🤒"], ["server", "🖥️"], ["rozvadzac", "⚡"], ["ucet", "💳"],
  ["auto", "🚗"], ["router", "📶"],
]);

function patientAvatar(type) {
  return AVATAR.get(type) ?? "🩺";
}
const S = {}; // Game state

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

// ------------------------------------------------------------------ Lobby
async function nacitajCakaren() {
  const info = await api("/api/info");
  if (info.mock) $("#mock-info").textContent = "⚠️ Mock mode: the patient and team reply without a model (no LLM_API_KEY in .env).";
  const pacienti = await api("/api/pacienti");
  $("#cakaren").innerHTML = pacienti.map((p) => `
    <button class="karta-pacienta" onclick="zacni('${p.id}')">
      <div class="avatar">${patientAvatar(p.typ)}</div>
      <b>${esc(p.meno)}</b><span class="male">${esc(p.domena)}</span>
    </button>`).join("");
}

async function zacni(pid) {
  Object.assign(S, {
    hrac: $("#meno").value.trim() || "Dr. Anonymous",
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

// ------------------------------------------------------------------ HUD and rival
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
  $("#super-pct").textContent = pct + "% complete";
  $("#super-akcia").textContent = posledny ? posledny.popis : "waiting for the first move";
}

function tahSupera() {
  if (S.superKrok >= S.p.super.length) return;
  S.superKrok++;
  aktualizujHud();
  const s = S.p.super[S.superKrok - 1];
  if (s.akcia === "diagnoza") {
    setTimeout(() => dialog("🏥 St. Moriarty’s Hospital", "The rival just submitted a diagnosis. You can still beat them with a more accurate, faster, or cheaper investigation."), 400);
  }
}

// ------------------------------------------------------------------ Time
function minCas(minuty) {
  S.cas += minuty;
  if (S.cas >= S.p.cas_limit && !S.koniec) {
    S.koniec = true;
    aktualizujHud();
    chod("diagnoza");
    dialog("⏱ Chief of Medicine", "Time is up. Submit a diagnosis based on what you know.");
    return false;
  }
  return true;
}

function mozemKonat() {
  if (S.koniec) {
    dialog("⏱ Chief of Medicine", "Time is up. You can only submit a diagnosis now.");
    chod("diagnoza");
    return false;
  }
  return true;
}

// ------------------------------------------------------------------ Actions
function pridajNalez(typ, nazov, text) {
  const entry = document.createElement("li");
  const article = document.createElement("article");
  const source = document.createElement("p");
  const title = document.createElement("h4");
  const finding = document.createElement("p");
  entry.classList.add("nalez", typ);
  source.className = "entry-source";
  source.textContent = { otazka: "Patient interview", vysetrenie: "Examination",
    archiv: "Archive record", rada: "Team consultation" }[typ] ?? "";
  title.textContent = nazov;
  finding.textContent = text;
  article.append(source, title, finding);
  entry.append(article);
  $("#zapisnik").append(entry);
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
    dialog(r.typ === "archiv" ? "🗄️ Archive" : "🔬 Lab technician", `${r.nazov}: ${r.text}`);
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
  dialog("You", text);
  const r = await api("/api/otazka", { pacient: S.p.id, text });
  dialog(S.p.pacient.meno, r.odpoved);
  if (r.otazka_id && !S.akcie.includes(r.otazka_id)) {
    S.akcie.push(r.otazka_id); // New information counts as a move
    tahSupera();
  }
  pridajNalez("otazka", `„${text}“`, r.odpoved);
  aktualizujHud();
  chod("ambulancia");
  if (minCas(S.p.cas_otazka)) aktualizujHud(); // Conversations also use time
}

async function porada(doktor, uroven) {
  if (!mozemKonat()) return;
  S.hypoteza = ($("#hypoteza")?.value || S.hypoteza).trim();
  dialog("Consultation Room", "The doctor is thinking…");
  const r = await api("/api/tim", { pacient: S.p.id, doktor, videne: S.akcie, hypoteza: S.hypoteza, uroven });
  S.rady.push(uroven);
  dialog(r.doktor, r.rada);
  pridajNalez("rada", `${r.doktor} · ${S.p.urovne_rady[uroven].nazov} (−${r.trest} pts, ${r.cas} min)`, r.rada);
  aktualizujHud();
  if (minCas(r.cas)) aktualizujHud();
}

async function stanovDiagnozu() {
  const text = $("#diag-text").value.trim();
  if (!text) return dialog("Chief of Medicine", "Describe what is wrong with the patient first.");
  $("#diag-btn").disabled = true;
  dialog("Chief of Medicine", "Assessing your diagnosis…");
  const v = await api("/api/diagnoza", { pacient: S.p.id, text, akcie: S.akcie, rady: S.rady, cas: S.cas, hrac: S.hrac });
  ukazVysledok(v);
}

// ------------------------------------------------------------------ Rooms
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
    return `<h2>🪑 Consulting Room</h2>
      <div class="pacient-miesto">
        <div class="pacient-avatar">${patientAvatar(pac.typ)}</div>
        <div class="bublina">${esc(pac.uvod)}</div>
      </div>
      <div class="karta"><b>PATIENT CHART: ${esc(pac.meno)}</b><br>${pac.karta.map(esc).join("<br>")}</div>
      <div class="sprievod">${esc(pac.sprievod || "")}</div>
      <div class="tlacidla">${S.p.otazky.map((o) => `
        <button class="${urobene(o.id) ? "hotovo" : ""}" onclick="akcia('${o.id}')">💬 ${esc(o.otazka)} <span class="male">(${S.p.cas_otazka} min)</span></button>`).join("")}
      </div>
      <div class="volna"><input id="volna-text" placeholder="Ask in your own words…" onkeydown="if(event.key==='Enter')volnaOtazka()">
        <button onclick="volnaOtazka()">Ask</button></div>`;
  },
  vysetrovna: () => mriezkaVysetreni("vysetrovna", "🔬 Examination Room", "Every examination costs money while the rival keeps working."),
  archiv: () => mriezkaVysetreni("archiv", "🗄️ Archive", "Old records, diaries, and logs. They are cheap if you know what to look for."),
  zasadacka: () => `<h2>👨‍⚕️ Consultation Room</h2>
      <p class="male">The team can advise you. Consultations cost time and points, and more detailed advice costs more.</p>
      <label>Your current hypothesis (for the Skeptic):</label>
      <input id="hypoteza" style="width:100%" value="${esc(S.hypoteza)}" placeholder="e.g. overloaded by the heaters">
      <div class="doktori">
        ${doktor("diagnostik", "🧑‍⚕️", "Diagnostician", "Suggests possible causes")}
        ${doktor("detektiv", "🔎", "Detective", "Connects the findings")}
        ${doktor("skeptik", "😈", "Skeptic", "Challenges your hypothesis")}
      </div>`,
  diagnoza: () => `<h2>📋 Diagnosis</h2>
      <p>What is the underlying cause of the problem for <b>${esc(S.p.pacient.meno)}</b>? Explain the mechanism behind the symptoms.</p>
      <textarea id="diag-text" placeholder="The cause is…"></textarea>
      <p class="male">So far: ${S.akcie.length} moves, ${S.cena} €, ${S.cas} of ${S.p.cas_limit} min, ${S.rady.length} consultations.</p>
      <button id="diag-btn" onclick="stanovDiagnozu()">✅ Submit diagnosis</button>`,
};

function doktor(id, tvar, meno, popis) {
  const u = S.p.urovne_rady;
  return `<div class="doktor"><div class="tvar">${tvar}</div><b>${meno}</b><p class="male">${popis}</p>
    <div class="urovne">${[1, 2, 3].map((n) => `
      <button onclick="porada('${id}', ${n})">${"💡".repeat(n)} ${esc(u[n].nazov)}<small>${u[n].cas} min · −${u[n].body} pts</small></button>`).join("")}
    </div></div>`;
}

function mriezkaVysetreni(miestnost, nadpis, popis) {
  const zoznam = S.p.vysetrenia.filter((v) => v.miestnost === miestnost);
  return `<h2>${nadpis}</h2><p class="male">${popis}</p><div class="mriezka">${zoznam.map((v) => `
    <button class="vys-karta ${urobene(v.id) ? "hotovo" : ""}" onclick="akcia('${v.id}')" ${urobene(v.id) ? "disabled" : ""}>
      <span class="cena">${v.cena} € · ${v.cas} min</span><b>${esc(v.nazov)}</b><p>${esc(v.popis)}</p>
    </button>`).join("")}</div>`;
}

// ------------------------------------------------------------------ Result
function cestaHtml(cesta) {
  return `<ol>${cesta.map((c) => `<li>${esc(c.popis)}${c.cena ? ` (${c.cena} €)` : ""}</li>`).join("")}<li><b>diagnosis</b></li></ol>`;
}

function ukazVysledok(v) {
  const ja = v.ty, sup = v.super, opt = v.optimum;
  const porazilAI = v.spravne && (!sup.spravne || ja.body > sup.body);
  $("#vysledok-obsah").innerHTML = `
    <header class="case-review-heading"><h2>Outcome and evidence</h2></header>
    <div class="verdikt ${v.spravne ? "ok" : "zle"}">${v.spravne ? "✅ Correct diagnosis!" : "❌ Incorrect diagnosis."}</div>
    ${porazilAI ? `<div class="verdikt ok">🏆 You beat St. Moriarty’s Hospital!</div>` : ""}
    <p class="male">${esc(v.komentar)}</p>
    <div class="pravda"><b>Root cause:</b> ${esc(v.pravda)}</div>
    <div class="lez"><b>Red herring:</b> ${esc(v.falosna_stopa)}${ja.falosne_stopy ? ` · <b>followed (${ja.falosne_stopy}×)</b>` : ""}</div>
    ${v.rozhodujuce ? `<p>💡 <b>Decisive step:</b> ${esc(v.rozhodujuce)}</p>` : ""}
    <div class="trojica">
      <div class="stlpec ja"><h3>🩺 You</h3><div class="znamka">${ja.znamka}</div><b>${ja.body} pts</b>
        <p>${ja.kroky} moves · ${ja.cena} € · ${ja.cas} min · ${ja.rady} consultations</p>${cestaHtml(ja.cesta)}</div>
      <div class="stlpec sup"><h3>🏥 St. Moriarty</h3><div class="znamka">${sup.znamka}</div><b>${sup.body} pts</b>
        <p>${sup.kroky} moves · ${sup.cena} € · ${sup.cas} min · ${sup.spravne ? "correct" : "incorrect"}</p>${cestaHtml(sup.cesta)}</div>
      <div class="stlpec opt"><h3>🧠 Optimal approach (AI)</h3><div class="znamka">★</div><b>1000 pts</b>
        <p>${opt.kroky} moves · ${opt.cena} € · ${opt.cas} min</p>${cestaHtml(opt.cesta)}</div>
    </div>
    <p class="male">Scoring: correct diagnosis 500 points · moves vs. optimum up to 300 · cost vs. optimum up to 200 · consultation −10 / −20 / −35 · time limit ${v.cas_limit} min</p>
    <button onclick="obrazovka('uvod')">🔁 Next Patient</button>
    <button class="odkaz" onclick="zobrazRebricek()">🏆 Leaderboard</button>`;
  obrazovka("vysledok");
}

async function zobrazRebricek() {
  const [rb, st] = await Promise.all([api("/api/rebricek"), api("/api/statistiky")]);
  const n = (x) => (x === null || x === undefined ? "–" : x + " %");
  $("#rebricek-obsah").innerHTML = `<h1>🏆 Leaderboard</h1>
    <div class="stat-mriezka">
      <div class="stat"><div class="velke-cislo">${st.hier}</div>games played</div>
      <div class="stat"><div class="velke-cislo">${n(st.spravne_pct)}</div>correct human diagnoses</div>
      <div class="stat"><div class="velke-cislo">${n(st.ai_spravne_pct)}</div>correct rival diagnoses</div>
      <div class="stat"><div class="velke-cislo">${n(st.falosna_stopa_pct)}</div>followed a red herring</div>
    </div>
    <p>With the team: <b>${n(st.s_timom_pct)}</b> correct · without the team: <b>${n(st.bez_timu_pct)}</b></p>
    <table><tr><th>#</th><th>Doctor</th><th>Patient</th><th>Points</th><th>Moves</th><th>Consultations</th></tr>
    ${rb.map((h, i) => `<tr><td>${i + 1}</td><td>${esc(h.hrac)}</td><td>${esc(h.pacient)}</td><td>${h.body}</td><td>${h.kroky}</td><td>${h.rady}</td></tr>`).join("")}</table>
    <p><button onclick="obrazovka('uvod')">← Back to Waiting Room</button></p>`;
  obrazovka("rebricek");
}

document.querySelectorAll(".dvere button").forEach((b) => b.addEventListener("click", () => chod(b.dataset.m)));
nacitajCakaren();
