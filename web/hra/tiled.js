const SNIMKY_DVERI = 7;

function nacitajDizajn(scena) {
  scena.load.json("tiled-nemocnica", "/static/mapa/nemocnica.json");
  scena.load.svg("dizajn-nemocnice", "/static/grafika/mapa/nemocnica.svg");
  scena.load.svg("doktor-stoji", "/static/grafika/postavy/doktor-stoji.svg");
  for (let i = 0; i < SNIMKY_DVERI; i++) {
    scena.load.svg(`dvere-${i}`, `/static/grafika/dvere/otvorenie-${i}.svg`);
  }
}

function postavTiledNemocnicu(scena, aktivnePristroje) {
  const mapa = scena.cache.json.get("tiled-nemocnica");
  if (!mapa || !scena.textures.exists("dizajn-nemocnice")
      || !scena.textures.exists("doktor-stoji")
      || !Array.from({ length: SNIMKY_DVERI }, (_, i) => scena.textures.exists(`dvere-${i}`)).every(Boolean)) return null;

  const objekty = mapa.layers.find((vrstva) => vrstva.name === "interakcie")?.objects;
  if (!objekty) return null;
  const start = objekty.find((objekt) => objekt.name === "start");
  const vchod = objekty.find((objekt) => objekt.name === "pacient_vchod");
  const miesto = objekty.find((objekt) => objekt.name === "pacient_miesto");
  if (!start || !vchod || !miesto) return null;

  const sirka = mapa.width * mapa.tilewidth;
  const vyska = mapa.height * mapa.tileheight;
  scena.add.image(0, 0, "dizajn-nemocnice").setOrigin(0);
  const steny = scena.physics.add.staticGroup();
  const { tilewidth: w, tileheight: h } = mapa;
  for (const vrstva of mapa.layers) {
    if (!vrstva.properties?.some(({ name, value }) => name === "kolizia" && value === true)) continue;
    // Susedné dlaždice v riadku tvoria jednu súvislú prekážku.
    for (let y = 0; y < vrstva.height; y++) {
      let zaciatok = -1;
      for (let x = 0; x <= vrstva.width; x++) {
        if (x < vrstva.width && vrstva.data[y * vrstva.width + x]) {
          if (zaciatok === -1) zaciatok = x;
        } else if (zaciatok !== -1) {
          const stena = scena.add.zone((zaciatok + x) * w / 2, (y + 0.5) * h, (x - zaciatok) * w, h);
          steny.add(stena);
          zaciatok = -1;
        }
      }
    }
  }

  const interakcie = [];
  let dvereAmbulancie;
  const miestnosti = {
    pacient: "ambulancia", sprievod: "ambulancia", karta: "ambulancia",
    pristroj: "vysetrovna", archiv: "archiv", doktor: "zasadacka",
    tabula: "zasadacka", primar: "diagnoza",
  };
  for (const objekt of objekty) {
    const vlastnosti = Object.fromEntries((objekt.properties ?? []).map(({ name, value }) => [name, value]));
    const { typ, ciel, nazov } = vlastnosti;
    const bod = {
      x: objekt.x + objekt.width / 2,
      y: objekt.y + objekt.height / 2,
      w: objekt.width, h: objekt.height, nazov,
    };
    if (typ === "dvere") {
      const dvere = postavDvere(scena, steny, vlastnosti);
      interakcie.push({ ...bod, dvere });
      if (ciel === "ambulancia") dvereAmbulancie = dvere;
    } else if (miestnosti[typ]) {
      interakcie.push({ ...bod, ciel: miestnosti[typ] });
      if ((typ === "pristroj" || typ === "archiv") && aktivnePristroje.has(ciel)) {
        scena.add.ellipse(bod.x, bod.y, bod.w + 8, bod.h + 8, 0x63ffd0, 0.18)
          .setStrokeStyle(3, 0x89ffdf, 0.85);
      }
    }
  }
  return { sirka, vyska, steny, start, vchod, miesto, interakcie, dvereAmbulancie };
}

function postavDvere(scena, steny, vlastnosti) {
  const { grafikaX, grafikaY, koliziaX, koliziaY, koliziaSirka, koliziaVyska } = vlastnosti;
  const obraz = scena.add.image(grafikaX, grafikaY, "dvere-0").setOrigin(0).setDepth(1);
  const prah = scena.add.zone(
    koliziaX + koliziaSirka / 2, koliziaY + koliziaVyska / 2, koliziaSirka, koliziaVyska,
  );
  steny.add(prah);
  let otvarajuSa = false;
  return {
    get dostupne() { return !otvarajuSa && prah.body.enable; },
    otvor(potom) {
      if (otvarajuSa || !prah.body.enable) return;
      otvarajuSa = true;
      let snimka = 0;
      scena.time.addEvent({
        delay: 55, repeat: SNIMKY_DVERI - 2,
        callback: () => {
          obraz.setTexture(`dvere-${++snimka}`);
          if (snimka === SNIMKY_DVERI - 1) {
            prah.body.enable = false;
            otvarajuSa = false;
            potom?.();
          }
        },
      });
    },
  };
}
