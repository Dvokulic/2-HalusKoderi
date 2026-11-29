"""Non-prescription (OTC) symptom-relief references for a few common diseases (Patrik, role data).

Minimal, user-approved first step of ziadosti/0342 (clinician treatment references) and 0353 (treatment
evidence). Only symptom relief with 4 active substances (INN) for 7 respiratory conditions. Prescription
treatments are NOT included yet (planned). No doses anywhere: dosing is always "as directed on the leaflet".

Writes data/curated/otc_refs.json:
{
  "_meta": {"scope", "sources_checked", "sukl_snapshot": {"file", "date", "url", "dispensing_codes"},
            "disclaimer_en", "disclaimer_sk", "not_covered_en", "not_covered_sk", "refresh"},
  "substances": {
    "<inn id>": {
      "inn", "atc", "name_en", "name_sk",            # INN-based names only, never brand names
      "use_en", "use_sk",                            # own short summary of what it relieves
      "dosing_en", "dosing_sk",                      # always "as directed on the leaflet", never numbers
      "for_whom_en", "for_whom_sk", "for_whom_source_url",
      "not_for": [{"en", "sk", "source_url"}],       # who must not use it / must ask a doctor or pharmacist first
      "cautions": [{"en", "sk", "source_url"}],      # 1-3 general cautions
      "side_effects": {"common": [{"en", "sk"}], "stop_and_seek_help": [{"en", "sk"}], "source_url"},
      "source_url",                                  # main patient-information page (NHS / MedlinePlus)
      "dispensing": "non_prescription", "dispensing_raw": "F",
      "dispensing_note_en", "dispensing_note_sk",    # "available without prescription in at least one package"
      "leaflet_url", "leaflet_note_en", "leaflet_note_sk",
      "registry": {"sukl_code", "name", "package", "atc", "dispensing_raw",
                   "f_packages", "r_packages", "other_packages", "lookup_url"},   # verification only, not for display
      "sk_reviewed": false
    }
  },
  "conditions": {
    "<disease id from data/model/diseases.json>": {
      "substances": [inn ids], "substance_sources": {inn id: url that links this relief to the condition},
      "purpose_en", "purpose_sk", "non_drug": [{"en", "sk", "source_url"}], "source_url"
    }
  }
}

The `registry` sub-object holds the exact ŠÚKL package (brand names live only there). The ŠÚKL dispensing code
("Výdaj", meanings from vydaje.xls in the same ZIP): R = prescription, F = not bound to a prescription,
Rx = prescription with restricted prescribing, Rb = special form with a blue stripe, -- = unknown.
Dispensing depends on the package, so f_packages / r_packages count all packages with the same ATC code.

Refresh (monthly): download https://www.sukl.sk/verejne/Zoznam_liekov/zoznam_liekov_aktualny.zip, unzip, then
  python scripts/data_otc_refs.py --xlsx <path>/zoznam_liekov.xlsx --date YYYY-MM-DD
Requires openpyxl (only for this refresh; the game reads the JSON). The script fails loudly if a chosen package
is missing, changed ATC or is no longer "F". Only the chosen packages and counts are written (no full register).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "curated" / "otc_refs.json"
SUKL_ZIP = "https://www.sukl.sk/verejne/Zoznam_liekov/zoznam_liekov_aktualny.zip"
SUKL_LOOKUP = ("https://www.sukl.sk/pre-verejnost-pacientov-a-media/sluzby-pre-verejnost/"
               "vyhladavanie-liekov-a-zdravotnickych-pomocok")
SOURCES_CHECKED = "2026-11-29"
PRESCRIPTION_CODES = {"R", "Rx", "Rb"}

NHS = "https://www.nhs.uk/medicines/"
ML = "https://medlineplus.gov/"
PARA = NHS + "paracetamol-for-adults/"
IBU = NHS + "ibuprofen-for-adults/"
DECONG = NHS + "decongestants/"
OXY = ML + "druginfo/meds/a608026.html"
CET = NHS + "cetirizine/"
CET_ABOUT = CET + "about-cetirizine/"
CET_WHO = CET + "who-can-and-cannot-take-cetirizine/"
CET_SIDE = CET + "side-effects-of-cetirizine/"
CET_PREG = CET + "pregnancy-breastfeeding-and-fertility-while-taking-cetirizine/"

DOSING_EN = "Dose as directed on the leaflet."
DOSING_SK = "Dávkovanie podľa príbalového letáka."
LEAFLET_NOTE_EN = ("The official leaflet of this package could not be linked automatically (the ŠÚKL product page "
                   "refuses automated requests). Read the leaflet in the box or look the package up in the ŠÚKL register.")
LEAFLET_NOTE_SK = ("Oficiálny príbalový leták tohto balenia sa nepodarilo automaticky prelinkovať (stránka lieku na "
                   "ŠÚKL odmieta automatické požiadavky). Prečítajte si leták v balení alebo vyhľadajte balenie v registri ŠÚKL.")


def _c(en: str, sk: str, url: str | None = None) -> dict:
    return {"en": en, "sk": sk, **({"source_url": url} if url else {})}


# Chosen reference package per substance: exact ŠÚKL code, checked against the register on every refresh.
CHOSEN = {"paracetamol": "4899C", "ibuprofen": "48225", "oxymetazoline": "45418", "cetirizine": "92357"}

# Own short summaries written from the linked pages (checked 2026-11-29), no copied text, no doses.
SUBSTANCES = {
    "paracetamol": {
        "inn": "paracetamol", "atc": "N02BE01", "name_en": "Paracetamol", "name_sk": "Paracetamol",
        "use_en": "Painkiller that lowers fever and eases aches, headache and sore throat in colds and flu.",
        "use_sk": "Liek proti bolesti, ktorý znižuje horúčku a zmierňuje bolesti, bolesť hlavy a hrdla pri prechladnutí a chrípke.",
        "for_whom_en": "Most adults (the source covers adults aged 18 and over). Children need child products; the leaflet and a pharmacist say which.",
        "for_whom_sk": "Väčšina dospelých (zdroj sa týka dospelých od 18 rokov). Deti potrebujú detské lieky; ktoré, uvádza leták a poradí lekárnik.",
        "for_whom_source_url": PARA,
        "not_for": [
            _c("Had an allergic reaction to paracetamol before: do not use.",
               "Alergická reakcia na paracetamol v minulosti: nepoužívať.", PARA),
            _c("Liver or kidney disease, alcohol dependence or binge drinking: ask a doctor or pharmacist first.",
               "Ochorenie pečene alebo obličiek, závislosť od alkoholu alebo nárazové pitie: najprv sa poraďte s lekárom alebo lekárnikom.", PARA),
            _c("Taking blood thinners such as warfarin, anti-sickness medicines or the antibiotic flucloxacillin: ask a pharmacist first.",
               "Užívanie liekov na riedenie krvi (napr. warfarín), liekov proti vracaniu alebo antibiotika flukloxacilín: najprv sa poraďte s lekárnikom.", PARA),
        ],
        "cautions": [
            _c("Do not combine with other products that contain paracetamol, such as cold and flu remedies; too much can damage the liver.",
               "Nekombinujte s inými liekmi s paracetamolom, napr. liekmi na prechladnutie a chrípku; predávkovanie môže poškodiť pečeň.", PARA),
            _c("If you took more than the leaflet allows, get medical advice even if you feel well.",
               "Ak ste užili viac, ako dovoľuje leták, vyhľadajte lekársku pomoc aj vtedy, keď sa cítite dobre.", PARA),
            _c("Do not use it for more than a few days without a doctor's advice (the source says 3 days).",
               "Bez porady s lekárom ho neužívajte dlhšie ako niekoľko dní (zdroj uvádza 3 dni).", PARA),
        ],
        "side_effects": {
            "common": [_c("Side effects are very rare when it is taken as directed.",
                          "Pri užívaní podľa letáka sú vedľajšie účinky veľmi zriedkavé.")],
            "stop_and_seek_help": [
                _c("Allergic reaction: swollen throat or tongue, itchy raised rash, difficulty breathing.",
                   "Alergická reakcia: opuch hrdla alebo jazyka, svrbivá vyvýšená vyrážka, ťažkosti s dýchaním."),
                _c("Liver problems: nausea, yellow skin or yellow whites of the eyes.",
                   "Problémy s pečeňou: nevoľnosť, žltá koža alebo žlté bielka očí."),
                _c("Blood problems: bruising easily or nosebleeds.",
                   "Problémy s krvou: ľahká tvorba modrín alebo krvácanie z nosa."),
            ],
            "source_url": PARA,
        },
        "source_url": PARA,
    },
    "ibuprofen": {
        "inn": "ibuprofen", "atc": "M01AE01", "name_en": "Ibuprofen", "name_sk": "Ibuprofén",
        "use_en": "Anti-inflammatory painkiller (NSAID) that eases pain and lowers fever.",
        "use_sk": "Protizápalový liek proti bolesti (NSAID), ktorý zmierňuje bolesť a znižuje horúčku.",
        "for_whom_en": "Most adults (the source covers adults aged 18 and over). Children need child products; the leaflet and a pharmacist say which. If paracetamol is suitable, the source suggests trying it first.",
        "for_whom_sk": "Väčšina dospelých (zdroj sa týka dospelých od 18 rokov). Deti potrebujú detské lieky; ktoré, uvádza leták a poradí lekárnik. Ak je vhodný paracetamol, zdroj odporúča skúsiť najprv ten.",
        "for_whom_source_url": IBU,
        "not_for": [
            _c("Allergic reaction to ibuprofen, aspirin or another NSAID before: do not use.",
               "Alergická reakcia na ibuprofén, aspirín alebo iné NSAID v minulosti: nepoužívať.", IBU),
            _c("Stomach ulcer now or in the past, blood clotting problems, or a past stroke: ask a doctor first.",
               "Žalúdočný vred teraz alebo v minulosti, poruchy zrážania krvi alebo prekonaná mozgová príhoda: najprv sa poraďte s lekárom.", IBU),
            _c("Heart, liver or kidney disease, asthma or allergies, or chickenpox: ask a doctor or pharmacist first.",
               "Ochorenie srdca, pečene alebo obličiek, astma alebo alergie, alebo ovčie kiahne: najprv sa poraďte s lekárom alebo lekárnikom.", IBU),
            _c("Pregnancy or trying to get pregnant: avoid unless a doctor or pharmacist advises it; breastfeeding: ask first.",
               "Tehotenstvo alebo snaha otehotnieť: nepoužívať, ak to neodporučí lekár alebo lekárnik; dojčenie: najprv sa poraďte.", IBU),
            _c("Taking blood thinners, steroids, antidepressants or blood pressure medicines: ask a pharmacist first.",
               "Užívanie liekov na riedenie krvi, steroidov, antidepresív alebo liekov na tlak: najprv sa poraďte s lekárnikom.", IBU),
        ],
        "cautions": [
            _c("Use the smallest amount for the shortest time; do not combine with other NSAIDs such as aspirin or naproxen.",
               "Užívajte čo najmenej a čo najkratšie; nekombinujte s inými NSAID, napr. aspirínom alebo naproxénom.", IBU),
            _c("Stomach ulcer or bleeding history, kidney disease or pregnancy: ask a doctor or pharmacist before using it.",
               "Vred alebo krvácanie zo žalúdka v minulosti, ochorenie obličiek alebo tehotenstvo: pred použitím sa poraďte s lekárom alebo lekárnikom.", IBU),
            _c("See a doctor if the pain gets worse or does not go away.",
               "Ak sa bolesť zhoršuje alebo neustupuje, choďte k lekárovi.", IBU),
        ],
        "side_effects": {
            "common": [
                _c("Indigestion or stomach ache", "Tráviace ťažkosti alebo bolesť brucha"),
                _c("Nausea or vomiting", "Nevoľnosť alebo vracanie"),
                _c("Headache or dizziness", "Bolesť hlavy alebo závrat"),
                _c("Rash", "Vyrážka"),
                _c("Diarrhoea or constipation", "Hnačka alebo zápcha"),
            ],
            "stop_and_seek_help": [
                _c("Signs of stomach bleeding or ulcer: tummy pain, vomiting blood, black tar-like stool, pale skin, breathlessness.",
                   "Známky krvácania alebo vredu žalúdka: bolesť brucha, vracanie krvi, čierna dechtovitá stolica, bledosť, dýchavica."),
                _c("Allergic reaction: swollen throat or tongue, itchy raised rash, difficulty breathing.",
                   "Alergická reakcia: opuch hrdla alebo jazyka, svrbivá vyvýšená vyrážka, ťažkosti s dýchaním."),
                _c("Kidney problems: blood in urine, swollen ankles, feet or hands, breathlessness.",
                   "Problémy s obličkami: krv v moči, opuch členkov, chodidiel alebo rúk, dýchavica."),
            ],
            "source_url": IBU,
        },
        "source_url": IBU,
    },
    "oxymetazoline": {
        "inn": "oxymetazoline", "atc": "R01AA05", "name_en": "Oxymetazoline (nasal spray)",
        "name_sk": "Oxymetazolín (nosový sprej)",
        "use_en": "Decongestant nasal spray that shrinks swelling in the nose and eases a blocked nose and sinus pressure.",
        "use_sk": "Nosový sprej proti opuchu sliznice, ktorý uvoľňuje upchatý nos a tlak v prinosových dutinách.",
        "for_whom_en": "Adults and children aged 6 and over; children aged 6 to 12 only with adult supervision, under 6 only if a doctor recommends it.",
        "for_whom_sk": "Dospelí a deti od 6 rokov; deti od 6 do 12 rokov len pod dohľadom dospelého, deti do 6 rokov len na odporúčanie lekára.",
        "for_whom_source_url": OXY,
        "not_for": [
            _c("Pregnancy: do not use decongestants; a doctor or pharmacist can suggest something else. Breastfeeding: ask first.",
               "Tehotenstvo: dekongestíva nepoužívať, lekár alebo lekárnik odporučí inú možnosť. Dojčenie: najprv sa poraďte.", DECONG),
            _c("High blood pressure, heart disease, diabetes, glaucoma, thyroid problems or an enlarged prostate: ask a doctor or pharmacist first.",
               "Vysoký krvný tlak, ochorenie srdca, cukrovka, glaukóm, ochorenie štítnej žľazy alebo zväčšená prostata: najprv sa poraďte s lekárom alebo lekárnikom.", DECONG),
            _c("Taking or recently stopped MAO-inhibitor antidepressants, or taking any other medicines: tell a doctor or pharmacist first.",
               "Užívanie (aj nedávno ukončené) antidepresív typu inhibítorov MAO alebo iných liekov: najprv to povedzte lekárovi alebo lekárnikovi.", OXY),
        ],
        "cautions": [
            _c("Use only for a few days (the source says no longer than 3 days); longer use can make the blocked nose worse.",
               "Používajte len niekoľko dní (zdroj uvádza najviac 3 dni); dlhšie používanie môže upchatý nos zhoršiť.", OXY),
            _c("Do not use more than one decongestant at a time; many cold medicines already contain one.",
               "Nepoužívajte naraz viac ako jedno dekongestívum; mnohé lieky na prechladnutie ho už obsahujú.", DECONG),
            _c("If symptoms do not improve after a few days, stop and see a doctor.",
               "Ak sa príznaky po niekoľkých dňoch nezlepšia, prestaňte a choďte k lekárovi.", OXY),
        ],
        "side_effects": {
            "common": [
                _c("Burning, stinging or dryness in the nose", "Pálenie, štípanie alebo suchosť v nose"),
                _c("Sneezing or more nasal discharge", "Kýchanie alebo viac výtoku z nosa"),
                _c("Headache, dizziness or nausea", "Bolesť hlavy, závrat alebo nevoľnosť"),
                _c("Nervousness or trouble sleeping", "Nervozita alebo problémy so spánkom"),
            ],
            "stop_and_seek_help": [
                _c("Fast or slow heartbeat: call a doctor straight away.",
                   "Rýchly alebo pomalý tlkot srdca: hneď volajte lekára."),
            ],
            "source_url": OXY,
        },
        "source_url": OXY,
    },
    "cetirizine": {
        "inn": "cetirizine", "atc": "R06AE07", "name_en": "Cetirizine", "name_sk": "Cetirizín",
        "use_en": "Antihistamine that eases hay fever symptoms such as sneezing, a runny or itchy nose and itchy eyes.",
        "use_sk": "Antihistaminikum, ktoré zmierňuje príznaky sennej nádchy, napr. kýchanie, výtok alebo svrbenie nosa a svrbenie očí.",
        "for_whom_en": "Most adults. Children aged 6 and over can use tablets or liquid bought from pharmacies; younger children only liquid, aged 1 only on a doctor's prescription.",
        "for_whom_sk": "Väčšina dospelých. Deti od 6 rokov môžu užívať tablety alebo sirup z lekárne; mladšie deti len sirup, v 1 roku len na predpis lekára.",
        "for_whom_source_url": CET_WHO,
        "not_for": [
            _c("Allergic reaction to cetirizine or another medicine before, or allergy to food additives: tell a doctor or pharmacist first.",
               "Alergická reakcia na cetirizín alebo iný liek v minulosti, alebo alergia na potravinové prídavné látky: najprv to povedzte lekárovi alebo lekárnikovi.", CET_WHO),
            _c("Kidney failure, epilepsy or risk of seizures, or difficulty passing urine: ask a doctor first.",
               "Zlyhanie obličiek, epilepsia alebo riziko kŕčov, alebo ťažkosti s močením: najprv sa poraďte s lekárom.", CET_WHO),
            _c("Pregnant, trying to get pregnant or breastfeeding: tell your doctor first.",
               "Tehotenstvo, snaha otehotnieť alebo dojčenie: najprv to povedzte lekárovi.", CET_PREG),
            _c("Planned allergy test: it can affect the result, so you may need to stop it beforehand.",
               "Plánovaný alergologický test: môže ovplyvniť výsledok, preto ho možno bude treba vopred vysadiť.", CET_WHO),
        ],
        "cautions": [
            _c("It can make some people sleepy; do not drive or cycle if it does.",
               "U niektorých ľudí spôsobuje ospalosť; vtedy nešoférujte ani nebicyklujte.", CET_ABOUT),
            _c("Planned allergy test: tell the doctor, because it can affect the result.",
               "Plánovaný alergologický test: povedzte to lekárovi, lebo môže ovplyvniť výsledok.", CET_WHO),
        ],
        "side_effects": {
            "common": [
                _c("Feeling sleepy or tired", "Ospalosť alebo únava"),
                _c("Headache", "Bolesť hlavy"),
                _c("Dry mouth", "Sucho v ústach"),
                _c("Nausea or dizziness", "Nevoľnosť alebo závrat"),
                _c("Diarrhoea or sore throat", "Hnačka alebo bolesť hrdla"),
            ],
            "stop_and_seek_help": [
                _c("Bruising more easily or bleeding that takes longer to stop: call a doctor straight away.",
                   "Ľahšia tvorba modrín alebo krvácanie, ktoré sa dlhšie zastavuje: hneď volajte lekára."),
                _c("Swollen lips, mouth, tongue or throat, or struggling to breathe or swallow: call 112 now.",
                   "Opuch pier, úst, jazyka alebo hrdla, alebo ťažkosti s dýchaním či prehĺtaním: hneď volajte 112."),
            ],
            "source_url": CET_SIDE,
        },
        "source_url": CET,
    },
}

SALINE = _c("Saline nose drops, spray or rinse (salt water, not a medicine) can ease a blocked nose.",
            "Fyziologický roztok do nosa (kvapky, sprej alebo výplach, nie liek) môže uvoľniť upchatý nos.")

CONDITIONS = {
    "influenza": {
        "substances": ["paracetamol", "ibuprofen"],
        "substance_sources": {"paracetamol": "https://www.nhs.uk/conditions/flu/", "ibuprofen": "https://www.nhs.uk/conditions/flu/"},
        "purpose_en": "Symptom relief only: fever, aches and pains.",
        "purpose_sk": "Len úľava od príznakov: horúčka, bolesti tela.",
        "non_drug": [],
        "source_url": "https://www.nhs.uk/conditions/flu/",
    },
    "urti": {
        "substances": ["paracetamol", "ibuprofen", "oxymetazoline"],
        "substance_sources": {"paracetamol": ML + "commoncold.html", "ibuprofen": ML + "commoncold.html", "oxymetazoline": DECONG},
        "purpose_en": "Symptom relief only: fever, aches, sore throat and a blocked nose.",
        "purpose_sk": "Len úľava od príznakov: horúčka, bolesti, bolesť hrdla a upchatý nos.",
        "non_drug": [{**SALINE, "source_url": ML + "commoncold.html"}],
        "source_url": ML + "commoncold.html",
    },
    "viral_pharyngitis": {
        "substances": ["paracetamol", "ibuprofen"],
        "substance_sources": {"paracetamol": ML + "sorethroat.html", "ibuprofen": ML + "sorethroat.html"},
        "purpose_en": "Symptom relief only: sore throat pain and fever.",
        "purpose_sk": "Len úľava od príznakov: bolesť hrdla a horúčka.",
        "non_drug": [],
        "source_url": ML + "sorethroat.html",
    },
    "acute_rhinosinusitis": {
        "substances": ["paracetamol", "ibuprofen", "oxymetazoline"],
        "substance_sources": {"paracetamol": ML + "sinusitis.html", "ibuprofen": ML + "sinusitis.html", "oxymetazoline": ML + "sinusitis.html"},
        "purpose_en": "Symptom relief only: facial pain, fever and a blocked nose.",
        "purpose_sk": "Len úľava od príznakov: bolesť tváre, horúčka a upchatý nos.",
        "non_drug": [{**SALINE, "source_url": ML + "sinusitis.html"}],
        "source_url": ML + "sinusitis.html",
    },
    "allergic_sinusitis": {
        "substances": ["cetirizine"],
        "substance_sources": {"cetirizine": CET_ABOUT},
        "purpose_en": "Symptom relief only: sneezing, runny or itchy nose and itchy eyes from hay fever.",
        "purpose_sk": "Len úľava od príznakov: kýchanie, výtok alebo svrbenie nosa a svrbenie očí pri sennej nádche.",
        "non_drug": [{**SALINE, "source_url": ML + "hayfever.html"}],
        "source_url": ML + "hayfever.html",
    },
    "bronchitis": {
        "substances": ["paracetamol"],
        "substance_sources": {"paracetamol": ML + "acutebronchitis.html"},
        "purpose_en": "Symptom relief only: fever.",
        "purpose_sk": "Len úľava od príznakov: horúčka.",
        "non_drug": [],
        "source_url": ML + "acutebronchitis.html",
    },
    "acute_laryngitis": {
        "substances": ["paracetamol", "ibuprofen"],
        "substance_sources": {"paracetamol": ML + "ency/article/001385.htm", "ibuprofen": ML + "ency/article/001385.htm"},
        "purpose_en": "Symptom relief only: pain from the accompanying cold.",
        "purpose_sk": "Len úľava od príznakov: bolesť pri sprievodnom prechladnutí.",
        "non_drug": [],
        "source_url": ML + "ency/article/001385.htm",
    },
}

META = {
    "scope": ("Non-prescription symptom relief (4 active substances, INN) for 7 common respiratory conditions. "
              "Minimal first step of ziadosti/0342 and 0353."),
    "sources_checked": SOURCES_CHECKED,
    "disclaimer_en": ("Symptom relief only, not a cure. Educational prototype, not a medical device. A doctor or "
                      "pharmacist decides whether a medicine suits you. Read the leaflet before use. "
                      "Urgent symptoms (trouble breathing, chest pain, confusion): call 112."),
    "disclaimer_sk": ("Len úľava od príznakov, nie liečba príčiny. Edukačný prototyp, nie zdravotnícka pomôcka. "
                      "O vhodnosti lieku rozhoduje lekár alebo lekárnik. Pred použitím si prečítajte príbalový leták. "
                      "Pri urgentných príznakoch (ťažké dýchanie, bolesť na hrudi, zmätenosť) volajte 112."),
    "not_covered_en": "Prescription treatments are not included yet (planned).",
    "not_covered_sk": "Lieky na predpis zatiaľ nie sú zahrnuté (plánované).",
}


def read_register(xlsx: Path) -> list[dict]:
    try:
        import openpyxl
    except ImportError:
        sys.exit("openpyxl is needed for the refresh: pip install openpyxl")
    ws = openpyxl.load_workbook(xlsx, read_only=True).worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else "" for h in next(rows)]
    for col in ("ŠÚKL kód", "Názov", "Doplnok", "ATC kód", "Výdaj"):
        if col not in header:
            sys.exit(f"Register format changed: column {col!r} missing")
    return [dict(zip(header, r)) for r in rows]


def build(register: list[dict], snapshot_file: str, snapshot_date: str) -> dict:
    by_code = {str(r["ŠÚKL kód"]).strip(): r for r in register if r.get("ŠÚKL kód")}
    substances = {}
    for sid, data in SUBSTANCES.items():
        code = CHOSEN[sid]
        row = by_code.get(code)
        if row is None:
            sys.exit(f"{sid}: package {code} no longer in the register - choose a new one")
        if row["ATC kód"] != data["atc"]:
            sys.exit(f"{sid}: package {code} has ATC {row['ATC kód']}, expected {data['atc']}")
        if row["Výdaj"] != "F":
            sys.exit(f"{sid}: package {code} has Výdaj {row['Výdaj']!r}, no longer non-prescription (F)")
        counts = Counter(r["Výdaj"] for r in register if r["ATC kód"] == data["atc"])
        r_n = sum(counts[c] for c in PRESCRIPTION_CODES)
        substances[sid] = {
            **data,
            "dosing_en": DOSING_EN, "dosing_sk": DOSING_SK,
            "dispensing": "non_prescription", "dispensing_raw": "F",
            "dispensing_note_en": f"Available without prescription in at least one registered package (ŠÚKL, {snapshot_date}); other packages may need a prescription.",
            "dispensing_note_sk": f"Bez lekárskeho predpisu dostupný aspoň v jednom registrovanom balení (ŠÚKL, {snapshot_date}); iné balenia môžu byť na predpis.",
            "leaflet_url": None, "leaflet_note_en": LEAFLET_NOTE_EN, "leaflet_note_sk": LEAFLET_NOTE_SK,
            "registry": {
                "sukl_code": code, "name": row["Názov"], "package": row["Doplnok"], "atc": row["ATC kód"],
                "dispensing_raw": row["Výdaj"], "f_packages": counts["F"], "r_packages": r_n,
                "other_packages": sum(counts.values()) - counts["F"] - r_n, "lookup_url": SUKL_LOOKUP,
            },
            "sk_reviewed": False,
        }
    meta = {**META, "sukl_snapshot": {
        "file": snapshot_file, "date": snapshot_date, "url": SUKL_ZIP,
        "dispensing_codes": {"R": "prescription", "F": "not bound to a prescription",
                             "Rx": "prescription, restricted prescribing", "Rb": "special prescription form (blue stripe)",
                             "--": "unknown"}}}
    meta["refresh"] = "python scripts/data_otc_refs.py --xlsx <unzipped>/zoznam_liekov.xlsx --date YYYY-MM-DD"
    return {"_meta": meta, "substances": substances, "conditions": CONDITIONS}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--xlsx", required=True, type=Path, help="zoznam_liekov.xlsx from the ŠÚKL ZIP")
    ap.add_argument("--date", required=True, help="state date of the register snapshot, YYYY-MM-DD")
    a = ap.parse_args()
    out = build(read_register(a.xlsx), a.xlsx.name, a.date)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for sid, s in out["substances"].items():
        r = s["registry"]
        print(f"{sid}: {r['sukl_code']} {r['name']} | {r['package']} | Výdaj {r['dispensing_raw']} | F {r['f_packages']} / R {r['r_packages']}")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
