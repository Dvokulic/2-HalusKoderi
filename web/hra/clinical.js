const PATIENT_ART_URL = "/static/grafika/patients/manifest.json";
let patientArtRequest;

function loadPatientArtwork() {
  patientArtRequest ??= api(PATIENT_ART_URL).catch(() => null);
  return patientArtRequest;
}

function renderPatientInterview(patient, artwork, questions, questionMinutes) {
  const portrait = artwork?.image
    ? new URL(artwork.image, new URL(PATIENT_ART_URL, location.origin)).href : "";
  return `
    <div class="clinical-patient">
      <div class="clinical-portrait">${portrait ? `<img src="${esc(portrait)}" alt="">` : ""}
        <span ${portrait ? "hidden" : ""} aria-hidden="true">${patientAvatar(patient.typ)}</span>
      </div>
      <div><h3>${esc(patient.meno)}</h3><p>${esc(patient.uvod)}</p></div>
    </div>
    <details class="clinical-chart">
      <summary>Patient chart</summary>
      <ul>${patient.karta.map((item) => `<li>${esc(item)}</li>`).join("")}</ul>
      ${patient.sprievod ? `<p><b>Companion:</b> ${esc(patient.sprievod)}</p>` : ""}
    </details>
    <div data-reply-slot></div>
    <h3>Suggested questions</h3>
    <div class="tlacidla clinical-orders">${questions.map((question) => `
      <button type="button" data-question="${esc(question.id)}" ${urobene(question.id) ? "disabled" : ""}>
        <span>${esc(question.otazka)}</span><small>${questionMinutes} min</small>
      </button>`).join("")}
    </div>
    <label class="clinical-field" for="volna-text">Your question</label>
    <div class="volna clinical-input-row">
      <input id="volna-text" placeholder="Ask in your own words…" maxlength="300">
      <button type="button" data-free-question>Ask</button>
    </div>`;
}

function renderClinicalTeam({ p, akcie, selectedFinding, selectedSpecialist, selectedDepth, hypoteza }) {
  const specialists = [
    ["diagnostik", "Diagnostician", "Suggests possible causes."],
    ["detektiv", "Detective", "Connects findings across sources."],
    ["skeptik", "Skeptic", "Tests the current hypothesis."],
  ];
  const knownFindings = [...p.otazky, ...p.vysetrenia].filter(({ id }) => akcie.includes(id));
  return `
    <div class="clinical-fields">
      <label class="clinical-field" for="consultation-finding">Finding to discuss
        <select id="consultation-finding">
          <option value="">General consultation</option>
          ${knownFindings.map(({ id, nazov, otazka }) => `
            <option value="${esc(id)}" ${id === selectedFinding ? "selected" : ""}>${esc(nazov ?? otazka)}</option>`).join("")}
        </select>
      </label>
      <label class="clinical-field" for="hypoteza">Current hypothesis
        <input id="hypoteza" value="${esc(hypoteza)}" placeholder="What might explain the symptoms?">
      </label>
    </div>
    <fieldset class="clinical-specialists">
      <legend>Choose a specialist</legend>
      ${specialists.map(([id, label, detail]) => `
        <label><input type="radio" name="specialist" value="${id}" ${id === selectedSpecialist ? "checked" : ""}>
          <strong>${label}</strong><span>${detail}</span>
        </label>`).join("")}
    </fieldset>
    <h3>Consultation depth</h3>
    <div class="urovne clinical-orders">${[1, 2, 3].map((depth) => {
      const level = p.urovne_rady[depth];
      return `<button type="button" data-depth="${depth}" aria-pressed="${depth === selectedDepth}">
        <span>${esc(level.nazov)}</span><small>${level.cas} min · −${level.body} pts</small>
      </button>`;
    }).join("")}</div>`;
}
