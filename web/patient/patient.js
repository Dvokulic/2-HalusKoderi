import { loadSharedCopy, translate } from "./patient-copy.js";
import { qrcode } from "./vendor/qrcode.mjs";

const app = document.querySelector("#app");
const notice = document.querySelector("#notice");
const loading = document.querySelector("#loading");
const accountProfile = document.querySelector("#account-profile");
const profileToggle = document.querySelector("#profile-toggle");
const sharedCopy = await loadSharedCopy();
const queryLanguage = new URLSearchParams(location.search).get("lang");
const requestedLanguage = ["sk", "en"].includes(queryLanguage) ? queryLanguage : null;
let lang = requestedLanguage ?? sharedCopy?.default?.lang ?? "sk";
let user;
let patientDetails = null;
let profileSetupPending = false;
let interview;
let result;
let history;
let sharedCase;
let view = "auth";
let historyBack = "symptoms";
let detailsBack = "symptoms";
let pending = false;
let openingRequest;
let evidenceCatalog;
let doctorIdleTimer;
let doctorIdeaSession;
const IDEA_AFTER_ANSWERS = 17;
const t = (key, values) => translate(sharedCopy, lang, key, values);
const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]
));

async function request(path, method = "GET", body) {
  const response = await fetch(`${path}?lang=${lang}`, {
    method,
    signal: AbortSignal.timeout(method === "GET" ? 25_000 : 100_000),
    ...(body === undefined ? {} : { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
  if (!response.ok) {
    const problem = response.status === 422 ? await response.json().catch(() => null) : null;
    throw Object.assign(new Error("API request failed"), { status: response.status, code: problem?.detail });
  }
  return response.status === 204 ? null : response.json();
}

function showError(key) {
  const doctorFeedback = app.querySelector(".doctor-feedback");
  if (doctorFeedback) {
    doctorFeedback.querySelector(".doctor-message").textContent = t(key === "error" ? "doctorRetry" : key);
    doctorFeedback.dataset.state = "reply";
    doctorFeedback.hidden = false;
    return doctorFeedback;
  }
  notice.textContent = t(key);
  notice.hidden = false;
  return notice;
}

function scheduleDoctorIdle() {
  clearTimeout(doctorIdleTimer);
  delete app.dataset.doctorIdle;
  if (app.hasAttribute("aria-busy") || !app.querySelector(".doctor-question")) return;
  doctorIdleTimer = setTimeout(() => {
    app.dataset.doctorIdle = "true";
  }, 2500);
}

function autoGrowTextarea(field) {
  field.style.height = "auto";
  field.style.height = `${field.scrollHeight}px`;
}

function registrationError(detail) {
  if (detail === "Enter a valid email" || detail?.some?.(({ loc }) => loc?.at(-1) === "email")) return "invalidEmail";
  if (detail?.some?.(({ loc, type }) => loc?.at(-1) === "password" && type === "string_too_short")) return "passwordTooShort";
  return null;
}

async function run(action, credentials = false) {
  if (pending) return;
  pending = true;
  app.setAttribute("aria-busy", "true");
  scheduleDoctorIdle();
  notice.hidden = true;
  const doctorFeedback = app.querySelector(".doctor-feedback");
  let thinkingTimer;
  if (doctorFeedback) {
    doctorFeedback.hidden = true;
    thinkingTimer = setTimeout(() => {
      doctorFeedback.querySelector(".doctor-message").textContent = t("doctorThinking");
      doctorFeedback.dataset.state = "thinking";
      doctorFeedback.hidden = false;
    }, 1000);
  } else {
    loading.textContent = t("loading");
  }
  const buttons = document.querySelectorAll("#app button:enabled, .header-controls button:enabled");
  for (const button of buttons) button.disabled = true;
  try {
    const feedback = await action();
    if (feedback === "answerStillOpen") {
      showError(feedback).focus();
    } else {
      render();
      app.focus();
    }
  } catch (error) {
    if (error.status === 401 && !credentials) {
      user = null;
      view = "auth";
      render();
    } else if (view === "result-pending") {
      render();
    }
    const clarification = error.code === "answer_needs_clarification";
    const message = showError(error.noticeKey ?? (clarification ? "optionClarify" : error.status === 403 ? "role"
      : error.status === 401 ? (credentials ? "credentials" : "unauthorized")
        : error.status === 409 && credentials ? "duplicate" : "error"));
    if (clarification) app.querySelector('[data-form="option-text"] input')?.focus();
    else message.focus();
  } finally {
    clearTimeout(thinkingTimer);
    if (doctorFeedback?.dataset.state === "thinking") doctorFeedback.hidden = true;
    for (const button of buttons) button.disabled = false;
    loading.textContent = "";
    pending = false;
    app.removeAttribute("aria-busy");
    scheduleDoctorIdle();
  }
}

function button(action, key, secondary = false) {
  const style = key === "back" ? "secondary back-action" : secondary ? "secondary" : "";
  return `<button type="button" data-action="${action}" class="${style}">${escape(t(key))}</button>`;
}

function renderDoctorFeedback() {
  return `<div class="doctor-feedback" role="status" tabindex="-1" hidden>
    <img class="doctor-feedback-avatar" src="../shared/doctor-avatar.svg" alt="" width="54" height="54">
    <p class="doctor-bubble"><span class="doctor-name">${escape(t("doctorName"))}</span><span class="doctor-message"></span><span class="thinking-dots" aria-hidden="true">•••</span></p>
  </div>`;
}

function renderDoctorQuestion(text, idea = false) {
  const avatar = idea ? "doctor-motion.svg#idea" : "doctor-avatar.svg";
  return `<p class="question doctor-question" aria-live="polite">
    <img class="doctor-question-avatar" src="../shared/${avatar}" alt="" width="42" height="42">
    <span><span class="doctor-name">${escape(t("doctorName"))}</span>${escape(text)}</span>
  </p>`;
}

function enterPatientFlow(details = user.patient_profile ?? null) {
  patientDetails = details;
  profileSetupPending = patientDetails === null;
  detailsBack = "symptoms";
  view = profileSetupPending ? "details" : "symptoms";
}

function readPatientDetails(values) {
  const details = {};
  const age = values.get("age");
  const sex = values.get("sex");
  const weight = values.get("weight_kg");
  const pregnancy = values.get("pregnancy_status");
  if (age !== null && age !== "") details.age = Number(age);
  if (sex) details.sex = sex;
  if (weight) details.weight_kg = Number(weight);
  if (sex === "F" && pregnancy) details.pregnancy_status = pregnancy;
  return details;
}

async function savePatientDetails(details) {
  user = await request("/api/me", "PATCH", { patient_profile: details });
  patientDetails = user.patient_profile;
  profileSetupPending = false;
}

function render() {
  const formName = { register: "register", details: "patient-details", symptoms: "new-case" }[view];
  const previousForm = (formName && app.querySelector(`form[data-form="${formName}"]`))
    || (view === "register" && app.querySelector('form[data-form="auth"]'));
  const draft = previousForm ? new FormData(previousForm) : null;
  document.documentElement.lang = lang;
  document.title = t("title");
  document.querySelector("#disclaimer").textContent = t("disclaimer");
  profileToggle.hidden = !user;
  profileToggle.setAttribute("aria-label", t("accountProfile"));
  document.querySelector("#profile-close").setAttribute("aria-label", t("closeProfile"));
  document.querySelector("#account-email").textContent = user?.email ?? "";
  document.querySelector("#account-first-name").textContent = user?.first_name ?? "";
  document.querySelector("#account-last-name").textContent = user?.last_name ?? "";
  document.querySelector("#account-age").textContent = user?.patient_profile?.age ?? "";
  document.querySelector("#account-sex").textContent = user?.patient_profile?.sex === "F" ? t("sexFemale")
    : user?.patient_profile?.sex === "M" ? t("sexMale") : "";
  document.querySelector("#account-weight").textContent = user?.patient_profile?.weight_kg ?? "";
  for (const label of document.querySelectorAll("[data-profile-copy]")) {
    label.textContent = t(label.dataset.profileCopy);
  }
  if (!user && accountProfile.open) accountProfile.close();
  document.querySelectorAll("[data-language]").forEach((option) => {
    option.setAttribute("aria-pressed", String(option.dataset.language === lang));
  });
  const idea = interview && doctorIdeaSession !== interview.session_id && (
    (view === "interview" && interview.progress.answered >= IDEA_AFTER_ANSWERS)
    || (view === "result" && !isUrgent(result))
  );
  if (idea) doctorIdeaSession = interview.session_id;
  const content = {
    auth: renderAuth, register: renderAuth, details: renderDetails, symptoms: renderSymptoms, interview: renderInterview,
    result: renderResult, history: renderHistory,
    "result-pending": renderPendingResult,
  }[view](idea);
  const mild = view === "result" && result.likely_nothing_serious === true && !isUrgent(result);
  app.innerHTML = `<section class="card"${mild ? ' data-mild-result="true"' : ""}${idea ? ' data-doctor-idea' : ""}>${content}</section>`;
  const values = draft ?? (view === "details" && patientDetails ? Object.entries(patientDetails) : null);
  if (values) {
    const form = app.querySelector(`form[data-form="${formName}"]`);
    for (const [name, value] of values) {
      const field = form.elements.namedItem(name);
      if (field) field.value = value;
    }
    if (form.elements.sex) updatePregnancyField(form);
  }
  for (const field of app.querySelectorAll("textarea")) autoGrowTextarea(field);
  scheduleDoctorIdle();
}

function renderAuth() {
  const registering = view === "register";
  return `<h1>${escape(t(registering ? "createPatientProfile" : "title"))}</h1>
    <p class="muted">${escape(t("demoAccount"))}</p>
    <form data-form="${registering ? "register" : "auth"}">
      ${registering ? `<label>${escape(t("firstName"))}<input name="first_name" autocomplete="given-name" required maxlength="80"></label>
      <label>${escape(t("lastName"))}<input name="last_name" autocomplete="family-name" required maxlength="80"></label>` : ""}
      <label>${escape(t("email"))}<input type="email" name="email" autocomplete="email" required maxlength="254"></label>
      <label>${escape(t("password"))}<input type="password" name="password" autocomplete="${registering ? "new-password" : "current-password"}" required maxlength="128"></label>
      ${registering ? renderProfileFields(true) : ""}
      <div class="actions">
        <button type="submit">${escape(t(registering ? "register" : "signIn"))}</button>
        ${registering ? button("cancel-register", "back", true) : button("show-register", "register", true)}
      </div>
    </form>`;
}

function renderProfileFields(required = false) {
  const requiredAttribute = required ? " required" : "";
  return `<fieldset class="profile-fields">
        <legend>${escape(t(required ? "patientDetailsTitle" : "profileOptional"))}</legend>
        <label>${escape(t("age"))}<input name="age" type="number" min="0" max="120" step="1" inputmode="numeric"${requiredAttribute}></label>
        <label>${escape(t("sex"))}<select name="sex"${requiredAttribute}>
          <option value="">${escape(t(required ? "selectSex" : "sexUnspecified"))}</option>
          <option value="F">${escape(t("sexFemale"))}</option>
          <option value="M">${escape(t("sexMale"))}</option>
        </select></label>
        <label>${escape(t("weightKg"))}<input name="weight_kg" type="number" step="any" inputmode="decimal"${requiredAttribute}></label>
        <div data-pregnancy-field hidden>
          <label>${escape(t("pregnancyStatus"))}<select name="pregnancy_status" disabled>
            <option value="">${escape(t("skipProfileField"))}</option>
            <option value="yes">${escape(t("yes"))}</option>
            <option value="no">${escape(t("no"))}</option>
            <option value="unknown">${escape(t("noAnswer"))}</option>
          </select></label>
        </div>
    </fieldset>`;
}

function renderDetails() {
  return `<h1>${escape(t(profileSetupPending ? "createPatientProfile" : "patientDetailsTitle"))}</h1>
    <form data-form="patient-details">
      ${renderProfileFields()}
      <div class="actions">
        <button type="submit">${escape(t("save"))}</button>
        ${profileSetupPending ? "" : button("cancel-details", "back", true)}
      </div>
    </form>`;
}

function renderSymptoms() {
  return `<h1>${escape(t("title"))}</h1>
    ${renderDoctorQuestion(t("symptomsTitle"))}
    ${renderDoctorFeedback()}
    <form data-form="new-case">
      <label>${escape(t("openingDescription"))}<textarea name="description" aria-required="true" maxlength="2000"></textarea></label>
      <div class="actions"><button type="submit">${escape(t("newCase"))}</button></div>
    </form>`;
}

function renderInterview(idea) {
  const question = interview.question;
  const useText = (question.type === "categorical" || question.type === "multi") && question.options.length > 6;
  const unknown = `<button type="button" class="secondary" data-answer="unknown">${escape(t("noAnswer"))}</button>`;
  let answers;
  if (useText) {
    const minimum = Number(question.options[0].value);
    const numericScale = question.type === "categorical" && Number.isInteger(minimum)
      && question.options.every(({ label, value }, index) => label === String(minimum + index) && value === label);
    const hint = numericScale ? t("optionRangeHint", { min: minimum, max: minimum + question.options.length - 1 })
      : question.type === "multi" ? t("optionListHint") : "";
    answers = `<form data-form="option-text">
      <label>${escape(t("freeText"))}<input name="text" type="text" maxlength="160" required
        ${hint ? 'aria-describedby="option-list-hint"' : ""}
        ${numericScale && minimum >= 0 ? 'inputmode="numeric"' : ""}></label>
      ${hint ? `<small id="option-list-hint">${escape(hint)}</small>` : ""}
      <div class="actions"><button type="submit">${escape(t("answer"))}</button>${unknown}</div>
    </form>`;
  } else if (question.type === "binary") {
    answers = ["yes", "no"].map((value) =>
      `<button type="button" data-answer="${value}">${escape(t(value))}</button>`).join("");
  } else if (question.type === "multi") {
    answers = `<form data-form="multi">${question.options.map((option, index) => `
      <label class="choice"><input type="checkbox" name="choice" value="${index}">${escape(option.label)}</label>`).join("")}
      <button type="submit" disabled>${escape(t("answer"))}</button></form>`;
  } else {
    answers = question.options.map((option, index) =>
      `<button type="button" data-option="${index}">${escape(option.label)}</button>`).join("");
  }
  return `<h1>${escape(t("title"))}</h1>
    <p class="muted">${escape(t("answered"))}: <span id="answered-count">${interview.progress.answered}</span></p>
    ${renderDoctorQuestion(question.text, idea)}
    ${renderDoctorFeedback()}
    ${useText ? answers : `<form data-form="free-text">
      <label>${escape(t("freeText"))}<textarea name="text" required maxlength="2000"></textarea></label>
      <button type="submit">${escape(t("answer"))}</button>
    </form>
    <div class="action-list">${answers}${unknown}</div>`}<div class="actions">${button("home", "back", true)}</div>`;
}

function sourceLink(value) {
  if (!value) return `<small>${escape(t("missingSource"))}</small>`;
  try {
    const url = new URL(value);
    if (url.protocol === "https:" || url.protocol === "http:") {
      return `<a href="${escape(url.href)}" rel="noopener noreferrer" target="_blank">${escape(t("source"))}</a>`;
    }
  } catch { /* Invalid URL: do not render a link. */ }
  return `<small>${escape(t("missingSource"))}</small>`;
}

function disease(item) {
  const entries = Array.isArray(item.why) ? item.why : [];
  const why = entries.flatMap(({ evidence }) => {
    const term = Object.hasOwn(evidenceCatalog ?? {}, evidence) ? evidenceCatalog[evidence] : null;
    const key = `evidence_${evidence}`;
    const fallback = sharedCopy?.t?.(key, lang);
    const label = term?.[`label_${lang}`] || term?.label_en || (fallback !== key ? fallback : null);
    return label ? [`<li>${escape(label)}</li>`] : [];
  });
  return `<article class="result-entry"><h3>${escape(item.name)}</h3>
    ${item.rule_out_by ? `<p>${escape(item.rule_out_by)}</p>` : ""}${sourceLink(item.source_url)}
    ${why.length ? `<details><summary>${escape(t("why"))}</summary><ul>${why.join("")}</ul></details>` : ""}</article>`;
}

function renderUncertainty() {
  const levels = { high: "confidenceHigh", medium: "confidenceMedium", low: "confidenceLow" };
  const level = Object.hasOwn(levels, result.confidence_level) ? t(levels[result.confidence_level]) : "";
  if (!level && !result.no_confident_match) return "";
  return `<section>
    ${level ? `<h2>${escape(t("confidence"))}</h2><p>${escape(level)}</p>` : ""}
    ${result.no_confident_match ? `<p>${escape(t("noConfidentMatch"))}</p>` : ""}
  </section>`;
}

function stopsInterview(currentResult) {
  return Boolean(currentResult.red_flag) || currentResult.triage === "112";
}

function isUrgent(currentResult) {
  return stopsInterview(currentResult) || currentResult.triage === "emergency";
}

function renderResult(idea) {
  const urgent = isUrgent(result);
  const stopped = stopsInterview(result);
  const [top, ...others] = result.top ?? [];
  const rareWatch = result.rare_watch ?? [];
  const refinement = (result.refine_by ?? []).filter((item) => item.question?.trim());
  return `${idea ? `<div class="doctor-result-heading">
    <img src="../shared/doctor-motion.svg#idea" alt="" width="64" height="76">
    <h1>${escape(t("result"))}</h1>
  </div>` : `<h1>${escape(t("result"))}</h1>`}
    ${result.mock ? `<p class="muted">${escape(t("mock"))}</p>` : ""}
    <section class="question ${urgent ? "urgent" : ""}" ${urgent ? 'role="status"' : ""}>
      <h2>${escape(t("nextStep"))}</h2><strong>${escape(t(`triage_${result.triage}`))}</strong>
      ${result.red_flag || result.summary ? `<p>${escape(result.red_flag ?? result.summary)}</p>` : ""}
      ${sourceLink(result.red_flag_source_url ?? result.source_url ?? top?.source_url)}
    </section>
    ${stopped ? "" : renderUncertainty()}
    ${!stopped && top ? `<section><h2>${escape(t("likely"))}</h2>${disease(top)}</section>` : ""}
    ${!stopped && others.length ? `<section><h2>${escape(t("more"))}</h2>${others.map(disease).join("")}</section>` : ""}
    ${!stopped && rareWatch.length ? `<section><h2>${escape(t("ruleOut"))}</h2>${rareWatch.map(disease).join("")}</section>` : ""}
    ${!stopped && refinement.length ? `<section><h2>${escape(t("refineResult"))}</h2><ul>${refinement.map((item) => (
      `<li>${escape(item.question)}</li>`
    )).join("")}</ul></section>` : ""}
    ${!stopped && result.self_care?.length ? `<section><h2>${escape(t("selfCare"))}</h2><ul>${result.self_care.map((item) => (
      `<li>${escape(item.text)} ${sourceLink(item.source_url)}</li>`
    )).join("")}</ul></section>` : ""}
    ${!stopped && result.checkback_days ? `<p>${escape(t("checkBack", { days: result.checkback_days }))}</p>` : ""}
    <div class="actions">${sharedCase ? "" : button("share", "share")}${button("home", "back", true)}</div>
    ${sharedCase ? renderShare() : ""}
    ${!stopped ? `<details><summary>${escape(t("changed"))}</summary><form data-form="change">
      <label>${escape(t("describeChange"))}<textarea name="text" required maxlength="2000"></textarea></label>
      <button type="submit">${escape(t("save"))}</button>
    </form></details>` : ""}`;
}

function renderShare() {
  const { code, expires_at: expiresAt } = sharedCase;
  const url = new URL("/doctor/", location.origin);
  url.searchParams.set("code", code);
  url.searchParams.set("lang", lang);
  const qr = qrcode(0, "M");
  qr.addData(url.href);
  qr.make();
  const svg = encodeURIComponent(qr.createSvgTag(5, 20));
  return `<section class="share-panel">
    <div>
      <h2>${escape(t("shareCode"))}</h2>
      <strong class="share-code">${escape(code)}</strong>
      <a href="${escape(url.href)}" target="_blank" rel="noopener noreferrer">${escape(t("shareLink"))}</a>
      <p class="muted">${escape(t("shareExpires", { date: new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short" }).format(expiresAt * 1000) }))}</p>
      ${button("revoke-share", "stopSharing", true)}
    </div>
    <img src="data:image/svg+xml,${svg}" alt="" width="185" height="185">
  </section>`;
}

function renderPendingResult() {
  return `<h1>${escape(t("result"))}</h1>
    ${renderDoctorFeedback()}
    <div class="actions">${button("retry-result", "retryResult")}${button("home", "back", true)}</div>`;
}

function renderDoctorFindings(entry) {
  const findings = entry.timeline.filter(({ kind }) => kind === "finding");
  if (!findings.length) return "";
  return `<details><summary>${escape(t("doctorFindings"))} (${findings.length})</summary>
    <ul>${findings.map((finding) => {
      const value = Array.isArray(finding.value) ? finding.value.join(", ") : finding.value;
      const description = finding.text ?? [finding.evidence_id, value].filter((part) => part != null).join(": ");
      return `<li>${escape(description)}</li>`;
    }).join("")}</ul></details>`;
}

function renderHistory() {
  return `<h1>${escape(t("history"))}</h1>
    ${history.length ? history.map((entry, index) => `<article class="history-entry">
      <p>${escape(t(entry.progress.done ? "result" : "incomplete"))} · ${escape(t("date"))}:
      ${escape(new Intl.DateTimeFormat(lang, { dateStyle: "medium", timeStyle: "short" })
        .format(new Date(entry.updated_at.replace(" ", "T") + "Z")))}</p>
      ${renderDoctorFindings(entry)}
      <button type="button" data-case="${index}">${escape(t("openCase"))}</button></article>`).join("")
    : `<p>${escape(t("noHistory"))}</p>`}
    ${button("history-back", "back", true)}`;
}

async function updateInterview(payload) {
  const { session_id: sessionId, question } = interview;
  let status;
  try {
    status = await request(`/api/sessions/${sessionId}/answer`, "POST", payload);
    if (typeof status?.progress?.done !== "boolean" || (!status.progress.done && !status.question?.id)) {
      throw new Error("Invalid interview status");
    }
  } catch (error) {
    if (error.status && error.status !== 409 && error.status < 500) throw error;
    const cases = await request("/api/history").catch(() => []);
    status = cases.find((entry) => entry.session_id === sessionId);
    if (!status || (!status.progress?.done && (!status.question?.id || status.question.id === question.id))) {
      throw error;
    }
  }
  interview = { ...interview, ...status };
  if (!status.progress.done && status.question.id === question.id) {
    document.getElementById("answered-count").textContent = status.progress.answered;
    return "answerStillOpen";
  }
  await showInterview();
}

async function showInterview() {
  if (!interview.progress.done && interview.question) {
    view = "interview";
    return;
  }
  view = "result-pending";
  await openResult();
}

async function openResult() {
  const path = `/api/sessions/${interview.session_id}`;
  [result, sharedCase] = await Promise.all([
    request(`${path}/result`), request(`${path}/share`).catch(() => null),
  ]);
  if (!isUrgent(result) && !evidenceCatalog) {
    evidenceCatalog = await fetch("../doctor/evidence-labels.json", { signal: AbortSignal.timeout(5_000) })
      .then((response) => response.ok ? response.json() : undefined)
      .catch(() => undefined);
  }
  view = "result";
}

app.addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.target;
  const values = new FormData(form);
  const description = form.dataset.form === "new-case" ? values.get("description").trim() : null;
  if (description === "") {
    showError("openingRequired");
    form.elements.description.focus();
    return;
  }
  if (["free-text", "option-text"].includes(form.dataset.form) && !values.get("text").trim()) {
    showError("answerRequired");
    form.elements.text.focus();
    return;
  }
  const weight = values.get("weight_kg");
  if (weight && (!Number.isFinite(Number(weight)) || Number(weight) <= 0)) {
    showError("weightInvalid");
    form.elements.weight_kg.focus();
    return;
  }
  run(async () => {
    switch (form.dataset.form) {
      case "auth":
      case "register": {
        const registering = form.dataset.form === "register";
        const mode = registering ? "register" : "login";
        const details = registering ? readPatientDetails(values) : null;
        const credentials = { email: values.get("email"), password: values.get("password") };
        const names = registering ? { first_name: values.get("first_name"), last_name: values.get("last_name") } : {};
        try {
          user = await request(`/api/${mode}`, "POST", {
            ...credentials, ...names, role: "patient", lang, ...(registering ? { patient_profile: details } : {}),
          });
        } catch (error) {
          if (mode === "register" && error.status === 422) error.noticeKey = registrationError(error.code);
          throw error;
        }
        if (user.role !== "patient") {
          await request("/api/logout", "POST");
          user = null;
          throw Object.assign(new Error("Patient account required"), { status: 403 });
        }
        if (registering && user.patient_profile == null) {
          // Older registration responses may omit details the patient already submitted.
          await savePatientDetails(details).catch(() => {});
        }
        enterPatientFlow(user.patient_profile ?? details);
        break;
      }
      case "patient-details": {
        await savePatientDetails(readPatientDetails(values));
        view = detailsBack;
        break;
      }
      case "new-case": {
        const opening = user.patient_profile == null ? { ...patientDetails, description } : { description };
        const payload = JSON.stringify(opening);
        if (openingRequest?.payload !== payload) openingRequest = { payload, id: crypto.randomUUID() };
        interview = await request("/api/sessions", "POST", { ...opening, request_id: openingRequest.id });
        sharedCase = null;
        await showInterview();
        openingRequest = null;
        break;
      }
      case "free-text":
        return updateInterview({ text: values.get("text") });
      case "option-text":
        return updateInterview({ evidence_id: interview.question.id, text: values.get("text") });
      case "multi":
        return updateInterview({ evidence_id: interview.question.id,
          value: values.getAll("choice").map((index) => interview.question.options[Number(index)].value) });
      case "change":
        result = await request(`/api/sessions/${interview.session_id}/change`, "POST", { text: values.get("text") });
        break;
    }
  }, ["auth", "register"].includes(form.dataset.form));
});

function updatePregnancyField(form) {
  const field = form.querySelector("[data-pregnancy-field]");
  const pregnancy = form.elements.pregnancy_status;
  const visible = form.elements.sex.value === "F";
  field.hidden = !visible;
  pregnancy.disabled = !visible;
  if (!visible) pregnancy.value = "";
}

app.addEventListener("keydown", (event) => {
  const field = event.target;
  if (event.key !== "Enter" || event.shiftKey || event.isComposing
    || !field.matches('form:is([data-form="new-case"], [data-form="free-text"]) textarea')) return;
  event.preventDefault();
  if (!pending && !event.repeat) field.form.requestSubmit();
});

app.addEventListener("input", scheduleDoctorIdle);
app.addEventListener("input", (event) => {
  if (event.target.tagName === "TEXTAREA") autoGrowTextarea(event.target);
});

app.addEventListener("invalid", (event) => {
  const field = event.target;
  if (!field.matches('form:is([data-form="free-text"], [data-form="option-text"]) [name="text"]')) return;
  event.preventDefault();
  showError("answerRequired");
  field.focus();
}, true);

app.addEventListener("change", (event) => {
  const field = event.target;
  if (field.matches('form:is([data-form="patient-details"], [data-form="register"]) select[name="sex"]')) {
    updatePregnancyField(field.form);
  }
  if (field.matches('form[data-form="multi"] input[name="choice"]')) {
    field.form.querySelector('button[type="submit"]').disabled = !field.form.querySelector('input[name="choice"]:checked');
  }
});

function handleAction(event) {
  const target = event.target.closest("button");
  if (!target || target.type === "submit") return;
  const { action, answer, option, case: caseIndex } = target.dataset;
  run(async () => {
    if (action === "show-register") {
      view = "register";
    } else if (action === "cancel-register") {
      view = "auth";
    } else if (answer !== undefined || option !== undefined) {
      const value = option !== undefined ? interview.question.options[Number(option)].value
        : answer === "unknown" ? null : answer === "yes";
      return updateInterview({ evidence_id: interview.question.id, value });
    } else if (caseIndex !== undefined) {
      interview = history[Number(caseIndex)];
      sharedCase = null;
      await showInterview();
    } else if (action === "retry-result") {
      await openResult();
    } else if (action === "history") {
      history = await request("/api/history");
      if (view !== "history") historyBack = view;
      view = "history";
    } else if (action === "history-back") {
      if (historyBack === "interview") {
        interview = history.find((entry) => entry.session_id === interview.session_id) ?? interview;
        await showInterview();
      } else if (historyBack === "result") {
        view = "result-pending";
        await openResult();
      } else {
        view = historyBack;
      }
    } else if (action === "share") {
      sharedCase = await request(`/api/sessions/${interview.session_id}/share`, "POST");
    } else if (action === "revoke-share") {
      await request(`/api/sessions/${interview.session_id}/share`, "DELETE");
      sharedCase = null;
    } else if (action === "edit-details" && view !== "details") {
      detailsBack = view;
      view = "details";
    } else if (action === "cancel-details") {
      view = detailsBack;
    } else if (action === "logout") {
      await request("/api/logout", "POST");
      user = interview = result = history = sharedCase = null;
      patientDetails = null;
      openingRequest = null;
      view = "auth";
      location.replace(`/?lang=${lang}`);
    } else if (action === "home") {
      view = "symptoms";
    }
  });
}

app.addEventListener("click", handleAction);
profileToggle.addEventListener("click", () => {
  if (!user || pending) return;
  profileToggle.focus();
  accountProfile.showModal();
});
accountProfile.addEventListener("click", (event) => {
  if (!event.target.closest("button[data-action]")) return;
  accountProfile.close();
  handleAction(event);
});

document.querySelectorAll("[data-language]").forEach((button) => {
  button.addEventListener("click", () => run(async () => {
    lang = button.dataset.language;
    sharedCopy?.setLanguage?.(lang);
    if (!user) return;
    user = await request("/api/me", "PATCH", { lang });
    if (view === "result") await openResult();
    if (view === "interview" || view === "history") {
      history = await request("/api/history");
      if (view === "interview") interview = history.find((entry) => entry.session_id === interview.session_id) ?? interview;
    }
  }));
});

try {
  const response = await fetch("/api/me");
  if (response.ok) {
    const account = await response.json();
    lang = requestedLanguage ?? account.lang;
    if (account.role === "patient") {
      user = account;
      enterPatientFlow();
    }
  }
} catch {
  showError("error");
}
sharedCopy?.setLanguage?.(lang);
render();
