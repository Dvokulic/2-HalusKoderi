// Connects the room game to the screens, state, and actions in web/hra.js.
(() => {
  if (!window.Phaser) return;

  const mapElement = $("#hospital-map");
  const gameDialog = $("#game-dialog");
  const sceneContent = $("#scena");
  const dialogue = $(".dialog");
  const notebook = $(".zapisnik");
  const findings = $("#zapisnik");
  const logTab = $("#medical-log-tab");
  const logCount = $("#medical-log-count");
  const gameError = $("#game-error");
  const findingNotice = document.createElement("p");
  findingNotice.className = "male finding-notice";
  findingNotice.setAttribute("role", "status");
  dialogue.append(findingNotice);
  const roomPicker = document.createElement("dialog");
  roomPicker.className = "game-dialog room-picker clinical-panel";
  roomPicker.setAttribute("aria-label", "Where would you like to go?");
  $("#hra").append(roomPicker);
  let roomGame;
  let isBusy = false;
  let stationFilter;

  $("#hra").classList.add("room-game");
  $("#game-world").hidden = false;
  gameDialog.append(sceneContent, notebook, dialogue);

  gameDialog.classList.add("clinical-panel");
  MIESTNOSTI.ambulancia = () => renderPatientInterview(S.p.pacient, S.caseArtwork, S.p.otazky, S.p.cas_otazka);
  MIESTNOSTI.zasadacka = () => renderClinicalTeam(S);
  sceneContent.addEventListener("change", (event) => {
    if (event.target.id === "consultation-finding") S.selectedFinding = event.target.value;
    if (event.target.name === "specialist") S.selectedSpecialist = event.target.value;
  });
  sceneContent.addEventListener("input", (event) => {
    if (event.target.id === "hypoteza") S.hypoteza = event.target.value;
  });
  sceneContent.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button || isBusy) return;
    if (button.hasAttribute("data-question")) akcia(button.dataset.question);
    if (button.hasAttribute("data-free-question")) volnaOtazka();
    if (button.hasAttribute("data-depth")) {
      S.selectedDepth = Number(button.dataset.depth);
      sceneContent.querySelectorAll("[data-depth]").forEach((option) => {
        option.setAttribute("aria-pressed", String(option === button));
      });
      porada(S.selectedSpecialist, S.selectedDepth);
    }
  });
  sceneContent.addEventListener("keydown", (event) => {
    if (event.target.id === "volna-text" && event.key === "Enter") {
      event.preventDefault();
      volnaOtazka();
    }
  });

  const baseApi = api;
  api = (path, payload) => {
    const speaker = { "/api/otazka": "pacient", "/api/tim": payload?.doktor ?? "vseobecne",
      "/api/diagnoza": "primar" }[path];
    if (speaker && gameDialog.open) {
      const waitingCopy = gameCopy.cakanie_ai;
      const text = pickCopy(waitingCopy?.[speaker], pickCopy(waitingCopy?.vseobecne, "Please wait…"));
      dialog($("#dialog-kto").textContent, text);
    }
    if (path === "/api/tim" && payload?.videne?.includes(S.selectedFinding)) {
      payload = { ...payload, nalez: S.selectedFinding };
    }
    return baseApi(path, payload);
  };

  const appendFinding = pridajNalez;
  pridajNalez = (type, title, text) => {
    appendFinding(type, title, text);
    logCount.textContent = findings.childElementCount;
    findingNotice.textContent = pickCopy(gameCopy.zapisnik?.novy_nalez, "New entry: {nazov}", { nazov: title });
  };

  const renderResult = ukazVysledok;
  ukazVysledok = (result) => {
    renderResult(result);
    localizeResult(result);
  };

  function openInteraction(roomId, filter = null) {
    const isNotebook = roomId === "zapisnik";
    stationFilter = filter;
    if (!isNotebook) renderRoom(roomId);
    const panelTitles = { ambulancia: "Patient interview", zasadacka: "Consult the medical team",
      diagnoza: "Submit a diagnosis" };
    $("#dialog-heading").textContent = isNotebook ? "Medical log"
      : filter?.label ?? panelTitles[roomId] ?? getRoomName(roomId);
    gameDialog.classList.toggle("medical-log-dialog", isNotebook);
    logTab.setAttribute("aria-expanded", String(isNotebook));
    if (isNotebook) {
      $("#log-patient").textContent = S.p.pacient.meno;
      $("#log-doctor").textContent = S.hrac;
      $("#log-location").textContent = getRoomName(roomGame.roomId);
      $("#log-elapsed").textContent = `${S.cas} min`;
      $("#log-reason").textContent = S.p.pacient.uvod;
    }
    sceneContent.hidden = isNotebook;
    dialogue.hidden = isNotebook;
    notebook.hidden = !isNotebook;
    if (!gameDialog.open) gameDialog.showModal();
  }

  const baseRenderRoom = chod;
  function renderRoom(roomId) {
    const chartOpen = sceneContent.querySelector(".clinical-chart")?.open;
    const wasAsking = document.activeElement?.id === "volna-text" || document.activeElement?.hasAttribute("data-free-question");
    const answeredQuestion = document.activeElement?.dataset.question;
    baseRenderRoom(roomId);
    const replySlot = sceneContent.querySelector("[data-reply-slot]");
    if (replySlot) replySlot.append(dialogue);
    else if (dialogue.parentElement !== gameDialog) gameDialog.append(dialogue);
    if (roomId === "ambulancia") {
      sceneContent.querySelector(".clinical-chart").open = Boolean(chartOpen);
      const portrait = sceneContent.querySelector(".clinical-portrait img");
      if (portrait) {
        const showFallback = () => {
          portrait.hidden = true;
          portrait.nextElementSibling.hidden = false;
        };
        if (portrait.complete && !portrait.naturalWidth) showFallback();
        else portrait.addEventListener("error", showFallback, { once: true });
      }
      if (gameDialog.open && (wasAsking || answeredQuestion)) {
        const nextQuestion = answeredQuestion && sceneContent.querySelector("[data-question]:not(:disabled)");
        (nextQuestion || $("#volna-text")).focus();
      }
    }
    const roomCopy = gameCopy.miestnosti?.[roomId];
    const heading = sceneContent.querySelector("h2");
    if (heading) {
      if (stationFilter) heading.textContent = stationFilter.label;
      else if (roomCopy?.nazov) heading.textContent = roomCopy.nazov;
      if (roomCopy?.popis) {
        if (heading.nextElementSibling?.matches("p.male")) heading.nextElementSibling.textContent = roomCopy.popis;
        else appendNote(heading, roomCopy.popis);
      }
    }
    if (stationFilter && (roomId === "vysetrovna" || roomId === "archiv")) {
      const roomExams = S.p.vysetrenia.filter(({ miestnost }) => miestnost === roomId);
      sceneContent.querySelectorAll(".vys-karta").forEach((card, i) => {
        const exam = roomExams[i];
        card.hidden = stationFilter.prop ? exam.prop !== stationFilter.prop : exam.id !== stationFilter.id;
      });
    }
  }
  chod = (roomId) => {
    if (roomGame && S.koniec && roomId === "diagnoza") openInteraction(roomId);
    else renderRoom(roomId);
  };

  const baseShowScreen = obrazovka;
  obrazovka = (id) => {
    if (id !== "hra") {
      if (gameDialog.open) gameDialog.close();
      if (roomPicker.open) roomPicker.close();
      roomGame?.destroy();
      roomGame = null;
    }
    baseShowScreen(id);
  };

  function serializeAction(action, onError) {
    return async (...args) => {
      if (isBusy) return;
      isBusy = true;
      gameError.hidden = true;
      findingNotice.textContent = "";
      try {
        return await action(...args);
      } catch (err) {
        console.error(err);
        onError?.();
        const message = pickCopy(gameCopy.zapisnik?.chyba_spojenia, "The action could not be completed. Please try again.");
        if (gameDialog.open) dialog("Connection error", message);
        else {
          gameError.textContent = message;
          gameError.hidden = false;
        }
      } finally {
        isBusy = false;
      }
    };
  }

  const baseStartGame = zacni;
  zacni = serializeAction(async (patientId) => {
    S.selectedFinding = "";
    S.selectedSpecialist = "diagnostik";
    S.selectedDepth = null;
    stationFilter = null;
    const [, art] = await Promise.all([loadGameCopy(), loadPatientArtwork()]);
    S.caseArtwork = art?.patients?.[patientId];
    await baseStartGame(patientId);
    logCount.textContent = findings.childElementCount;
    roomGame = await createFixedRoomGame({
      patientId,
      patient: S.p.pacient,
      examinations: S.p.vysetrenia,
      openInteraction,
      chooseRoom,
      chooseChairAction,
      isDialogOpen: () => gameDialog.open || roomPicker.open || isBusy,
    });
    mapElement.focus();
  });
  akcia = serializeAction(akcia);
  volnaOtazka = serializeAction(volnaOtazka);
  porada = serializeAction(porada);
  stanovDiagnozu = serializeAction(stanovDiagnozu, () => { $("#diag-btn").disabled = false; });

  function chooseRoom(rooms, travelTo) {
    showPicker("Where would you like to go?", rooms.map(({ id }) => ({
      label: getRoomName(id), run: () => travelTo(id),
    })), "Stay here (Esc)");
  }

  function chooseChairAction(talk, stand) {
    showPicker("What would you like to do?", [
      { label: "Talk to the patient", run: talk },
      { label: "Stand up", run: stand },
    ], "Keep sitting (Esc)");
  }

  function showPicker(title, actions, cancelLabel) {
    const heading = document.createElement("h2");
    heading.textContent = title;
    roomPicker.setAttribute("aria-label", title);
    const options = actions.map(({ label, run }) => {
      const button = document.createElement("button");
      button.textContent = label;
      button.addEventListener("click", () => {
        roomPicker.close();
        run();
      });
      return button;
    });
    const stayButton = document.createElement("button");
    stayButton.textContent = cancelLabel;
    stayButton.addEventListener("click", () => roomPicker.close());
    roomPicker.replaceChildren(heading, ...options, stayButton);
    roomPicker.showModal();
    options[0].focus();
    roomPicker.onkeydown = (event) => {
      if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
      event.preventDefault();
      const buttons = [...options, stayButton];
      const index = buttons.indexOf(document.activeElement);
      const direction = event.key === "ArrowDown" ? 1 : -1;
      buttons[(index + direction + buttons.length) % buttons.length].focus();
    };
  }

  $("#close-dialog").addEventListener("click", () => gameDialog.close());
  logTab.addEventListener("click", () => {
    if (roomGame && !roomGame.isTransitioning && !isBusy && !gameDialog.open && !roomPicker.open) {
      openInteraction("zapisnik");
    }
  });
  function focusMap() {
    roomGame?.resetKeys();
    if (roomGame && !gameDialog.open && !roomPicker.open) mapElement.focus();
  }
  gameDialog.addEventListener("close", focusMap);
  gameDialog.addEventListener("close", () => logTab.setAttribute("aria-expanded", "false"));
  roomPicker.addEventListener("close", focusMap);

  mapElement.addEventListener("keydown", (event) => {
    if (!roomGame || roomGame.isTransitioning || gameDialog.open || roomPicker.open || event.ctrlKey || event.metaKey || event.altKey) return;
    const key = event.key.toLowerCase();
    if (key.startsWith("arrow")) event.preventDefault();
    if (key === "e" && !event.repeat && !isBusy) roomGame.interact();
    if ((key === "i" || (key === "tab" && !event.shiftKey)) && !event.repeat) {
      event.preventDefault();
      openInteraction("zapisnik");
    }
  });
})();
