// Prepája mapu s existujúcimi obrazovkami, stavom a akciami z web/hra.js.
(() => {
  if (!window.Phaser) return;

  const plocha = $("#nemocnica");
  const okno = $("#okno-hry");
  const obsah = $("#scena");
  const odpoved = $(".dialog");
  const zapisnik = $(".zapisnik");
  const chyba = $("#chyba-hry");
  const prazdnyZapisnik = document.createElement("p");
  prazdnyZapisnik.className = "prazdny-zapisnik male";
  zapisnik.append(prazdnyZapisnik);
  const oznamNalezu = document.createElement("p");
  oznamNalezu.className = "male oznam-nalezu";
  oznamNalezu.setAttribute("role", "status");
  odpoved.append(oznamNalezu);
  const vyberDveri = document.createElement("dialog");
  vyberDveri.className = "okno-hry vyber-miestnosti";
  vyberDveri.setAttribute("aria-label", "Kam chceš ísť?");
  $("#hra").append(vyberDveri);
  const nazvy = {
    ambulancia: "Ambulancia", vysetrovna: "Vyšetrovňa", archiv: "Archív",
    zasadacka: "Zasadačka", diagnoza: "Primár", zapisnik: "Zápisník nálezov",
  };
  let mapa;
  let caka = false;
  let filterStanoviska;

  $("#hra").classList.add("hra-2d");
  $("#svet-hry").hidden = false;
  okno.append(obsah, zapisnik, odpoved);

  const povodnaZasadacka = MIESTNOSTI.zasadacka;
  MIESTNOSTI.zasadacka = () => {
    const dostupne = [...S.p.otazky, ...S.p.vysetrenia].filter(({ id }) => S.akcie.includes(id));
    const moznosti = dostupne.map(({ id, nazov, otazka }) =>
      `<option value="${esc(id)}" ${id === S.vybranyNalez ? "selected" : ""}>${esc(nazov ?? otazka)}</option>`);
    return `<label class="vyber-nalezu" for="nalez-porady">Ukáž nález doktorovi
        <select id="nalez-porady" ${dostupne.length ? "" : "disabled"}>
          <option value="">Všeobecná porada</option>${moznosti.join("")}
        </select>
      </label>${povodnaZasadacka()}`;
  };
  obsah.addEventListener("change", (event) => {
    if (event.target.id === "nalez-porady") S.vybranyNalez = event.target.value;
  });

  const povodneApi = api;
  api = (cesta, telo) => {
    const kto = { "/api/otazka": "pacient", "/api/tim": telo?.doktor ?? "vseobecne",
      "/api/diagnoza": "primar" }[cesta];
    if (kto && okno.open) {
      const texty = herneTexty.cakanie_ai;
      const text = hlaska(texty?.[kto], hlaska(texty?.vseobecne, "Chvíľku strpenia…"));
      dialog($("#dialog-kto").textContent, text);
    }
    if (cesta === "/api/tim" && telo?.videne?.includes(S.vybranyNalez)) {
      telo = { ...telo, nalez: S.vybranyNalez };
    }
    return povodneApi(cesta, telo);
  };

  const povodnyNalez = pridajNalez;
  pridajNalez = (typ, nazov, text) => {
    povodnyNalez(typ, nazov, text);
    oznamNalezu.textContent = hlaska(herneTexty.zapisnik?.novy_nalez, "Nový záznam: {nazov}", { nazov });
  };

  const povodnyVysledok = ukazVysledok;
  ukazVysledok = (v) => {
    povodnyVysledok(v);
    upravVysledok(v);
  };

  function otvor(ciel, filter = null) {
    const jeZapisnik = ciel === "zapisnik";
    filterStanoviska = filter;
    if (!jeZapisnik) vykresliMiestnost(ciel);
    $("#nadpis-okna").textContent = filter?.nazov ?? herneTexty.miestnosti?.[ciel]?.nazov ?? nazvy[ciel];
    prazdnyZapisnik.textContent = hlaska(herneTexty.zapisnik?.prazdny, "Zatiaľ nemáš žiadne nálezy.");
    obsah.hidden = jeZapisnik;
    odpoved.hidden = jeZapisnik;
    zapisnik.hidden = !jeZapisnik;
    if (!okno.open) okno.showModal();
  }

  const povodnyChod = chod;
  function vykresliMiestnost(ciel) {
    povodnyChod(ciel);
    const miestnost = herneTexty.miestnosti?.[ciel];
    const nadpis = obsah.querySelector("h2");
    if (nadpis) {
      if (filterStanoviska) nadpis.textContent = filterStanoviska.nazov;
      else if (miestnost?.nazov) nadpis.textContent = miestnost.nazov;
      if (miestnost?.popis) {
        if (nadpis.nextElementSibling?.matches("p.male")) nadpis.nextElementSibling.textContent = miestnost.popis;
        else pridajPoznamku(nadpis, miestnost.popis);
      }
    }
    if (filterStanoviska && (ciel === "vysetrovna" || ciel === "archiv")) {
      const vMiestnosti = S.p.vysetrenia.filter(({ miestnost }) => miestnost === ciel);
      obsah.querySelectorAll(".vys-karta").forEach((karta, i) => {
        const v = vMiestnosti[i];
        karta.hidden = filterStanoviska.prop ? v.prop !== filterStanoviska.prop : v.id !== filterStanoviska.id;
      });
    }
  }
  chod = (miestnost) => {
    if (mapa && S.koniec && miestnost === "diagnoza") otvor(miestnost);
    else vykresliMiestnost(miestnost);
  };

  const povodnaObrazovka = obrazovka;
  obrazovka = (id) => {
    if (id !== "hra") {
      if (okno.open) okno.close();
      if (vyberDveri.open) vyberDveri.close();
      mapa?.zrus();
      mapa = null;
    }
    povodnaObrazovka(id);
  };

  function zamkniAkciu(akcia, poChybe) {
    return async (...args) => {
      if (caka) return;
      caka = true;
      chyba.hidden = true;
      oznamNalezu.textContent = "";
      try {
        return await akcia(...args);
      } catch (err) {
        console.error(err);
        poChybe?.();
        const sprava = hlaska(herneTexty.zapisnik?.chyba_spojenia, "Akciu sa nepodarilo dokončiť. Skús znova.");
        if (okno.open) dialog("Spojenie s nemocnicou", sprava);
        else {
          chyba.textContent = sprava;
          chyba.hidden = false;
        }
      } finally {
        caka = false;
      }
    };
  }

  const zacniHru = zacni;
  zacni = zamkniAkciu(async (pid) => {
    S.vybranyNalez = "";
    filterStanoviska = null;
    await nacitajHerneTexty();
    await zacniHru(pid);
    mapa = await vytvorPevneMiestnosti({
      pacient: S.p.pacient,
      vysetrenia: S.p.vysetrenia,
      otvor,
      vyberMiestnost,
      maOtvoreneOkno: () => okno.open || vyberDveri.open || caka,
    });
    plocha.focus();
  });
  akcia = zamkniAkciu(akcia);
  volnaOtazka = zamkniAkciu(volnaOtazka);
  porada = zamkniAkciu(porada);
  stanovDiagnozu = zamkniAkciu(stanovDiagnozu, () => { $("#diag-btn").disabled = false; });

  function vyberMiestnost(miestnosti, prejdiDo) {
    const nadpis = document.createElement("h2");
    nadpis.textContent = "Kam chceš ísť?";
    const moznosti = miestnosti.map(({ id, nazov }) => {
      const tlacidlo = document.createElement("button");
      tlacidlo.textContent = nazov;
      tlacidlo.addEventListener("click", () => {
        prejdiDo(id);
        vyberDveri.close();
      });
      return tlacidlo;
    });
    const spat = document.createElement("button");
    spat.textContent = "Zostať tu (Esc)";
    spat.addEventListener("click", () => vyberDveri.close());
    vyberDveri.replaceChildren(nadpis, ...moznosti, spat);
    vyberDveri.showModal();
    moznosti[0].focus();
    vyberDveri.onkeydown = (event) => {
      if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
      event.preventDefault();
      const tlacidla = [...moznosti, spat];
      const index = tlacidla.indexOf(document.activeElement);
      const smer = event.key === "ArrowDown" ? 1 : -1;
      tlacidla[(index + smer + tlacidla.length) % tlacidla.length].focus();
    };
  }

  $("#zavri-okno").addEventListener("click", () => okno.close());
  function fokusMapy() {
    mapa?.uvolniKlavesy();
    if (mapa) plocha.focus();
  }
  okno.addEventListener("close", fokusMapy);
  vyberDveri.addEventListener("close", fokusMapy);

  plocha.addEventListener("keydown", (event) => {
    if (!mapa || mapa.prechadza || okno.open || vyberDveri.open || event.ctrlKey || event.metaKey || event.altKey) return;
    const klaves = event.key.toLowerCase();
    if (klaves.startsWith("arrow")) event.preventDefault();
    if (klaves === "e" && !event.repeat && !caka) mapa.interakcia();
    if ((klaves === "i" || (klaves === "tab" && !event.shiftKey)) && !event.repeat) {
      event.preventDefault();
      otvor("zapisnik");
    }
  });
})();
