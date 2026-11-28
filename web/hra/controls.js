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
  const logDetails = $("#medical-log-details");
  const gameError = $("#game-error");
  const emptyNotebook = document.createElement("p");
  emptyNotebook.className = "empty-notebook male";
  notebook.append(emptyNotebook);
  const findingNotice = document.createElement("p");
  findingNotice.className = "male finding-notice";
  findingNotice.setAttribute("role", "status");
  dialogue.append(findingNotice);
  const roomPicker = document.createElement("dialog");
  roomPicker.className = "game-dialog room-picker";
  roomPicker.setAttribute("aria-label", "Where would you like to go?");
  $("#hra").append(roomPicker);
  let roomGame;
  let isBusy = false;
  let stationFilter;

  $("#hra").classList.add("room-game");
  $("#game-world").hidden = false;
  gameDialog.append(sceneContent, notebook, dialogue);

  const renderTeamRoom = MIESTNOSTI.zasadacka;
  MIESTNOSTI.zasadacka = () => {
    const availableFindings = [...S.p.otazky, ...S.p.vysetrenia].filter(({ id }) => S.akcie.includes(id));
    const options = availableFindings.map(({ id, nazov: title, otazka: question }) =>
      `<option value="${esc(id)}" ${id === S.selectedFinding ? "selected" : ""}>${esc(title ?? question)}</option>`);
    return `<label class="finding-picker" for="consultation-finding">Show the doctor a finding
        <select id="consultation-finding" ${availableFindings.length ? "" : "disabled"}>
          <option value="">General consultation</option>${options.join("")}
        </select>
      </label>${renderTeamRoom()}`;
  };
  sceneContent.addEventListener("change", (event) => {
    if (event.target.id === "consultation-finding") S.selectedFinding = event.target.value;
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
    findings.append(findings.firstElementChild);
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
    $("#dialog-heading").textContent = isNotebook ? "Medical log" : filter?.label ?? getRoomName(roomId);
    gameDialog.classList.toggle("medical-log-dialog", isNotebook);
    logTab.setAttribute("aria-expanded", String(isNotebook));
    logDetails.hidden = !isNotebook;
    if (isNotebook) {
      $("#log-patient").textContent = S.p.pacient.meno;
      $("#log-doctor").textContent = S.hrac;
      $("#log-reason").textContent = S.p.pacient.uvod;
    }
    emptyNotebook.textContent = pickCopy(gameCopy.zapisnik?.prazdny, "Your notebook is empty.");
    sceneContent.hidden = isNotebook;
    dialogue.hidden = isNotebook;
    notebook.hidden = !isNotebook;
    if (!gameDialog.open) gameDialog.showModal();
  }

  const baseRenderRoom = chod;
  function renderRoom(roomId) {
    baseRenderRoom(roomId);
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
    stationFilter = null;
    await loadGameCopy();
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
