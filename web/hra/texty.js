let herneTexty = {};
let nacitanieTextov;

function nacitajHerneTexty() {
  nacitanieTextov ??= api("/static/texty/hlasky.json")
    .then((data) => { herneTexty = data ?? {}; })
    .catch(() => { herneTexty = {}; });
  return nacitanieTextov;
}

function hlaska(hodnota, zaloha = "", udaje = {}) {
  const text = Array.isArray(hodnota)
    ? hodnota[Math.floor(Math.random() * hodnota.length)]
    : hodnota;
  return (typeof text === "string" && text ? text : zaloha)
    .replace(/\{(\w+)\}/g, (znak, kluc) => udaje[kluc] ?? znak);
}

function upravVysledok(v) {
  const obsah = $("#vysledok-obsah");
  const texty = herneTexty.vysledok;
  if (!texty) return;
  const pocet = v.ty.falosne_stopy ?? 0;
  const superPocet = v.super.falosne_stopy ?? 0;
  const vyhra = v.spravne && (!v.super.spravne || v.ty.body > v.super.body);
  const stopa = pocet ? "naletel" : "cisto";
  const titulok = v.spravne ? `ok_${stopa}_${vyhra ? "vyhral" : "prehral"}` : `zle_${stopa}`;
  const verdikt = obsah.querySelector(".verdikt");
  const zaloha = v.spravne ? herneTexty.primar?.spravne : herneTexty.primar?.zle;
  verdikt.textContent = hlaska(texty.titulok?.[titulok], hlaska(zaloha, verdikt.textContent));
  verdikt.setAttribute("role", "heading");
  verdikt.setAttribute("aria-level", "2");

  const porovnanie = texty.porovnanie;
  const blok = obsah.querySelector(".pravda");
  if (porovnanie) {
    blok.replaceChildren();
    const pary = [
      [porovnanie.sprievod_nadpis ?? "Sprievod tvrdil:", S.p.pacient.sprievod],
      [porovnanie.pravda_nadpis ?? "Papiere ukázali:", v.pravda],
    ];
    for (const [nadpis, text] of pary) {
      if (!text) continue;
      const riadok = document.createElement("p");
      const label = document.createElement("b");
      label.textContent = nadpis;
      riadok.append(label, ` ${text}`);
      blok.append(riadok);
    }
    pridajPoznamku(blok, hlaska(porovnanie.spojka));
  }

  const trieda = pocet > 1 ? "naletel_viac" : pocet === 1 ? "naletel_raz"
    : v.spravne ? "nenaletel" : "nenaletel_ale_zle";
  const lez = obsah.querySelector(".lez");
  pridajPoznamku(lez, hlaska(texty.falosna_stopa?.[trieda], "", { n: pocet }));
  if (pocet === 0 && superPocet > 0) {
    pridajPoznamku(lez, hlaska(texty.falosna_stopa?.super_naletel, "", { n: superPocet }));
  }
  const znamka = obsah.querySelector(".stlpec.ja .znamka");
  pridajPoznamku(znamka, hlaska(texty.znamka?.[v.ty.znamka]));
}

function pridajPoznamku(za, text) {
  if (!text) return;
  const p = document.createElement("p");
  p.className = "poznamka-hry";
  p.textContent = text;
  za.after(p);
}
