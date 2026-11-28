// Dočasný pôdorys, kým Martin dodá mapu z Tiled.
function vytvorNemocnicu({ typPacienta, aktivnePristroje, otvor, maOtvoreneOkno }) {
  const sirka = 1200;
  const vyska = 720;
  const miestnosti = [
    { x: 45, y: 35, w: 340, h: 240, nazov: "Ambulancia", farba: 0x284c58 },
    { x: 430, y: 35, w: 340, h: 240, nazov: "Vyšetrovňa", farba: 0x304a5d },
    { x: 815, y: 35, w: 340, h: 240, nazov: "Archív", farba: 0x504536 },
    { x: 100, y: 445, w: 430, h: 240, nazov: "Zasadačka", farba: 0x403d60, dole: true },
    { x: 670, y: 445, w: 430, h: 240, nazov: "Primár", farba: 0x304f46, dole: true },
  ];
  let body = [
    { x: 215, y: 172, nazov: "Osloviť pacienta", ciel: "ambulancia" },
    { x: 600, y: 161, nazov: "Vyšetrenia", ciel: "vysetrovna" },
    { x: 985, y: 161, nazov: "Záznamy", ciel: "archiv" },
    { x: 315, y: 566, nazov: "Porada s tímom", ciel: "zasadacka" },
    { x: 885, y: 566, nazov: "Stanoviť diagnózu", ciel: "diagnoza" },
  ];
  const farbyPacienta = { server: 0xa5b9ec, rozvadzac: 0xf7c66b };
  let scena;

  const hra = new Phaser.Game({
    type: Phaser.CANVAS,
    parent: "nemocnica",
    width: 760,
    height: 460,
    backgroundColor: "#101b26",
    pixelArt: true,
    audio: { noAudio: true },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 } } },
    scene: { preload() { nacitajDizajn(this); }, create, update },
  });

  function create() {
    scena = this;
    const tiled = postavTiledNemocnicu(this, aktivnePristroje);
    if (tiled) {
      body = tiled.interakcie;
      const { start, vchod, miesto } = tiled;
      pripravPacienta(this, vchod, miesto, tiled.dvereAmbulancie);
      pripravHraca(this, start.x, start.y, tiled.steny, tiled.sirka, tiled.vyska, true);
      return;
    }

    this.add.rectangle(600, 360, sirka, 170, 0x20313f);
    this.add.text(560, 287, "CHODBA", { color: "#b0c6d3", fontSize: "16px" });
    const steny = [];
    const prekazka = (x, y, w, h, farba = 0x718496) => {
      const plocha = this.add.rectangle(x, y, w, h, farba);
      this.physics.add.existing(plocha, true);
      steny.push(plocha);
    };

    for (const { x, y, w, h, nazov, farba, dole } of miestnosti) {
      this.add.rectangle(x, y, w, h, farba).setOrigin(0);
      this.add.text(x + 24, y + 22, nazov, { color: "#f0f6ff", fontSize: "19px" });
      prekazka(x, y + h / 2, 12, h);
      prekazka(x + w, y + h / 2, 12, h);
      prekazka(x + w / 2, dole ? y + h : y, w + 12, 12);
      const dlzka = (w - 78) / 2;
      prekazka(x + dlzka / 2, dole ? y : y + h, dlzka, 12);
      prekazka(x + w - dlzka / 2, dole ? y : y + h, dlzka, 12);
    }
    prekazka(315, 618, 156, 34, 0x77628d);
    prekazka(885, 618, 122, 34, 0x55796a);
    for (const bod of body.slice(1)) {
      this.add.rectangle(bod.x, bod.y, 30, 28, 0x90a8bb).setStrokeStyle(2, 0xd2e1ed);
    }

    const pacient = body[0];
    pripravPacienta(this, { x: pacient.x, y: 302 }, pacient);
    pripravHraca(this, 215, 355, steny, sirka, vyska, false);
  }

  function pripravPacienta(scena, vchod, miesto, dvere) {
    const postava = scena.add.rectangle(vchod.x, vchod.y, 25, 30, farbyPacienta[typPacienta] ?? 0xfb9aa6)
      .setStrokeStyle(2, 0xffe0dc).setDepth(2);
    scena.pacientPripraveny = false;
    const prichod = () => scena.tweens.chain({
      targets: postava,
      tweens: [{ y: miesto.y, duration: 1100 }, { x: miesto.x, duration: 260 }],
      onComplete: () => { scena.pacientPripraveny = true; },
    });
    if (dvere?.dostupne) dvere.otvor(prichod);
    else prichod();
  }

  function pripravHraca(scena, x, y, steny, w, h, maDizajn) {
    scena.hraciPostava = scena.add.rectangle(x, y, maDizajn ? 32 : 22, 28, 0x61e3cf)
      .setStrokeStyle(2, 0xe4fffb).setDepth(3);
    if (maDizajn) {
      scena.hraciPostava.setVisible(false);
      scena.doktor = scena.add.image(x, y, "doktor-stoji")
        .setOrigin(62 / 128, 170 / 192).setScale(0.72).setDepth(3);
    }
    scena.rychlost = maDizajn ? 315 : 205;
    scena.physics.add.existing(scena.hraciPostava);
    scena.hraciPostava.body.setCollideWorldBounds(true);
    scena.physics.world.setBounds(0, 0, w, h);
    scena.physics.add.collider(scena.hraciPostava, steny);
    scena.cameras.main.setBounds(0, 0, w, h).setZoom(maDizajn ? 0.78 : 1)
      .startFollow(scena.hraciPostava, true, 0.14, 0.14);
    scena.klavesy = scena.input.keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT", false);
    scena.vyzva = scena.add.text(0, 0, "", {
      fontSize: "16px", color: "#fff", backgroundColor: "#10212c", padding: { x: 8, y: 5 },
    }).setOrigin(0.5, 1).setDepth(4).setVisible(false).setWordWrapWidth(190);
  }

  function update() {
    const telo = this.hraciPostava.body;
    this.doktor?.setPosition(this.hraciPostava.x, this.hraciPostava.y + 12);
    telo.setVelocity(0);
    if (maOtvoreneOkno()) {
      this.vyzva.setVisible(false);
      return;
    }

    const { W, A, S, D, UP, DOWN, LEFT, RIGHT } = this.klavesy;
    const dx = Number(D.isDown || RIGHT.isDown) - Number(A.isDown || LEFT.isDown);
    const dy = Number(S.isDown || DOWN.isDown) - Number(W.isDown || UP.isDown);
    const dlzka = Math.hypot(dx, dy);
    if (dlzka) telo.setVelocity(this.rychlost * dx / dlzka, this.rychlost * dy / dlzka);

    const bod = najblizsiBod();
    this.vyzva.setVisible(Boolean(bod));
    if (bod) this.vyzva.setPosition(bod.x, bod.y - (bod.h ? 46 : 22)).setText(`[E] ${bod.nazov}`);
  }

  function najblizsiBod() {
    if (!scena) return null;
    let kandidat = null;
    let vzdialenost = Infinity;
    for (const bod of body) {
      if (bod.ciel === "ambulancia" && !scena.pacientPripraveny) continue;
      if (bod.dvere && !bod.dvere.dostupne) continue;
      const dx = Math.abs(scena.hraciPostava.x - bod.x);
      const dy = Math.abs(scena.hraciPostava.y - bod.y);
      const vDosahu = bod.w ? dx < bod.w / 2 + 34 && dy < bod.h / 2 + 34 : Math.hypot(dx, dy) < 48;
      if (!vDosahu) continue;
      const d = Math.hypot(dx, dy);
      if (d < vzdialenost) {
        kandidat = bod;
        vzdialenost = d;
      }
    }
    return kandidat;
  }

  return {
    interakcia() {
      const bod = najblizsiBod();
      if (!bod || maOtvoreneOkno()) return;
      if (bod.dvere) bod.dvere.otvor();
      else otvor(bod.ciel);
    },
    uvolniKlavesy() { scena?.input.keyboard.resetKeys(); },
    zrus() { hra.destroy(true); },
  };
}
