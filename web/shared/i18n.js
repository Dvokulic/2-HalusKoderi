const i18n = (function () {
  const dictionary = {
    sk: {
      product: "Domáci lekár", language: "Jazyk",
      home: "Domov", patientPortal: "Pre pacienta", doctorPortal: "Pre lekára",
      disclaimer: "Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.",
      welcome: "Domáci lekár", landingTitle: "Od prvého príznaku k lepším otázkam.",
      landingIntro: "Opíš príznaky vlastnými slovami. Odpovedz na doplňujúce otázky a zdieľaj prehľad s lekárom.",
      patientAction: "Začať rozhovor", doctorAction: "Otvoriť správu",
      portalNavigation: "Výber portálu",
      replayDoctor: "Prehrať animáciu doktora",
      landingHook: "Čo ťa", landingHookAccent: "trápi?",
      pulseHeadline: "Poďme zistiť,", pulseHeadlineAccent: "čo ťa trápi.",
      pulseHow: "Ako to funguje", pulseDescribe: "Opíš príznaky",
      pulseAnswer: "Odpovedz na otázky", pulseShare: "Zdieľaj s lekárom",
      pulseDoctorLead: "Prehľad, na ktorý nadviaže lekár.",
      pausePulse: "Pozastaviť pulz",
      caseNavigation: "Časti správy",
      patientCardText: "Odpovedzte na otázky o príznakoch a získajte správu na zdieľanie.",
      doctorCardText: "Otvorte správu cez kód, prezrite si podklady a doplňte nález.",
      landingDoctor: "Pre ambulanciu", landingDoctorTitle: "Vysvetlenie za každým odhadom.",
      landingDoctorText: "V správe sú odpovede pacienta, možné diagnózy, ich zdroje a priestor na doplnenie nálezu.",
      workspace: "Lekárska konzola", caseTitle: "Správa o prípade", caseIntro: "Zadajte kód, ktorý vám pacient zdieľal.",
      shareCode: "Zdieľací kód", codePlaceholder: "Zadajte kód", openCase: "Otvoriť prípad",
      demoCase: "Ukážkový prípad", demoNotice: "Simulácia so syntetickými dátami. Výsledky sú ukážkové.",
      recentCases: "Naposledy otvorené", noRecentCases: "Nemáte žiadne naposledy otvorené prípady.",
      mockNotice: "Výsledok z testovacieho modelu.", demoLabel: "Ukážka", overview: "Prehľad",
      demoStandard: "Základná ukážka", demoLow: "Nízka istota a HPO", demoMild: "Mierny výsledok",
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
      confidenceHigh: "Vysoká", confidenceMedium: "Stredná", confidenceLow: "Nízka",
      lowConfidence: "Istota odhadu je nízka",
      noConfidentMatch: "Model nenašiel presvedčivú zhodu",
      provisionalMatches: "Nižšie sú najbližšie možnosti. Ďalšie otázky môžu odhad spresniť.",
      hpoSource: "Human Phenotype Ontology (HPO)", aiSummary: "Súhrn vytvorený AI",
      aiSummarySource: "Zdroj súhrnu", aiSummaryReview: "Na overenie lekárom.",
      evidence_fever: "Horúčka", evidence_cough: "Kašeľ", evidence_chest_pain: "Bolesť na hrudi", evidence_onset: "Začiatok príznakov",
      value_sudden: "Náhle", value_gradual: "Postupne", evidenceImpact: "Vplyv odpovede podľa modelu",
      register: "Vytvoriť účet", login: "Prihlásenie", logout: "Odhlásiť sa",
      age: "Vek", sex: "Pohlavie", female: "Žena", male: "Muž",
      pregnancy: "Tehotenstvo", profileUnknown: "Neznáme",
      history: "História", share: "Zdieľať s lekárom", startInterview: "Začať rozhovor",
      answer: "Odpoveď", send: "Odoslať", progress: "Priebeh", result: "Výsledok",
      somethingChanged: "Niečo sa zmenilo", freeText: "Napíšte vlastnú odpoveď",
      mostLikely: "Najpravdepodobnejšie", needsRulingOut: "Treba vylúčiť", advice: "Odporúčania",
    },
    en: {
      product: "Home Doctor", language: "Language",
      home: "Home", patientPortal: "Patient", doctorPortal: "Doctor",
      disclaimer: "Educational prototype, not a medical device. A doctor decides.",
      welcome: "Home Doctor", landingTitle: "From the first symptom to better questions.",
      landingIntro: "Answer questions about your symptoms and share a report with your doctor via a code.",
      patientAction: "Start an interview", doctorAction: "Open a report",
      portalNavigation: "Choose a portal",
      replayDoctor: "Replay the doctor's animation",
      landingHook: "What’s", landingHookAccent: "bothering you?",
      pulseHeadline: "Let’s find out", pulseHeadlineAccent: "what’s bothering you.",
      pulseHow: "How it works", pulseDescribe: "Describe your symptoms",
      pulseAnswer: "Answer questions", pulseShare: "Share with your doctor",
      pulseDoctorLead: "A report your doctor can build on.",
      pausePulse: "Pause pulse",
      caseNavigation: "Report sections",
      patientCardText: "Answer questions about symptoms and get a report you can share.",
      doctorCardText: "Open a report with a code, review the evidence and add a finding.",
      landingDoctor: "For clinicians", landingDoctorTitle: "See what led to each estimate.",
      landingDoctorText: "The report brings together patient answers, possible diagnoses, sources and a form to add findings.",
      workspace: "Clinician workspace", caseTitle: "Case report", caseIntro: "Enter the code shared by your patient.",
      shareCode: "Share code", codePlaceholder: "Enter share code", openCase: "Open case",
      demoCase: "Sample case", demoNotice: "Simulation using synthetic data. The results are for demonstration.",
      recentCases: "Recently opened", noRecentCases: "You have no recently opened cases.",
      mockNotice: "Result from the test model.", demoLabel: "Demo", overview: "Overview",
      demoStandard: "Standard example", demoLow: "Low confidence and HPO", demoMild: "Mild result",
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
      confidenceHigh: "High", confidenceMedium: "Medium", confidenceLow: "Low",
      lowConfidence: "The estimate has low confidence",
      noConfidentMatch: "The model found no strong match",
      provisionalMatches: "The closest matches are shown below. Further questions may refine the estimate.",
      hpoSource: "Human Phenotype Ontology (HPO)", aiSummary: "AI-written summary",
      aiSummarySource: "Summary source", aiSummaryReview: "For clinician review.",
      evidence_fever: "Fever", evidence_cough: "Cough", evidence_chest_pain: "Chest pain", evidence_onset: "Symptom onset",
      value_sudden: "Sudden", value_gradual: "Gradual", evidenceImpact: "Impact of the answer according to the model",
      register: "Create account", login: "Sign in", logout: "Sign out",
      age: "Age", sex: "Sex", female: "Female", male: "Male",
      pregnancy: "Pregnancy", profileUnknown: "Unknown",
      history: "History", share: "Share with my doctor", startInterview: "Start an interview",
      answer: "Answer", send: "Send", progress: "Progress", result: "Result",
      somethingChanged: "Something changed", freeText: "Enter your own answer",
      mostLikely: "Most likely", needsRulingOut: "Needs ruling out", advice: "Advice",
    },
  };

  const patientCopy = {
    sk: {
      title: "Domáci lekár", signIn: "Prihlásiť sa", register: "Vytvoriť účet",
      doctorName: "Dr. Domáci", firstName: "Meno", lastName: "Priezvisko", otherAnswer: "Iné",
      doctorThinking: "Premýšľam nad tvojou odpoveďou",
      doctorRetry: "Teraz sa mi to nepodarilo načítať. Skús to ešte raz.",
      answerRequired: "Skús mi napísať odpoveď alebo vyber jednu z možností.",
      advice: "Odporúčania",
      email: "E-mail", password: "Heslo", demoAccount: "Použi iba fiktívny účet a vymyslené údaje.",
      profileOptional: "Údaje o prípade (nepovinné)", age: "Vek", sex: "Pohlavie",
      weightKg: "Hmotnosť (kg)", pregnancyStatus: "Si tehotná?", skipProfileField: "Preskočiť",
      weightInvalid: "Zadaj hmotnosť v kilogramoch ako číslo väčšie než nula.", selfCare: "Úľava od príznakov bez liekov",
      sexUnspecified: "Neuvádzať", sexFemale: "Ženské", sexMale: "Mužské",
      openingDescription: "Opíš, čo ťa trápi.", openingRequired: "Pred začatím rozhovoru opíš svoje príznaky.",
      optionClarify: "Odpoveď sa nepodarilo priradiť. Skús ju spresniť alebo vyber Neviem.",
      answerStillOpen: "Táto otázka zostáva otvorená. Skús odpoveď spresniť alebo použi možnosť nižšie.",
      retryResult: "Načítať výsledok znova",
      optionListHint: "Ak uvádzaš viac možností, oddeľ ich čiarkou.",
      optionRangeHint: "Zadaj celé číslo od {min} do {max}.",
      disclaimer: "Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.",
      newCase: "Začať rozhovor", history: "História",
      patientDetailsTitle: "Tvoje údaje", createPatientProfile: "Vytvorenie profilu", selectSex: "Vyber pohlavie",
      symptomsTitle: "Čo ťa trápi?", editPatientDetails: "Upraviť údaje",
      logout: "Odhlásiť sa", noHistory: "Zatiaľ nemáš žiadne rozhovory.",
      accountProfile: "Profil", closeProfile: "Zavrieť profil",
      openCase: "Otvoriť", back: "Späť", answered: "Zodpovedané otázky", noAnswer: "Neviem",
      yes: "Áno", no: "Nie", answer: "Odoslať odpoveď", freeText: "Odpovedať vlastnými slovami",
      result: "Výsledok rozhovoru", nextStep: "Odporúčaný ďalší krok", mock: "Skúšobný režim: ukážkový výsledok pre vymyslený prípad.",
      confidence: "Istota modelu", confidenceHigh: "Vysoká", confidenceMedium: "Stredná", confidenceLow: "Nízka",
      noConfidentMatch: "Model nenašiel presvedčivú zhodu.", refineResult: "Otázky na spresnenie výsledku",
      triage_home: "Domáca starostlivosť", triage_doctor: "Kontaktovať lekára",
      triage_emergency: "Pohotovosť", triage_112: "Volajte 112",
      likely: "Najpravdepodobnejšia možnosť", ruleOut: "Možnosti na vylúčenie", source: "Zdroj",
      why: "Prečo?", checkBack: "Ozvi sa do {days} dní alebo hneď, ak sa stav zmení.",
      changed: "Niečo sa zmenilo", describeChange: "Čo sa zmenilo?", share: "Zdieľať s lekárom",
      shareCode: "Kód pre lekára", shareLink: "Otvoriť správu pre lekára", doctorFindings: "Nálezy od lekára",
      shareExpires: "Platí do {date}", stopSharing: "Ukončiť zdieľanie",
      save: "Uložiť", loading: "Načítava sa…",
      error: "Akciu sa nepodarilo dokončiť. Skús znova.", credentials: "Skontroluj e-mail a heslo.",
      invalidEmail: "Zadaj platnú e-mailovú adresu.", passwordTooShort: "Heslo musí mať aspoň 8 znakov.",
      duplicate: "Tento e-mail sa už používa.", role: "Tento účet nemá prístup k pacientskemu portálu.",
      unauthorized: "Prihlás sa znova.", date: "Aktualizované", incomplete: "Rozpracovaný rozhovor",
      more: "Ďalšie možnosti", missingSource: "Pre túto položku nie je dostupný zdroj.",
    },
    en: {
      title: "Home Doctor", signIn: "Sign in", register: "Create an account",
      doctorName: "Dr. Domáci", firstName: "First name", lastName: "Last name", otherAnswer: "Other",
      doctorThinking: "I’m thinking about your answer",
      doctorRetry: "I couldn’t load that just now. Please try again.",
      answerRequired: "Write me an answer or choose one of the options.",
      advice: "Advice",
      email: "Email", password: "Password", demoAccount: "Use a fictional account and made-up information only.",
      profileOptional: "Case details (optional)", age: "Age", sex: "Sex",
      weightKg: "Weight (kg)", pregnancyStatus: "Are you pregnant?", skipProfileField: "Skip",
      weightInvalid: "Enter a weight in kilograms greater than zero.", selfCare: "Non-drug symptom relief",
      sexUnspecified: "Prefer not to say", sexFemale: "Female", sexMale: "Male",
      openingDescription: "Describe what you are experiencing.", openingRequired: "Describe your symptoms before starting the interview.",
      optionClarify: "We couldn't match that answer. Try being more specific or select I don’t know.",
      answerStillOpen: "This question is still open. Try a more specific answer or use an option below.",
      retryResult: "Load the result again",
      optionListHint: "Separate multiple answers with commas.",
      optionRangeHint: "Enter a whole number from {min} to {max}.",
      disclaimer: "Educational prototype, not a medical device. A doctor decides.",
      newCase: "Start an interview", history: "History",
      patientDetailsTitle: "Your details", createPatientProfile: "Create your profile", selectSex: "Select sex",
      symptomsTitle: "What brings you in?", editPatientDetails: "Edit details",
      logout: "Sign out", noHistory: "You have no interviews yet.",
      accountProfile: "Profile", closeProfile: "Close profile",
      openCase: "Open", back: "Back", answered: "Questions answered", noAnswer: "I don’t know",
      yes: "Yes", no: "No", answer: "Submit answer", freeText: "Answer in your own words",
      result: "Interview result", nextStep: "Suggested next step", mock: "Demo mode: an example result for a fictional case.",
      confidence: "Model confidence", confidenceHigh: "High", confidenceMedium: "Medium", confidenceLow: "Low",
      noConfidentMatch: "The model found no strong match.", refineResult: "Questions that could refine this result",
      triage_home: "Home care", triage_doctor: "Contact a doctor",
      triage_emergency: "Emergency department", triage_112: "Call 112",
      likely: "Most likely possibility", ruleOut: "Possibilities to rule out", source: "Source",
      why: "Why?", checkBack: "Check back within {days} days or immediately if anything changes.",
      changed: "Something changed", describeChange: "What changed?", share: "Share with my doctor",
      shareCode: "Code for your doctor", shareLink: "Open the clinician report", doctorFindings: "Clinician findings",
      shareExpires: "Expires at {date}", stopSharing: "Stop sharing",
      save: "Save", loading: "Loading…",
      error: "Could not complete the action. Try again.", credentials: "Check your email and password.",
      invalidEmail: "Enter a valid email address.", passwordTooShort: "Use a password with at least 8 characters.",
      duplicate: "That email is already registered.", role: "This account cannot access the patient portal.",
      unauthorized: "Please sign in again.", date: "Updated", incomplete: "Interview in progress",
      more: "Other possibilities", missingSource: "No source is available for this item.",
    },
  };

  for (const [language, strings] of Object.entries(patientCopy)) {
    for (const [key, value] of Object.entries(strings)) dictionary[language]["patient." + key] = value;
  }

  function storedLanguage() {
    try { return localStorage.getItem("haluskoderi-language"); }
    catch { return null; }
  }

  const requested = new URLSearchParams(location.search).get("lang");
  let lang = [requested, storedLanguage()].find((key) => Object.hasOwn(dictionary, key)) ?? "sk";

  function t(key, languageOrValues = {}, explicitValues = {}) {
    const selected = typeof languageOrValues === "string" && Object.hasOwn(dictionary, languageOrValues)
      ? languageOrValues : lang;
    const values = typeof languageOrValues === "string" ? explicitValues : languageOrValues;
    const text = dictionary[selected][key] ?? dictionary.en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (token, name) => Object.hasOwn(values, name) ? values[name] : token);
  }

  function translate(root = document) {
    for (const node of root.querySelectorAll("[data-i18n]")) node.textContent = t(node.dataset.i18n);
    for (const node of root.querySelectorAll("[data-i18n-placeholder]")) node.placeholder = t(node.dataset.i18nPlaceholder);
    for (const node of root.querySelectorAll("[data-i18n-label]")) node.setAttribute("aria-label", t(node.dataset.i18nLabel));
    for (const link of root.querySelectorAll("a[data-i18n-link]")) {
      const url = new URL(link.href);
      url.searchParams.set("lang", lang);
      link.href = url;
    }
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
  function initialize() {
    for (const node of document.querySelectorAll("[data-language-switch]")) mountLanguageSwitch(node);
    translate();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize, { once: true });
  else initialize();
  return { t, translate, setLanguage, mountLanguageSwitch, get lang() { return lang; } };
})();

export const { t, translate, setLanguage, mountLanguageSwitch } = i18n;
export default i18n;
