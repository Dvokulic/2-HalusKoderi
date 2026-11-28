(function () {
  const dictionary = {
    sk: {
      brand: "HalušKóderi", product: "Virtuálna ambulancia", language: "Jazyk",
      home: "Domov", patientPortal: "Pre pacienta", doctorPortal: "Pre lekára",
      disclaimer: "Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.",
      welcome: "Virtuálna ambulancia", landingTitle: "Od prvého príznaku k lepším otázkam.",
      landingIntro: "Prejdite rozhovorom o príznakoch a zdieľajte prehľad s lekárom cez kód.",
      patientAction: "Začať rozhovor", doctorAction: "Otvoriť správu",
      landingDoctor: "Pre ambulanciu", landingDoctorTitle: "Vysvetlenie za každým odhadom.",
      landingDoctorText: "V správe sú odpovede pacienta, možné diagnózy, ich zdroje a priestor na doplnenie nálezu.",
      workspace: "Lekárska konzola", caseTitle: "Správa o prípade", caseIntro: "Zadajte kód, ktorý vám pacient zdieľal.",
      shareCode: "Zdieľací kód", codePlaceholder: "Zadajte kód", openCase: "Otvoriť prípad",
      demoCase: "Ukážkový prípad", demoNotice: "Simulácia so syntetickými dátami. Výsledky sú ukážkové.",
      mockNotice: "Výsledok z testovacieho modelu.", demoLabel: "Ukážka", overview: "Prehľad",
      symptoms: "Príznaky a odpovede", timeline: "Časová os", differential: "Diferenciálna diagnostika",
      differentialHelp: "Pravdepodobnosť zohľadňuje výskyt ochorenia. Zhoda vyjadruje, ako príznaky sedia na dané ochorenie.",
      diagnosis: "Možná diagnóza", probability: "Pravdepodobnosť", match: "Zhoda",
      why: "Prečo?", expandWhy: "Zobraziť vplyv odpovedí", rareWatch: "Zriedkavé možnosti",
      rareHelp: "Možnosti s nízkou pravdepodobnosťou, ktoré stojí za to zvážiť.",
      ruleOut: "Na vylúčenie", missing: "Čo ešte zistiť", sources: "Zdroje", source: "Zdroj",
      findings: "Doplniť nález", findingsHelp: "Pridajte výsledok vyšetrenia alebo pozorovanie na prepočet správy.",
      finding: "Nový nález", findingPlaceholder: "Zadajte výsledok vyšetrenia", addFinding: "Pridať a prepočítať",
      findingSaved: "Nález bol pridaný. Správa je aktualizovaná.",
      demoFindingSaved: "Ukážkový nález bol pridaný do časovej osi. Odhady testovacieho modelu sú pevné.",
      noData: "Bez dostupných údajov.", loading: "Načítava sa…", failed: "Spojenie so serverom zlyhalo. Skúste to znova.",
      notFound: "Pre tento kód sa správa nenašla.", signInRequired: "Prihláste sa cez účet lekára.",
      signIn: "Prihlásiť sa", email: "E-mail", password: "Heslo", signInFailed: "Prihlásenie sa nepodarilo.",
      caseOpened: "Správa je načítaná.", yes: "Áno", no: "Nie", unknown: "Neviem", optional: "Nepovinné",
      triage: "Triáž", triageHome: "Domáce sledovanie", triageDoctor: "Kontaktovať lekára",
      triageEmergency: "Pohotovosť", triage112: "Volajte 112", redFlag: "Varovné príznaky",
      redFlagText: "Výsledok obsahuje urgentné odporúčanie.", sourceUnavailable: "Zdroj zatiaľ nie je dostupný.",
      checkBack: "Kontrola", checkBackDays: "Do {days} dní", confidence: "Istota modelu", summary: "Súhrn",
      evidence_fever: "Horúčka", evidence_cough: "Kašeľ", evidence_chest_pain: "Bolesť na hrudi", evidence_onset: "Začiatok príznakov",
      value_sudden: "Náhle", value_gradual: "Postupne", evidenceImpact: "Vplyv odpovede podľa modelu",
      register: "Vytvoriť účet", login: "Prihlásenie", logout: "Odhlásiť sa",
      age: "Vek", sex: "Pohlavie", female: "Žena", male: "Muž",
      history: "História", share: "Zdieľať s lekárom", startInterview: "Začať rozhovor",
      answer: "Odpoveď", send: "Odoslať", progress: "Priebeh", result: "Výsledok",
      somethingChanged: "Niečo sa zmenilo", freeText: "Napíšte vlastnú odpoveď",
      mostLikely: "Najpravdepodobnejšie", needsRulingOut: "Treba vylúčiť", advice: "Odporúčania",
    },
    en: {
      brand: "HalušKóderi", product: "Virtual clinic", language: "Language",
      home: "Home", patientPortal: "Patient", doctorPortal: "Doctor",
      disclaimer: "Educational prototype, not a medical device. A doctor decides.",
      welcome: "Virtual clinic", landingTitle: "From the first symptom to better questions.",
      landingIntro: "Answer questions about your symptoms and share a report with your doctor via a code.",
      patientAction: "Start an interview", doctorAction: "Open a report",
      landingDoctor: "For clinicians", landingDoctorTitle: "See what led to each estimate.",
      landingDoctorText: "The report brings together patient answers, possible diagnoses, sources and a form to add findings.",
      workspace: "Clinician workspace", caseTitle: "Case report", caseIntro: "Enter the code shared by your patient.",
      shareCode: "Share code", codePlaceholder: "Enter share code", openCase: "Open case",
      demoCase: "Sample case", demoNotice: "Simulation using synthetic data. The results are for demonstration.",
      mockNotice: "Result from the test model.", demoLabel: "Demo", overview: "Overview",
      symptoms: "Symptoms and answers", timeline: "Timeline", differential: "Differential diagnosis",
      differentialHelp: "Probability accounts for how common a condition is. Match measures how closely the symptoms fit.",
      diagnosis: "Possible diagnosis", probability: "Probability", match: "Match",
      why: "Why?", expandWhy: "Show the impact of answers", rareWatch: "Rare possibilities",
      rareHelp: "Low-probability conditions that are worth considering.",
      ruleOut: "To rule out", missing: "What to ask next", sources: "Sources", source: "Source",
      findings: "Add a finding", findingsHelp: "Add a test result or observation to recompute the report.",
      finding: "New finding", findingPlaceholder: "Enter a test result", addFinding: "Add and recompute",
      findingSaved: "Finding added. The report has been refreshed.",
      demoFindingSaved: "Sample finding added to the timeline. The test model uses fixed estimates.",
      noData: "No data available.", loading: "Loading…", failed: "Could not reach the server. Try again.",
      notFound: "No report was found for this code.", signInRequired: "Sign in with a clinician account.",
      signIn: "Sign in", email: "Email", password: "Password", signInFailed: "Could not sign in.",
      caseOpened: "Report loaded.", yes: "Yes", no: "No", unknown: "Don't know", optional: "Optional",
      triage: "Triage", triageHome: "Monitor at home", triageDoctor: "Contact a doctor",
      triageEmergency: "Emergency department", triage112: "Call 112", redFlag: "Red flags",
      redFlagText: "The result contains an urgent recommendation.", sourceUnavailable: "Source currently unavailable.",
      checkBack: "Check back", checkBackDays: "Within {days} days", confidence: "Model confidence", summary: "Summary",
      evidence_fever: "Fever", evidence_cough: "Cough", evidence_chest_pain: "Chest pain", evidence_onset: "Symptom onset",
      value_sudden: "Sudden", value_gradual: "Gradual", evidenceImpact: "Impact of the answer according to the model",
      register: "Create account", login: "Sign in", logout: "Sign out",
      age: "Age", sex: "Sex", female: "Female", male: "Male",
      history: "History", share: "Share with my doctor", startInterview: "Start an interview",
      answer: "Answer", send: "Send", progress: "Progress", result: "Result",
      somethingChanged: "Something changed", freeText: "Enter your own answer",
      mostLikely: "Most likely", needsRulingOut: "Needs ruling out", advice: "Advice",
    },
  };

  function storedLanguage() {
    try { return localStorage.getItem("haluskoderi-language"); }
    catch { return null; }
  }

  const requested = new URLSearchParams(location.search).get("lang");
  let lang = [requested, storedLanguage()].find((key) => Object.hasOwn(dictionary, key)) ?? "sk";

  function t(key, values = {}) {
    const text = dictionary[lang][key] ?? dictionary.en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (token, name) => Object.hasOwn(values, name) ? values[name] : token);
  }

  function translate(root = document) {
    for (const node of root.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
    for (const node of root.querySelectorAll("[data-i18n-placeholder]")) node.placeholder = t(node.dataset.i18nPlaceholder);
    for (const node of root.querySelectorAll("[data-i18n-label]")) node.setAttribute("aria-label", t(node.dataset.i18nLabel));
    for (const node of root.querySelectorAll("[data-language-switch] button")) node.setAttribute("aria-pressed", node.value === lang);
  }

  function setLanguage(value) {
    if (!Object.hasOwn(dictionary, value) || value === lang) return;
    lang = value;
    try { localStorage.setItem("haluskoderi-language", lang); } catch { /* The current page still updates. */ }
    const url = new URL(location.href);
    url.searchParams.set("lang", lang);
    history.replaceState(null, "", url);
    document.documentElement.lang = lang;
    translate();
    document.dispatchEvent(new CustomEvent("languagechange", { detail: { lang } }));
  }

  function mountLanguageSwitch(node) {
    node.classList.add("language-switch");
    node.setAttribute("role", "group");
    node.dataset.i18nLabel = "language";
    for (const value of ["sk", "en"]) {
      const button = document.createElement("button");
      button.type = "button";
      button.value = value;
      button.textContent = value.toUpperCase();
      button.lang = value;
      button.addEventListener("click", () => setLanguage(value));
      node.append(button);
    }
    node.setAttribute("aria-label", t("language"));
    node.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", button.value === lang));
  }

  document.documentElement.lang = lang;
  window.t = t;
  window.i18n = { t, translate, setLanguage, mountLanguageSwitch, get lang() { return lang; } };
  function initialize() {
    for (const node of document.querySelectorAll("[data-language-switch]")) mountLanguageSwitch(node);
    translate();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize, { once: true });
  else initialize();
})();
