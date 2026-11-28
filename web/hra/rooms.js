const TRANSITIONS_URL = "/static/mapa/prechody.json";
const PATIENT_ROOM_URL = "/static/mapa/ambulancia.json";

async function createFixedRoomGame({ patient, examinations, openInteraction, chooseRoom, isDialogOpen }) {
  const [mapData, patientRoomData] = await Promise.all([TRANSITIONS_URL, PATIENT_ROOM_URL].map((url) => api(url)));
  const readProperties = (object) => Object.fromEntries((object.properties ?? []).map(({ name, value }) => [name, value]));
  const readObjects = (layer) => mapData.layers.find(({ name }) => name === layer).objects
    .map((object) => ({ ...object, ...readProperties(object) }));
  const settings = readProperties(mapData);
  const points = readObjects("body");
  const doors = readObjects("dvere");
  const floors = readObjects("podlaha");
  const obstacles = readObjects("prekazky");
  const rooms = readObjects("miestnosti");
  const assets = new Map();
  function textureKey(path, source = TRANSITIONS_URL) {
    const url = new URL(path, new URL(source, location.origin)).href;
    if (!assets.has(url)) assets.set(url, `room-texture-${assets.size}`);
    return assets.get(url);
  }
  const doctorTexture = textureKey(settings.doktor);
  const entrance = patientRoomData.dvere.find(({ id }) => id === "vstup");
  const entranceFrames = entrance.snimkyOtvorenia.map((path) => textureKey(path, PATIENT_ROOM_URL));
  for (const m of rooms) {
    m.textureKey = textureKey(m.pozadie);
    m.door = doors.find(({ miestnost }) => miestnost === m.id);
    m.frames = Array.from({ length: 7 }, (_, i) => textureKey(m.door[`snimka${i}`]));
    m.exitPoint = points.find(({ dvereId, typ }) => dvereId === m.door.name && typ === "vojdenie");
    m.arrivalPoint = points.find(({ dvereId, typ }) => dvereId === m.door.name && typ === "prichod");
    m.floor = floors.find(({ miestnost }) => miestnost === m.id);
    m.obstacles = obstacles.filter(({ miestnost, kolizia }) => miestnost === m.id && kolizia);
  }
  const start = points.find(({ typ }) => typ === "start");
  const firstRoom = rooms.find(({ id }) => id === settings.startMiestnost);
  const patientEntrance = points.find(({ typ }) => typ === "pacient_vchod");
  const patientSeat = points.find(({ typ }) => typ === "pacient_miesto");
  let scene, currentRoom, roomObjects, player, doorImage, prompt, floorPolygon, keys;
  let interactions = [];
  let patientArrived = false;
  let isTransitioning = false;
  const game = new Phaser.Game({
    type: Phaser.CANVAS,
    parent: "hospital-map",
    width: firstRoom.width,
    height: firstRoom.height,
    backgroundColor: "#080c14",
    audio: { noAudio: true },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene: {
      preload() {
        for (const [url, key] of assets) this.load.svg(key, url);
      },
      create() {
        scene = this;
        keys = this.input.keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT", false);
        showRoom(firstRoom, start);
      },
      update,
    },
  });

  function addImage(x, y, key) {
    const image = scene.add.image(x, y, key).setOrigin(0);
    roomObjects.add(image);
    return image;
  }

  function showRoom(m, playerStart) {
    roomObjects?.destroy();
    currentRoom = m;
    roomObjects = scene.add.container();
    interactions = [];
    addImage(0, 0, m.textureKey);
    const d = m.door;
    doorImage = addImage(d.grafikaX - m.x, d.grafikaY - m.y, m.frames[0])
      .setDisplaySize(d.grafikaSirka, d.grafikaVyska);
    floorPolygon = new Phaser.Geom.Polygon(m.floor.polygon.map(({ x, y }) =>
      ({ x: x + m.floor.x - m.x, y: y + m.floor.y - m.y })));
    scene.game.canvas.setAttribute("aria-label", getRoomName(m.id));
    roomObjects.add(scene.add.text(34, 24, getRoomName(m.id), {
      color: "#f6f3e8", fontSize: "30px", backgroundColor: "#14232d", padding: { x: 14, y: 8 },
    }));
    if (m.id === "ambulancia") addPatient();
    else addStations(m.id, examinations);
    player = addImage(playerStart.x - m.x, playerStart.y - m.y, doctorTexture)
      .setOrigin(settings.doktorKotvaX / 128, settings.doktorKotvaY / 192).setScale(0.77);
    prompt = scene.add.text(0, 0, "", {
      color: "#fff", fontSize: "23px", backgroundColor: "#14232d", padding: { x: 10, y: 6 },
    }).setOrigin(0.5, 1).setVisible(false);
    roomObjects.add(prompt);
  }

  function addPatient() {
    const patientIcons = { server: "🖥️", rozvadzac: "⚡", ucet: "💳" };
    const interaction = patientArrived ? patientSeat : patientEntrance;
    const patientSprite = scene.add.text(interaction.x, interaction.y, patientIcons[patient.typ] ?? "🤒", {
      fontSize: "56px",
    }).setOrigin(0.5, 1).setVisible(patientArrived);
    const image = addImage(entrance.pozicia.x, entrance.pozicia.y, entranceFrames[0]);
    roomObjects.add(patientSprite);
    interactions.push({ x: patientSeat.x, y: patientSeat.y, label: "Talk to the patient",
      prompt: gameCopy.vyzvy?.pacient, target: "ambulancia", available: () => patientArrived });
    if (patientArrived) return;
    const arrivalMessage = scene.add.text(720, 82, pickCopy(gameCopy.prichod?.vchadza, "The patient is arriving.", {
      meno: patient.meno,
    }), { color: "#fff", fontSize: "24px", backgroundColor: "#14232d", padding: { x: 10, y: 8 },
      wordWrap: { width: 760 }, align: "center",
    }).setOrigin(0.5, 0);
    roomObjects.add(arrivalMessage);
    animateDoor(image, entranceFrames, entrance.msNaSnimku, () => {
      patientSprite.setVisible(true);
      scene.tweens.add({
        targets: patientSprite, x: patientSeat.x, y: patientSeat.y, duration: 680,
        onComplete: () => {
          patientArrived = true;
          if (!arrivalMessage.scene) return;
          arrivalMessage.setText(pickCopy(gameCopy.prichod?.sadol, "The patient is seated and ready."));
          scene.time.delayedCall(1500, () => { if (arrivalMessage.scene) arrivalMessage.setVisible(false); });
          animateDoor(image, [...entranceFrames].reverse(), entrance.msNaSnimku);
        },
      });
    });
  }

  function addStations(id, exams) {
    const target = id === "primar" ? "diagnoza" : id;
    const labels = { vysetrovna: "Examinations", archiv: "Archive records",
      zasadacka: "Consult the team", primar: "Submit a diagnosis" };
    const isExamRoom = id === "vysetrovna" || id === "archiv";
    const available = exams.filter(({ miestnost }) => miestnost === id);
    const stations = isExamRoom
      ? [...new Map(available.map((v) => [v.prop || v.id, v])).values()]
        .map((v) => ({ label: gameCopy.pristroje?.[v.prop] ?? v.nazov, prop: v.prop, id: v.id }))
      : [];
    for (const [i, interaction] of (stations.length ? stations : [{ label: labels[id] }]).entries()) {
      const x = 295 + (i % 3) * 235;
      const y = 536 + Math.floor(i / 3) * 104;
      const color = interaction.prop ? 0x88f1cc : 0x96b9c9;
      roomObjects.add(scene.add.rectangle(x, y - 22, 215, 63, 0x14232d).setStrokeStyle(2, color));
      roomObjects.add(scene.add.text(x, y - 22, interaction.label, {
        color: "#fff", align: "center", fontSize: "18px", wordWrap: { width: 192 },
      }).setOrigin(0.5));
      const interactionPrompt = gameCopy.vyzvy?.[{ vysetrovna: "pristroj", archiv: "archiv",
        zasadacka: "doktor", primar: "primar" }[id]];
      interactions.push({ x, y, label: interaction.label, prompt: pickCopy(interactionPrompt, "", { nazov: interaction.label }), target,
        filter: interaction.id ? { prop: interaction.prop, id: interaction.id, label: interaction.label } : null });
    }
  }

  function animateDoor(image, frames, duration, onComplete) {
    let index = 0;
    image.setTexture(frames[index]);
    scene.time.addEvent({ delay: duration, repeat: frames.length - 2, callback: () => {
      if (!image.scene) return;
      image.setTexture(frames[++index]);
      if (index === frames.length - 1) onComplete?.();
    } });
  }

  function travelTo(target) {
    const destination = rooms.find(({ id }) => id === target);
    if (!destination || destination === currentRoom || isTransitioning) return;
    isTransitioning = true;
    prompt.setVisible(false);
    const m = currentRoom;
    const camera = scene.cameras.main;
    const fadeDuration = settings.zatmenieMs;
    animateDoor(doorImage, m.frames, m.door.msNaSnimku, () => {
      scene.tweens.add({
        targets: player, x: m.exitPoint.x - m.x, y: m.exitPoint.y - m.y, duration: 420,
        onComplete: () => {
          camera.once("camerafadeoutcomplete", () => {
            showRoom(destination, destination.arrivalPoint);
            camera.once("camerafadeincomplete", () => {
              scene.input.keyboard.resetKeys();
              isTransitioning = false;
            });
            camera.fadeIn(fadeDuration);
          });
          camera.fadeOut(fadeDuration);
        },
      });
    });
  }

  function isAtDoor() {
    const { door: d, x, y } = currentRoom;
    return Phaser.Geom.Rectangle.Contains(new Phaser.Geom.Rectangle(d.x - x - 14, d.y - y - 8,
      d.width + 28, d.height + 32), player.x, player.y);
  }

  function findNearbyInteraction() {
    return interactions.find((interaction) => Phaser.Math.Distance.Between(player.x, player.y, interaction.x, interaction.y) <= 65);
  }

  function canWalkTo(x, y) {
    return [[-13, 0], [13, 0], [0, -9], [0, 9]].every(([dx, dy]) =>
      floorPolygon.contains(x + dx, y + dy)) && !currentRoom.obstacles.some((p) =>
      x + 13 > p.x - currentRoom.x && x - 13 < p.x - currentRoom.x + p.width
      && y + 9 > p.y - currentRoom.y && y - 9 < p.y - currentRoom.y + p.height);
  }

  function update(_, delta) {
    if (!player || isTransitioning || isDialogOpen()) {
      prompt?.setVisible(false);
      return;
    }
    const { W, A, S, D, UP, DOWN, LEFT, RIGHT } = keys;
    const dx = Number(D.isDown || RIGHT.isDown) - Number(A.isDown || LEFT.isDown);
    const dy = Number(S.isDown || DOWN.isDown) - Number(W.isDown || UP.isDown);
    const length = Math.hypot(dx, dy);
    if (length) {
      const step = Math.min(delta, 40) * 0.36 / length;
      if (canWalkTo(player.x + dx * step, player.y)) player.x += dx * step;
      if (canWalkTo(player.x, player.y + dy * step)) player.y += dy * step;
    }
    const atDoor = isAtDoor();
    const interaction = atDoor ? null : findNearbyInteraction();
    prompt.setVisible(atDoor || Boolean(interaction));
    if (atDoor || interaction) {
      const text = atDoor ? "[E] Choose a room"
        : interaction.available && !interaction.available() ? pickCopy(gameCopy.prichod?.nepripraveny, "Wait for the patient to sit down.")
          : interaction.prompt || `[E] ${interaction.label}`;
      prompt.setPosition(player.x, player.y - 125).setText(text);
    }
  }

  return {
    get isTransitioning() { return isTransitioning; },
    interact() {
      if (!player || isTransitioning || isDialogOpen()) return;
      if (isAtDoor()) {
        chooseRoom(rooms.filter(({ id }) => id !== currentRoom.id), travelTo);
        return;
      }
      const interaction = findNearbyInteraction();
      if (interaction && (!interaction.available || interaction.available())) openInteraction(interaction.target, interaction.filter);
    },
    resetKeys() { scene?.input.keyboard.resetKeys(); },
    destroy() { game.destroy(true); },
  };
}
