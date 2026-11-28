const URL_PRECHODOV = "/static/mapa/prechody.json";
const URL_AMBULANCIE = "/static/mapa/ambulancia.json";

async function vytvorPevneMiestnosti({ pacient, vysetrenia, otvor, vyberMiestnost, maOtvoreneOkno }) {
  const [mapa, ambulancia] = await Promise.all([URL_PRECHODOV, URL_AMBULANCIE].map((url) => api(url)));
  const vlastnosti = (objekt) => Object.fromEntries((objekt.properties ?? []).map(({ name, value }) => [name, value]));
  const objekty = (vrstva) => mapa.layers.find(({ name }) => name === vrstva).objects
    .map((objekt) => ({ ...objekt, ...vlastnosti(objekt) }));
  const nastavenia = vlastnosti(mapa);
  const body = objekty("body");
  const dvere = objekty("dvere");
  const podlahy = objekty("podlaha");
  const prekazky = objekty("prekazky");
  const miestnosti = objekty("miestnosti");
  const aktiva = new Map();
  function textura(cesta, zdroj = URL_PRECHODOV) {
    const url = new URL(cesta, new URL(zdroj, location.origin)).href;
    if (!aktiva.has(url)) aktiva.set(url, `miestnost-grafika-${aktiva.size}`);
    return aktiva.get(url);
  }
  const doktor = textura(nastavenia.doktor);
  const vstup = ambulancia.dvere.find(({ id }) => id === "vstup");
  const snimkyVstupu = vstup.snimkyOtvorenia.map((cesta) => textura(cesta, URL_AMBULANCIE));
  for (const m of miestnosti) {
    m.textura = textura(m.pozadie);
    m.dvere = dvere.find(({ miestnost }) => miestnost === m.id);
    m.snimky = Array.from({ length: 7 }, (_, i) => textura(m.dvere[`snimka${i}`]));
    m.vojdenie = body.find(({ dvereId, typ }) => dvereId === m.dvere.name && typ === "vojdenie");
    m.prichod = body.find(({ dvereId, typ }) => dvereId === m.dvere.name && typ === "prichod");
    m.podlaha = podlahy.find(({ miestnost }) => miestnost === m.id);
    m.prekazky = prekazky.filter(({ miestnost, kolizia }) => miestnost === m.id && kolizia);
  }
  const start = body.find(({ typ }) => typ === "start");
  const prva = miestnosti.find(({ id }) => id === nastavenia.startMiestnost);
  const vchod = body.find(({ typ }) => typ === "pacient_vchod");
  const miestoPacienta = body.find(({ typ }) => typ === "pacient_miesto");
  let scena, miestnost, skupina, hrac, obrazDveri, vyzva, podlaha, klavesy;
  let interakcie = [];
  let pacientPrisiel = false;
  let prechadza = false;
  const hra = new Phaser.Game({
    type: Phaser.CANVAS,
    parent: "nemocnica",
    width: prva.width,
    height: prva.height,
    backgroundColor: "#080c14",
    audio: { noAudio: true },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene: {
      preload() {
        for (const [url, kluc] of aktiva) this.load.svg(kluc, url);
      },
      create() {
        scena = this;
        klavesy = this.input.keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT", false);
        zobraz(prva, start);
      },
      update,
    },
  });

  function kresba(x, y, kluc) {
    const obraz = scena.add.image(x, y, kluc).setOrigin(0);
    skupina.add(obraz);
    return obraz;
  }

  function zobraz(m, startHraca) {
    skupina?.destroy();
    miestnost = m;
    skupina = scena.add.container();
    interakcie = [];
    kresba(0, 0, m.textura);
    const d = m.dvere;
    obrazDveri = kresba(d.grafikaX - m.x, d.grafikaY - m.y, m.snimky[0])
      .setDisplaySize(d.grafikaSirka, d.grafikaVyska);
    podlaha = new Phaser.Geom.Polygon(m.podlaha.polygon.map(({ x, y }) =>
      ({ x: x + m.podlaha.x - m.x, y: y + m.podlaha.y - m.y })));
    scena.game.canvas.setAttribute("aria-label", m.nazov);
    skupina.add(scena.add.text(34, 24, herneTexty.miestnosti?.[m.id === "primar" ? "diagnoza" : m.id]?.nazov ?? m.nazov, {
      color: "#f6f3e8", fontSize: "30px", backgroundColor: "#14232d", padding: { x: 14, y: 8 },
    }));
    if (m.id === "ambulancia") pridajPacienta();
    else pridajStanoviste(m.id, vysetrenia);
    hrac = kresba(startHraca.x - m.x, startHraca.y - m.y, doktor)
      .setOrigin(nastavenia.doktorKotvaX / 128, nastavenia.doktorKotvaY / 192).setScale(0.77);
    vyzva = scena.add.text(0, 0, "", {
      color: "#fff", fontSize: "23px", backgroundColor: "#14232d", padding: { x: 10, y: 6 },
    }).setOrigin(0.5, 1).setVisible(false);
    skupina.add(vyzva);
  }

  function pridajPacienta() {
    const farebnySymbol = { server: "🖥️", rozvadzac: "⚡", ucet: "💳" };
    const bod = pacientPrisiel ? miestoPacienta : vchod;
    const postava = scena.add.text(bod.x, bod.y, farebnySymbol[pacient.typ] ?? "🤒", {
      fontSize: "56px",
    }).setOrigin(0.5, 1).setVisible(pacientPrisiel);
    const obraz = kresba(vstup.pozicia.x, vstup.pozicia.y, snimkyVstupu[0]);
    skupina.add(postava);
    interakcie.push({ x: miestoPacienta.x, y: miestoPacienta.y, nazov: "Osloviť pacienta",
      vyzva: herneTexty.vyzvy?.pacient, ciel: "ambulancia", dostupne: () => pacientPrisiel });
    if (pacientPrisiel) return;
    const oznam = scena.add.text(720, 82, hlaska(herneTexty.prichod?.vchadza, "Prichádza pacient.", {
      meno: pacient.meno,
    }), { color: "#fff", fontSize: "24px", backgroundColor: "#14232d", padding: { x: 10, y: 8 },
      wordWrap: { width: 760 }, align: "center",
    }).setOrigin(0.5, 0);
    skupina.add(oznam);
    animujDvere(obraz, snimkyVstupu, vstup.msNaSnimku, () => {
      postava.setVisible(true);
      scena.tweens.add({
        targets: postava, x: miestoPacienta.x, y: miestoPacienta.y, duration: 680,
        onComplete: () => {
          pacientPrisiel = true;
          if (!oznam.scene) return;
          oznam.setText(hlaska(herneTexty.prichod?.sadol, "Pacient sedí a čaká."));
          scena.time.delayedCall(1500, () => { if (oznam.scene) oznam.setVisible(false); });
          animujDvere(obraz, [...snimkyVstupu].reverse(), vstup.msNaSnimku);
        },
      });
    });
  }

  function pridajStanoviste(id, zoznam) {
    const ciel = id === "primar" ? "diagnoza" : id;
    const nazvy = { vysetrovna: "Vyšetrenia", archiv: "Archívne záznamy",
      zasadacka: "Porada s tímom", primar: "Stanoviť diagnózu" };
    const jeVysetrenie = id === "vysetrovna" || id === "archiv";
    const dostupne = zoznam.filter(({ miestnost }) => miestnost === id);
    const stanovistia = jeVysetrenie
      ? [...new Map(dostupne.map((v) => [v.prop || v.id, v])).values()]
        .map((v) => ({ nazov: herneTexty.pristroje?.[v.prop] ?? v.nazov, prop: v.prop, id: v.id }))
      : [];
    for (const [i, bod] of (stanovistia.length ? stanovistia : [{ nazov: nazvy[id] }]).entries()) {
      const x = 295 + (i % 3) * 235;
      const y = 536 + Math.floor(i / 3) * 104;
      const farba = bod.prop ? 0x88f1cc : 0x96b9c9;
      skupina.add(scena.add.rectangle(x, y - 22, 215, 63, 0x14232d).setStrokeStyle(2, farba));
      skupina.add(scena.add.text(x, y - 22, bod.nazov, {
        color: "#fff", align: "center", fontSize: "18px", wordWrap: { width: 192 },
      }).setOrigin(0.5));
      const vyzva = herneTexty.vyzvy?.[{ vysetrovna: "pristroj", archiv: "archiv",
        zasadacka: "doktor", primar: "primar" }[id]];
      interakcie.push({ x, y, nazov: bod.nazov, vyzva: hlaska(vyzva, "", { nazov: bod.nazov }), ciel,
        filter: bod.id ? { prop: bod.prop, id: bod.id, nazov: bod.nazov } : null });
    }
  }

  function animujDvere(obraz, snimky, trvanie, poDokonceni) {
    let index = 0;
    obraz.setTexture(snimky[index]);
    scena.time.addEvent({ delay: trvanie, repeat: snimky.length - 2, callback: () => {
      if (!obraz.scene) return;
      obraz.setTexture(snimky[++index]);
      if (index === snimky.length - 1) poDokonceni?.();
    } });
  }

  function prejdiDo(ciel) {
    const dalsia = miestnosti.find(({ id }) => id === ciel);
    if (!dalsia || dalsia === miestnost || prechadza) return;
    prechadza = true;
    vyzva.setVisible(false);
    const m = miestnost;
    const kamera = scena.cameras.main;
    const cas = nastavenia.zatmenieMs;
    animujDvere(obrazDveri, m.snimky, m.dvere.msNaSnimku, () => {
      scena.tweens.add({
        targets: hrac, x: m.vojdenie.x - m.x, y: m.vojdenie.y - m.y, duration: 420,
        onComplete: () => {
          kamera.once("camerafadeoutcomplete", () => {
            zobraz(dalsia, dalsia.prichod);
            kamera.once("camerafadeincomplete", () => {
              scena.input.keyboard.resetKeys();
              prechadza = false;
            });
            kamera.fadeIn(cas);
          });
          kamera.fadeOut(cas);
        },
      });
    });
  }

  function priDverach() {
    const { dvere: d, x, y } = miestnost;
    return Phaser.Geom.Rectangle.Contains(new Phaser.Geom.Rectangle(d.x - x - 14, d.y - y - 8,
      d.width + 28, d.height + 32), hrac.x, hrac.y);
  }

  function najblizsiBod() {
    return interakcie.find((bod) => Phaser.Math.Distance.Between(hrac.x, hrac.y, bod.x, bod.y) <= 65);
  }

  function daSaVojst(x, y) {
    return [[-13, 0], [13, 0], [0, -9], [0, 9]].every(([dx, dy]) =>
      podlaha.contains(x + dx, y + dy)) && !miestnost.prekazky.some((p) =>
      x + 13 > p.x - miestnost.x && x - 13 < p.x - miestnost.x + p.width
      && y + 9 > p.y - miestnost.y && y - 9 < p.y - miestnost.y + p.height);
  }

  function update(_, delta) {
    if (!hrac || prechadza || maOtvoreneOkno()) {
      vyzva?.setVisible(false);
      return;
    }
    const { W, A, S, D, UP, DOWN, LEFT, RIGHT } = klavesy;
    const dx = Number(D.isDown || RIGHT.isDown) - Number(A.isDown || LEFT.isDown);
    const dy = Number(S.isDown || DOWN.isDown) - Number(W.isDown || UP.isDown);
    const dlzka = Math.hypot(dx, dy);
    if (dlzka) {
      const krok = Math.min(delta, 40) * 0.36 / dlzka;
      if (daSaVojst(hrac.x + dx * krok, hrac.y)) hrac.x += dx * krok;
      if (daSaVojst(hrac.x, hrac.y + dy * krok)) hrac.y += dy * krok;
    }
    const priVstupe = priDverach();
    const bod = priVstupe ? null : najblizsiBod();
    vyzva.setVisible(priVstupe || Boolean(bod));
    if (priVstupe || bod) {
      const text = priVstupe ? "[E] Vybrať miestnosť"
        : bod.dostupne && !bod.dostupne() ? hlaska(herneTexty.prichod?.nepripraveny, "Počkaj na pacienta.")
          : bod.vyzva || `[E] ${bod.nazov}`;
      vyzva.setPosition(hrac.x, hrac.y - 125).setText(text);
    }
  }

  return {
    get prechadza() { return prechadza; },
    interakcia() {
      if (!hrac || prechadza || maOtvoreneOkno()) return;
      if (priDverach()) {
        vyberMiestnost(miestnosti.filter(({ id }) => id !== miestnost.id), prejdiDo);
        return;
      }
      const bod = najblizsiBod();
      if (bod && (!bod.dostupne || bod.dostupne())) otvor(bod.ciel, bod.filter);
    },
    uvolniKlavesy() { scena?.input.keyboard.resetKeys(); },
    zrus() { hra.destroy(true); },
  };
}
