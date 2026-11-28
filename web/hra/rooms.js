const TRANSITIONS_URL = "/static/mapa/prechody.json";
const PATIENT_ROOM_URL = "/static/mapa/ambulancia.json";
const PATIENT_ART_URL = "/static/grafika/patients/manifest.json";

async function createFixedRoomGame({ patientId, patient, examinations, openInteraction, chooseRoom, chooseChairAction, isDialogOpen }) {
  const [mapData, patientRoomData, patientArt] = await Promise.all([
    api(TRANSITIONS_URL), api(PATIENT_ROOM_URL), api(PATIENT_ART_URL).catch(() => null),
  ]);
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
  const walkManifestUrl = new URL(settings.doctorWalk, new URL(TRANSITIONS_URL, location.origin)).href;
  const walk = await api(walkManifestUrl);
  const walkFrames = Object.fromEntries(Object.entries(walk.directions)
    .map(([direction, frames]) => [direction, frames.map((path) => textureKey(path, walkManifestUrl))]));
  const { doctor: doctorIntro, patient: patientIntro } = patientRoomData.consultationIntro;
  const illustration = patientArt?.patients?.[patientId];
  const illustrationKey = illustration?.image ? textureKey(illustration.image, PATIENT_ART_URL) : null;
  const arrivalArt = illustration?.arrival;
  const arrivalKey = arrivalArt?.image ? textureKey(arrivalArt.image, PATIENT_ART_URL) : null;
  const seatedTexture = textureKey(doctorIntro.seatedPose, PATIENT_ROOM_URL);
  const entrance = patientRoomData.dvere.find(({ id }) => id === patientIntro.entryDoorId);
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
  let scene, currentRoom, roomObjects, player, doorImage, prompt, floorPolygon, keys;
  let interactions = [];
  let patientArrived = false;
  let isTransitioning = false;
  let doctorEntering = true;
  let doctorSeated = false;
  let patientEntering = false;
  let patientSprite, patientArrivalArt, patientIllustration, patientDoor, arrivalMessage;
  const patientPosition = { ...patientIntro.spawn };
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
        for (const [direction, frames] of Object.entries(walkFrames)) {
          this.anims.create({
            key: `doctor-walk-${direction}`,
            frames: frames.map((key) => ({ key })),
            frameRate: 1000 / walk.frameMs,
            repeat: -1,
          });
        }
        keys = this.input.keyboard.addKeys("W,A,S,D,UP,DOWN,LEFT,RIGHT", false);
        showRoom(firstRoom, firstRoom.id === "ambulancia" ? doctorIntro.spawn : start);
        startDoctorEntrance();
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
    patientSprite = patientArrivalArt = patientIllustration = patientDoor = arrivalMessage = null;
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
    const spawn = m.id === "ambulancia" && doctorSeated ? doctorIntro.seat : playerStart;
    player = scene.add.sprite(spawn.x - m.x, spawn.y - m.y, doctorTexture)
      .setOrigin(settings.doktorKotvaX / 128, settings.doktorKotvaY / 192).setScale(0.77);
    roomObjects.add(player);
    if (doctorSeated && m.id === "ambulancia") stopDoctor();
    prompt = scene.add.text(0, 0, "", {
      color: "#fff", fontSize: "23px", backgroundColor: "#14232d", padding: { x: 10, y: 6 },
    }).setOrigin(0.5, 1).setVisible(false);
    roomObjects.add(prompt);
  }

  function addPatient() {
    const hasIllustration = illustrationKey && scene.textures.exists(illustrationKey);
    const hasArrivalArt = arrivalKey && scene.textures.exists(arrivalKey);
    const consultationSpot = hasIllustration && illustration.placement === "floor"
      ? patientIntro.route.at(-1) ?? patientIntro.seat : patientIntro.seat;
    patientSprite = scene.add.text(patientPosition.x, patientPosition.y, patientAvatar(patient.typ), {
      fontSize: "56px",
    }).setOrigin(0.5, 1).setVisible((patientEntering && !hasArrivalArt) || (patientArrived && !hasIllustration));
    patientDoor = addImage(entrance.pozicia.x, entrance.pozicia.y,
      entranceFrames[patientEntering ? entranceFrames.length - 1 : 0]);
    roomObjects.add(patientSprite);
    if (hasArrivalArt && !patientArrived) {
      patientArrivalArt = addPatientArt(patientPosition, arrivalKey, arrivalArt)
        .setFlipX(Boolean(arrivalArt.flipX)).setVisible(patientEntering);
    }
    if (hasIllustration) {
      patientIllustration = addPatientArt(consultationSpot, illustrationKey, illustration)
        .setVisible(patientArrived);
    }
    interactions.push({ ...consultationSpot, label: "Talk to the patient",
      prompt: gameCopy.vyzvy?.pacient, target: "ambulancia", available: () => patientArrived });
    arrivalMessage = scene.add.text(720, 82, "", { color: "#fff", fontSize: "24px",
      backgroundColor: "#14232d", padding: { x: 10, y: 8 },
      wordWrap: { width: 760 }, align: "center",
    }).setOrigin(0.5, 0).setVisible(false);
    roomObjects.add(arrivalMessage);
  }

  function addPatientArt(position, key, { width, height, anchor }) {
    // Cap wider artwork so its footprint fits the approach to the chair.
    const scale = Math.min(0.77, 165 / width);
    return addImage(position.x, position.y, key)
      .setOrigin(anchor.x / width, anchor.y / height)
      .setDisplaySize(width * scale, height * scale);
  }

  function showArrivalMessage(text) {
    arrivalMessage?.setText(text).setVisible(true);
  }

  function startDoctorEntrance() {
    const { frames, door } = currentRoom;
    animateDoor(doorImage, frames, door.msNaSnimku, () => {
      walkRoute(player, doctorIntro.route, 0.36, {
        onStep: playDoctorWalk,
        onComplete: () => {
          sitDown();
          doctorEntering = false;
          animateDoor(doorImage, [...frames].reverse(), door.msNaSnimku);
          scene.time.delayedCall(patientIntro.delayAfterDoctorSeatedMs, startPatientEntrance);
        },
      });
    });
  }

  function startPatientEntrance() {
    showArrivalMessage(pickCopy(gameCopy.prichod?.vchadza, "The patient is arriving.", { meno: patient.meno }));
    animateDoor(patientDoor, entranceFrames, entrance.msNaSnimku, () => {
      patientEntering = true;
      (patientArrivalArt ?? patientSprite)?.setVisible(true);
      walkRoute(patientPosition, patientIntro.route, 0.34, {
        onUpdate: () => (patientArrivalArt ?? patientSprite)?.setPosition(patientPosition.x, patientPosition.y),
        onComplete: () => {
          Object.assign(patientPosition, patientIntro.seat);
          patientArrived = true;
          patientEntering = false;
          patientArrivalArt?.setVisible(false);
          patientSprite?.setPosition(patientPosition.x, patientPosition.y).setVisible(!patientIllustration);
          patientIllustration?.setVisible(true);
          showArrivalMessage(pickCopy(gameCopy.prichod?.sadol, "The patient is seated and ready."));
          const message = arrivalMessage;
          scene.time.delayedCall(1500, () => { if (message?.scene) message.setVisible(false); });
          animateDoor(patientDoor, [...entranceFrames].reverse(), entrance.msNaSnimku);
        },
      });
    });
  }

  function walkRoute(actor, route, speed, { onStep, onUpdate, onComplete }) {
    let step = 0;
    function walkNextSegment() {
      if (step === route.length) {
        onComplete();
        return;
      }
      const { x, y } = route[step++];
      const dx = x - actor.x;
      const dy = y - actor.y;
      onStep?.(dx, dy);
      scene.tweens.add({
        targets: actor, x, y, duration: Math.max(1, Math.hypot(dx, dy) / speed),
        onUpdate,
        onComplete: walkNextSegment,
      });
    }
    walkNextSegment();
  }

  function playDoctorWalk(dx, dy) {
    const direction = Math.abs(dx) >= Math.abs(dy)
      ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up");
    player.setOrigin(walk.anchor.x / walk.width, walk.anchor.y / walk.height);
    player.play(`doctor-walk-${direction}`, true);
  }

  function stopDoctor() {
    player.stop();
    if (doctorSeated) {
      player.setTexture(seatedTexture)
        .setOrigin(doctorIntro.seatedAnchor.x / walk.width, doctorIntro.seatedAnchor.y / walk.height);
    } else {
      player.setTexture(doctorTexture)
        .setOrigin(settings.doktorKotvaX / 128, settings.doktorKotvaY / 192);
    }
  }

  function sitDown() {
    doctorSeated = true;
    player.setPosition(doctorIntro.seat.x, doctorIntro.seat.y);
    stopDoctor();
  }

  function standUp() {
    doctorSeated = false;
    player.setPosition(doctorIntro.stand.x, doctorIntro.stand.y);
    scene.input.keyboard.resetKeys();
    stopDoctor();
  }

  function atChair() {
    const zone = doctorIntro.interactionZone;
    return currentRoom.id === "ambulancia" && (doctorSeated
      || (player.x >= zone.x && player.x <= zone.x + zone.width
        && player.y >= zone.y && player.y <= zone.y + zone.height));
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
    if (image?.scene) image.setTexture(frames[index]);
    scene.time.addEvent({ delay: duration, repeat: frames.length - 2, callback: () => {
      index++;
      if (image?.scene) image.setTexture(frames[index]);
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
      walkRoute(player, [{ x: m.exitPoint.x - m.x, y: m.exitPoint.y - m.y }], 0.29, {
        onStep: playDoctorWalk,
        onComplete: () => {
          stopDoctor();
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
    if (!player || doctorEntering || isTransitioning || isDialogOpen()) {
      if (player?.anims.isPlaying && !doctorEntering && !isTransitioning) stopDoctor();
      prompt?.setVisible(false);
      return;
    }
    if (doctorSeated) {
      prompt.setPosition(player.x, player.y - 125).setText(patientArrived
        ? "[E] Talk to the patient or stand up" : "[E] Stand up").setVisible(true);
      return;
    }
    const { W, A, S, D, UP, DOWN, LEFT, RIGHT } = keys;
    const dx = Number(D.isDown || RIGHT.isDown) - Number(A.isDown || LEFT.isDown);
    const dy = Number(S.isDown || DOWN.isDown) - Number(W.isDown || UP.isDown);
    const length = Math.hypot(dx, dy);
    const oldX = player.x;
    const oldY = player.y;
    if (length) {
      const step = Math.min(delta, 40) * 0.36 / length;
      if (canWalkTo(player.x + dx * step, player.y)) player.x += dx * step;
      if (canWalkTo(player.x, player.y + dy * step)) player.y += dy * step;
    }
    if (player.x !== oldX || player.y !== oldY) playDoctorWalk(player.x - oldX, player.y - oldY);
    else if (player.anims.isPlaying) stopDoctor();
    if (atChair()) {
      prompt.setPosition(player.x, player.y - 125).setText("[E] Sit down").setVisible(true);
      return;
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
    get isTransitioning() { return doctorEntering || isTransitioning; },
    interact() {
      if (!player || doctorEntering || isTransitioning || isDialogOpen()) return;
      if (doctorSeated) {
        if (patientArrived) chooseChairAction(() => openInteraction("ambulancia"), standUp);
        else standUp();
        return;
      }
      if (atChair()) {
        sitDown();
        return;
      }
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
