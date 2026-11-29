import i18n, { t } from "../shared/i18n.js";

(() => {
  const $ = (id) => document.getElementById(id);
  const caseForm = $("case-form");
  const findingForm = $("finding-form");
  const authForm = $("auth-form");
  const codeInput = $("case-code");
  const historyPanel = $("clinician-history");
  const historyToggle = $("history-toggle");
  const state = { code: "", report: null, demo: false, demoFindings: [], busy: false };
  let recentCases = [];
  let authTarget = "case-status";
  const statusKeys = new Map();
  const evidenceLabels = fetch("./evidence-labels.json")
    .then((response) => response.ok ? response.json() : {})
    .catch(() => ({}));
  let evidenceCatalog = {};

  function node(tag, text, className) {
    const element = document.createElement(tag);
    if (text != null) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function timestampNode(rawTimestamp) {
    const timestamp = typeof rawTimestamp === "string" && /^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/.test(rawTimestamp)
      ? rawTimestamp.replace(" ", "T") + "Z" : rawTimestamp;
    if (!timestamp || !Number.isFinite(Date.parse(timestamp))) return null;
    const label = new Intl.DateTimeFormat(i18n.lang, { dateStyle: "medium", timeStyle: "short" }).format(new Date(timestamp));
    const time = node("time", label);
    time.dateTime = timestamp;
    return time;
  }

  function status(id, key, error = false) {
    statusKeys.set(id, key);
    $(id).textContent = key ? t(key) : "";
    $(id).dataset.error = String(error);
  }

  function translated(key, fallback) {
    const value = t(key);
    return value === key ? fallback : value;
  }

  function localized(record, field) {
    return record?.[field + "_" + i18n.lang] ?? record?.[field] ?? record?.[field + "_en"];
  }

  function evidenceId(item) {
    return typeof item === "string" ? item : item?.id ?? item?.evidence_id ?? item?.evidence;
  }

  function evidenceLabel(item) {
    const id = evidenceId(item);
    const terms = Object.hasOwn(evidenceCatalog, id) ? evidenceCatalog[id] : undefined;
    const label = localized(item, "label") ?? localized(item, "name") ?? localized(item, "text")
      ?? localized(terms, "label")
      ?? translated("evidence_" + id, id);
    const englishKey = "evidence_" + id;
    const english = t(englishKey, "en");
    const englishName = item?.label_en ?? item?.name_en ?? item?.text_en ?? state.report?.evidence_en?.[id]
      ?? terms?.label_en ?? (english !== englishKey ? english : undefined);
    return label && englishName && englishName !== label ? label + " (" + englishName + ")" : label ?? englishName ?? t("noData");
  }

  function valueLabel(value, evidence) {
    if (value === true) return t("yes");
    if (value === false) return t("no");
    if (value == null) return t("unknown");
    if (Array.isArray(value)) return value.map((item) => valueLabel(item, evidence)).join(", ");
    const options = Object.hasOwn(evidenceCatalog, evidence) ? evidenceCatalog[evidence].options : null;
    if (options && Object.hasOwn(options, value)) return localized(options[value], "label") ?? String(value);
    return translated("value_" + value, String(value));
  }

  function list(id, items, makeItem) {
    $(id).replaceChildren(...(items.length ? items.map(makeItem) : [node("li", t("noData"), "muted")]));
  }

  function answerRow(label, value) {
    const row = node("div", null, "answer-row");
    row.append(node("dt", label), node("dd", value));
    return row;
  }

  function percent(value) {
    if (!Number.isFinite(value)) return "–";
    if (value >= .995) return ">99%";
    if (value > 0 && value < .01) return "<1%";
    return new Intl.NumberFormat(i18n.lang, { style: "percent", maximumFractionDigits: 1 }).format(value);
  }

  function metric(value, kind) {
    const wrapper = node("div", percent(value), "metric metric-" + kind);
    if (!Number.isFinite(value)) return wrapper;
    const track = node("span", null, "metric-track");
    const fill = node("span", null, "metric-fill");
    fill.style.width = Math.max(0, Math.min(value * 100, 100)) + "%";
    track.setAttribute("aria-hidden", "true");
    track.append(fill);
    wrapper.append(track);
    return wrapper;
  }

  function displayName(entry) {
    const label = node("span", localized(entry, "name") ?? entry.id, "diagnosis-label");
    if (entry.name_en && entry.name_en !== label.textContent) label.append(node("span", entry.name_en, "term"));
    return label;
  }

  function sourceLink(item, label = t("source")) {
    try {
      const url = new URL(item.source_url);
      if (url.protocol !== "https:" && url.protocol !== "http:") return null;
      const a = node("a", label);
      a.href = url.href;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      return a;
    } catch { return null; }
  }

  function why(entry) {
    const details = node("details", null, "why-details");
    details.append(node("summary", t("why")));
    const content = node("div", null, "why-content");
    const contributions = Array.isArray(entry.why) ? entry.why : [];
    if (contributions.length) {
      const effects = node("ul", null, "impact-list");
      effects.setAttribute("aria-label", t("evidenceImpact"));
      const max = Math.max(...contributions.map(({ effect }) => Math.abs(effect) || 0), Number.EPSILON);
      const format = new Intl.NumberFormat(i18n.lang, { signDisplay: "exceptZero", maximumFractionDigits: 3 });
      for (const contribution of contributions) {
        const impact = node("li", null, "impact");
        const track = node("span", null, "impact-track");
        track.setAttribute("aria-hidden", "true");
        const bar = node("span", null, contribution.effect < 0 ? "negative" : "");
        bar.style.width = (Math.abs(contribution.effect) || 0) / max * 100 + "%";
        track.append(bar);
        impact.append(node("span", evidenceLabel(contribution)), track,
          node("span", Number.isFinite(contribution.effect) ? format.format(contribution.effect) : "–"));
        effects.append(impact);
      }
      content.append(effects);
    } else content.append(node("p", t("noData"), "muted"));
    const source = sourceLink(entry);
    if (source) content.append(source);
    details.append(content);
    return details;
  }

  function renderDifferential(entries) {
    const destination = $("differential");
    if (!entries.length) {
      destination.replaceChildren(node("p", t("noData"), "muted section-note"));
      return;
    }
    const table = node("table", null, "differential-table");
    const heading = table.createTHead().insertRow();
    for (const key of ["diagnosis", "probability", "match"]) {
      const cell = node("th", t(key));
      cell.scope = "col";
      heading.append(cell);
    }
    const body = table.createTBody();
    for (const entry of entries) {
      const row = body.insertRow();
      row.insertCell().append(displayName(entry));
      row.insertCell().append(metric(entry.probability, "probability"));
      row.insertCell().append(metric(entry.match, "match"));
      const rationale = body.insertRow().insertCell();
      rationale.className = "why-cell";
      rationale.colSpan = 3;
      rationale.append(why(entry));
    }
    const wrapper = node("div", null, "table-scroll");
    wrapper.append(table);
    destination.replaceChildren(wrapper);
  }

  function renderRare(entries) {
    const cards = entries.map((entry) => {
      const hpo = entry.source === "hpo";
      const card = node("article", null, hpo ? "rare-item rare-item-hpo" : "rare-item");
      const title = node("h3");
      title.append(displayName(entry));
      card.append(title);
      if (hpo) card.append(node("p", t("hpoSource"), "source-tag"));
      const numbers = node("dl", null, "rare-metrics");
      for (const key of ["probability", "match"]) {
        if (hpo && !Number.isFinite(entry[key])) continue;
        const pair = node("div");
        const data = node("dd");
        data.append(metric(entry[key], key));
        pair.append(node("dt", t(key)), data);
        numbers.append(pair);
      }
      if (numbers.childElementCount) card.append(numbers);
      const ruleOut = localized(entry, "rule_out_by");
      if (typeof ruleOut === "string" && ruleOut) {
        const line = node("p", null, "section-note");
        line.append(node("strong", t("ruleOut")), " · " + ruleOut);
        card.append(line);
      }
      card.append(why(entry));
      const ai = hpo ? entry.ai_summary : null;
      const aiText = localized(ai, "text");
      const citation = ai && sourceLink(ai, t("aiSummarySource"));
      if (typeof aiText === "string" && aiText.trim() && citation) {
        const detail = node("aside", null, "ai-summary");
        const footer = node("p");
        footer.append(citation, " · " + t("aiSummaryReview"));
        detail.append(node("h4", t("aiSummary")), node("p", aiText), footer);
        card.append(detail);
      }
      return card;
    });
    $("rare-watch").replaceChildren(...(cards.length ? cards : [node("p", t("noData"), "muted section-note")]));
  }

  function render() {
    const report = state.report;
    $("report").hidden = !report;
    if (!report) return;
    const result = report.result ?? report;
    const triages = { "112": "triage112", emergency: "triageEmergency", doctor: "triageDoctor", home: "triageHome" };
    const redFlag = Boolean(result.red_flag) || result.triage === "112";
    const urgent = redFlag || result.triage === "emergency";
    const mild = !urgent && result.likely_nothing_serious === true;
    $("report").classList.toggle("report-mild", mild);
    $("demo-notice").hidden = !state.demo && !result.mock;
    $("demo-scenarios").hidden = !state.demo;
    $("demo-notice").textContent = t(state.demo ? "demoNotice" : "mockNotice");
    $("urgent-report").hidden = !urgent;
    if (urgent) {
      const title = redFlag ? "redFlag" : "triage";
      $("urgent-report").replaceChildren(node("strong", t(title)),
        node("span", typeof result.red_flag === "string" && result.red_flag
          ? result.red_flag : t(triages[result.triage] ?? "redFlagText")));
    }
    const uncertainty = $("uncertainty-report");
    const noMatch = result.no_confident_match === true;
    uncertainty.hidden = redFlag || (!noMatch && result.confidence_level !== "low");
    if (!uncertainty.hidden) {
      uncertainty.replaceChildren(node("strong", t(noMatch ? "noConfidentMatch" : "lowConfidence")),
        node("span", t("provisionalMatches")));
    }
    const summary = [answerRow(t("triage"), t(triages[result.triage] ?? "noData"))];
    const levels = { high: "confidenceHigh", medium: "confidenceMedium", low: "confidenceLow" };
    const level = Object.hasOwn(levels, result.confidence_level) ? t(levels[result.confidence_level]) : "";
    const confidence = Number.isFinite(result.confidence) ? percent(result.confidence) : "";
    if (level || confidence || !redFlag) {
      summary.push(answerRow(t("confidence"), [level, confidence].filter(Boolean).join(" · ") || "–"));
    }
    if (!urgent && Number.isFinite(result.checkback_days)) {
      summary.push(answerRow(t("checkBack"), t("checkBackDays", { days: result.checkback_days })));
    }
    const { age, sex, weight_kg: weight, pregnancy_status: pregnancy } = report.profile ?? {};
    if (Number.isFinite(age)) summary.push(answerRow(t("age"), String(age)));
    if (sex === "F" || sex === "M") summary.push(answerRow(t("sex"), t(sex === "F" ? "female" : "male")));
    if (Number.isFinite(weight)) {
      const formattedWeight = new Intl.NumberFormat(i18n.lang).format(weight);
      summary.push(answerRow(t("patient.weightKg"), formattedWeight));
    }
    if (sex === "F" || pregnancy) {
      const status = pregnancy === "yes" || pregnancy === "no" ? pregnancy : "profileUnknown";
      summary.push(answerRow(t("pregnancy"), t(status)));
    }
    $("overview").replaceChildren(...summary);
    $("summary").textContent = redFlag ? "" : localized(result, "summary") ?? "";
    $("summary").hidden = !$("summary").textContent;
    const overviewSource = !redFlag && result.top?.[0] && sourceLink(result.top[0]);
    const advice = !redFlag && Array.isArray(result.advice) ? result.advice : [];
    $("report-advice").hidden = !overviewSource || !advice.length;
    if (!$("report-advice").hidden) list("advice-list", advice, (item) => node("li", item));
    $("overview-source").hidden = !overviewSource || ($("summary").hidden && $("report-advice").hidden);
    $("overview-source").replaceChildren(...(overviewSource ? [overviewSource] : []));
    $("overview-notes").hidden = $("summary").hidden && $("overview-source").hidden;
    const top = result.top ?? [];
    const rare = result.rare_watch ?? [];
    renderDifferential(top);
    renderRare(rare);
    $("missing").closest("section").hidden = redFlag;

    const timeline = [...(report.timeline ?? []), ...(state.demo ? state.demoFindings : [])];
    const recordedAnswers = new Map();
    for (const item of timeline) {
      if (item.kind === "answer" && item.evidence_id) recordedAnswers.set(item.evidence_id, item);
    }
    const symptoms = report.symptoms ?? report.answers ?? [...recordedAnswers.values()];
    const rows = Array.isArray(symptoms)
      ? symptoms.map((item) => answerRow(evidenceLabel(item), valueLabel(item.value, evidenceId(item))))
      : Object.entries(symptoms).map(([id, value]) => answerRow(evidenceLabel(id), valueLabel(value, id)));
    $("symptoms").replaceChildren(...(rows.length ? rows : [node("div", t("noData"), "muted")]));
    list("timeline", timeline, (item) => {
      if (typeof item === "string") return node("li", item);
      const message = localized(item, "text") ?? localized(item, "label")
        ?? (item.evidence_id ? evidenceLabel(item) + " · " + valueLabel(item.value, item.evidence_id) : valueLabel(item.value));
      const line = node("li", message);
      const time = timestampNode(item.at ?? item.created_at ?? item.timestamp);
      if (time) line.append(time);
      return line;
    });
    const refine = Array.isArray(result.refine_by) && result.refine_by.length ? result.refine_by : result.missing ?? [];
    list("missing", refine, (item) => node("li", localized(item, "question") ?? evidenceLabel(item)));
    const references = new Map();
    for (const entry of [...top, ...rare, ...(result.sources ?? [])]) {
      const link = sourceLink(entry, localized(entry, "name") ?? entry.source_url);
      if (link) references.set(link.href, link);
    }
    list("sources", [...references.values()], (link) => {
      const item = node("li");
      item.append(link);
      return item;
    });
  }

  async function request(path, body) {
    const options = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined;
    const response = await fetch(path + "?lang=" + i18n.lang, options);
    if (!response.ok) {
      const error = new Error("HTTP " + response.status);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  function setBusy(busy) {
    state.busy = busy;
    for (const button of document.querySelectorAll(".workspace form button, #history-list button")) button.disabled = busy;
  }

  function markError(error, target) {
    const needsLogin = error.status === 401 || error.status === 403;
    authForm.hidden = !needsLogin;
    if (needsLogin) {
      authTarget = target === "history-status" ? target : "case-status";
      recentCases = [];
      renderHistory();
    }
    status(target, needsLogin ? "signInRequired" : error.status === 404 ? "notFound" : "failed", true);
  }

  function renderHistory() {
    list("history-list", recentCases, ({ code, last_opened_at }) => {
      const item = node("li");
      const button = node("button", null, "button button-secondary clinician-history-item");
      button.type = "button";
      button.disabled = state.busy;
      button.append(node("span", code, "clinician-history-code"));
      const time = timestampNode(last_opened_at);
      if (time) button.append(time);
      button.append(node("span", t("openCase")));
      button.addEventListener("click", async () => {
        codeInput.value = code;
        await openReport({ demo: false, code });
        if (state.report && state.code === code) $("report-overview").focus();
      });
      item.append(button);
      return item;
    });
  }

  async function refreshHistory() {
    status("history-status", "loading");
    try {
      recentCases = await request("/api/doctor/history");
      status("history-status", recentCases.length ? "" : "noRecentCases");
    } catch (error) {
      recentCases = [];
      markError(error, "history-status");
    }
    renderHistory();
  }

  async function openHistory() {
    if (state.busy) return;
    historyPanel.hidden = false;
    historyToggle.setAttribute("aria-expanded", "true");
    authForm.hidden = true;
    setBusy(true);
    try { await refreshHistory(); }
    finally { setBusy(false); }
  }

  function casePath() {
    return "/api/doctor/case/" + encodeURIComponent(state.code);
  }

  async function openReport({ demo, code }) {
    if (state.busy) return;
    setBusy(true);
    const changingCase = code !== state.code || demo !== state.demo;
    if (changingCase) {
      state.demoFindings = [];
      state.report = null;
      status("finding-status", "");
      findingForm.reset();
      render();
    }
    state.demo = demo;
    state.code = code;
    authForm.hidden = true;
    status("case-status", "loading");
    const lang = i18n.lang;
    try {
      evidenceCatalog = await evidenceLabels;
      if (demo) {
        const response = await fetch("./sample-case.json");
        if (!response.ok) throw new Error("Sample case unavailable");
        const sample = (await response.json())[lang];
        const variant = sample.variants?.[$("demo-scenario").value];
        state.report = variant ? { ...sample, result: variant } : sample;
      } else {
        state.report = await request(casePath());
        if (!historyPanel.hidden) await refreshHistory();
      }
      status("case-status", demo ? "" : "caseOpened");
    } catch (error) { markError(error, "case-status"); }
    finally {
      setBusy(false);
      if (lang !== i18n.lang) openReport({ demo, code });
      else render();
    }
  }

  caseForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const code = codeInput.value.trim();
    if (code) openReport({ demo: false, code });
  });
  $("demo-case").addEventListener("click", () => openReport({ demo: true, code: "" }));
  historyToggle.addEventListener("click", () => {
    if (historyPanel.hidden) openHistory();
    else {
      historyPanel.hidden = true;
      historyToggle.setAttribute("aria-expanded", "false");
      if (authTarget === "history-status") authForm.hidden = true;
    }
  });
  $("demo-scenario").addEventListener("change", () => {
    state.demoFindings = [];
    findingForm.reset();
    status("finding-status", "");
    openReport({ demo: true, code: "" });
  });

  authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (state.busy) return;
    setBusy(true);
    const values = new FormData(authForm);
    let signedIn = false;
    try {
      const register = event.submitter?.value === "register";
      const credentials = { email: values.get("email"), password: values.get("password") };
      if (register) await request("/api/register", { ...credentials, role: "doctor", lang: i18n.lang });
      else await request("/api/login", credentials);
      signedIn = true;
      authForm.reset();
    } catch { status(authTarget, "signInFailed", true); }
    finally { setBusy(false); }
    if (signedIn) {
      if (authTarget === "history-status") openHistory();
      else openReport({ demo: false, code: state.code });
    }
  });

  findingForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = $("finding").value.trim();
    if (state.busy || !text || !state.report) return;
    const lang = i18n.lang;
    setBusy(true);
    status("finding-status", "loading");
    try {
      if (state.demo) {
        state.demoFindings.push({ text, at: new Date().toISOString() });
      } else {
        const updated = await request(casePath() + "/findings", { text });
        state.report = updated.result
          ? { ...state.report, ...updated }
          : { ...state.report, result: updated };
        try { state.report = await request(casePath()); }
        catch {
          state.report.timeline = [
            ...(state.report.timeline ?? []),
            { kind: "finding", text, at: new Date().toISOString() },
          ];
        }
      }
      render();
      findingForm.reset();
      status("finding-status", state.demo ? "demoFindingSaved" : "findingSaved");
    } catch (error) { markError(error, "finding-status"); }
    finally {
      setBusy(false);
      if (lang !== i18n.lang) openReport({ demo: state.demo, code: state.code });
    }
  });

  document.addEventListener("languagechange", () => {
    for (const [id, key] of statusKeys) $(id).textContent = key ? t(key) : "";
    if (!historyPanel.hidden) renderHistory();
    if (state.report && !state.busy) openReport({ demo: state.demo, code: state.code });
  });

  const params = new URLSearchParams(location.search);
  if (params.has("code") && params.get("code").trim()) {
    codeInput.value = params.get("code").trim();
    openReport({ demo: false, code: codeInput.value });
  } else if (params.get("demo") === "1") {
    openReport({ demo: true, code: "" });
  }
})();
