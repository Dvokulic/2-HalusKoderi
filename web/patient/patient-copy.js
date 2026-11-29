// The preview works independently while the shared dictionary is being prepared.
const local = {
  sk: {
    title: "Domáci lekár", signIn: "Prihlásiť sa", register: "Vytvoriť účet",
    doctorName: "Dr. Domáci", firstName: "Meno", lastName: "Priezvisko", otherAnswer: "Iné",
    doctorThinking: "Premýšľam nad tvojou odpoveďou",
    doctorRetry: "Teraz sa mi to nepodarilo načítať. Skús to ešte raz.",
    answerRequired: "Skús mi napísať odpoveď alebo vyber jednu z možností.",
    email: "E-mail", password: "Heslo", demoAccount: "Použi iba fiktívny účet a vymyslené údaje.",
    disclaimer: "Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.",
    newCase: "Začať rozhovor", history: "História",
    patientDetailsTitle: "Tvoje údaje", createPatientProfile: "Vytvorenie profilu", selectSex: "Vyber pohlavie",
    symptomsTitle: "Čo ťa trápi?", editPatientDetails: "Upraviť údaje",
    profileOptional: "Údaje o prípade (nepovinné)", age: "Vek", sex: "Pohlavie",
    sexUnspecified: "Neuvádzať", sexFemale: "Ženské", sexMale: "Mužské",
    weightKg: "Hmotnosť (kg)", pregnancyStatus: "Si tehotná?", skipProfileField: "Preskočiť",
    weightInvalid: "Zadaj hmotnosť v kilogramoch ako číslo väčšie než nula.", selfCare: "Úľava od príznakov bez liekov",
    openingDescription: "Opíš, čo ťa trápi.", openingRequired: "Pred začatím rozhovoru opíš svoje príznaky.",
    logout: "Odhlásiť sa", noHistory: "Zatiaľ nemáš žiadne rozhovory.",
    accountProfile: "Profil", closeProfile: "Zavrieť profil",
    openCase: "Otvoriť", back: "Späť", answered: "Zodpovedané otázky", noAnswer: "Neviem",
    yes: "Áno", no: "Nie", answer: "Odoslať odpoveď", freeText: "Odpovedať vlastnými slovami",
    optionClarify: "Odpoveď sa nepodarilo priradiť. Skús ju spresniť alebo vyber Neviem.",
    answerStillOpen: "Táto otázka zostáva otvorená. Skús odpoveď spresniť alebo použi možnosť nižšie.",
    retryResult: "Načítať výsledok znova",
    optionListHint: "Ak uvádzaš viac možností, oddeľ ich čiarkou.",
    optionRangeHint: "Zadaj celé číslo od {min} do {max}.",
    result: "Výsledok rozhovoru", nextStep: "Odporúčaný ďalší krok", mock: "Skúšobný režim: ukážkový výsledok pre vymyslený prípad.",
    confidence: "Istota modelu", confidenceHigh: "Vysoká", confidenceMedium: "Stredná", confidenceLow: "Nízka",
    noConfidentMatch: "Model nenašiel presvedčivú zhodu.", refineResult: "Otázky na spresnenie výsledku",
    triage_home: "Domáca starostlivosť", triage_doctor: "Kontaktovať lekára",
    triage_emergency: "Pohotovosť", triage_112: "Volajte 112",
    likely: "Najpravdepodobnejšia možnosť", ruleOut: "Možnosti na vylúčenie", source: "Zdroj",
    advice: "Odporúčania",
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
    email: "Email", password: "Password", demoAccount: "Use a fictional account and made-up information only.",
    disclaimer: "Educational prototype, not a medical device. A doctor decides.",
    newCase: "Start an interview", history: "History",
    patientDetailsTitle: "Your details", createPatientProfile: "Create your profile", selectSex: "Select sex",
    symptomsTitle: "What brings you in?", editPatientDetails: "Edit details",
    profileOptional: "Case details (optional)", age: "Age", sex: "Sex",
    sexUnspecified: "Prefer not to say", sexFemale: "Female", sexMale: "Male",
    weightKg: "Weight (kg)", pregnancyStatus: "Are you pregnant?", skipProfileField: "Skip",
    weightInvalid: "Enter a weight in kilograms greater than zero.", selfCare: "Non-drug symptom relief",
    openingDescription: "Describe what you are experiencing.", openingRequired: "Describe your symptoms before starting the interview.",
    logout: "Sign out", noHistory: "You have no interviews yet.",
    accountProfile: "Profile", closeProfile: "Close profile",
    openCase: "Open", back: "Back", answered: "Questions answered", noAnswer: "I don’t know",
    yes: "Yes", no: "No", answer: "Submit answer", freeText: "Answer in your own words",
    optionClarify: "We couldn't match that answer. Try being more specific or select I don’t know.",
    answerStillOpen: "This question is still open. Try a more specific answer or use an option below.",
    retryResult: "Load the result again",
    optionListHint: "Separate multiple answers with commas.",
    optionRangeHint: "Enter a whole number from {min} to {max}.",
    result: "Interview result", nextStep: "Suggested next step", mock: "Demo mode: an example result for a fictional case.",
    confidence: "Model confidence", confidenceHigh: "High", confidenceMedium: "Medium", confidenceLow: "Low",
    noConfidentMatch: "The model found no strong match.", refineResult: "Questions that could refine this result",
    triage_home: "Home care", triage_doctor: "Contact a doctor",
    triage_emergency: "Emergency department", triage_112: "Call 112",
    likely: "Most likely possibility", ruleOut: "Possibilities to rule out", source: "Source",
    advice: "Advice",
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

export async function loadSharedCopy() {
  try {
    return await import("/shared/i18n.js");
  } catch {
    return null;
  }
}

export function translate(shared, lang, key, values = {}) {
  const sharedKey = `patient.${key}`;
  const text = shared?.t?.(sharedKey, lang);
  const message = typeof text === "string" && text !== sharedKey && text
    ? text : local[lang][key];
  return message.replace(/\{(\w+)\}/g, (placeholder, name) => values[name] ?? placeholder);
}
