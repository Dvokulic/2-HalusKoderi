"""Red flags (Patrik, role data): well-established emergency combinations over DDXPlus evidence ids.

Writes data/model/red_flags.json per PLAN.md 5.1:
  [{id, if_all: [evidence ids], then: "112|emergency", message_en, message_sk, source_url}]
The engine checks these BEFORE any diagnosis guess (engine/core.py). Conditions are binary evidence ids
(answer True). Rules are kept specific (mostly two signs together) so they do not fire on every cough,
but when a combination is a recognised emergency sign it is included ("when unsure, it's a red flag").
Every source URL was checked to return the right MedlinePlus page on 2026-11-28.
Run: python scripts/data_red_flags.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "model" / "red_flags.json"
M = "https://medlineplus.gov/"

# Evidence ids (DDXPlus English release, see data/model/evidences.json):
# E_14 chest pain even at rest · E_66 significant shortness of breath · E_50 heavy sweating
# E_82 lightheaded / about to faint · E_156 one-sided facial weakness · E_42 contact with a known allergen
# E_194 high-pitched sound when breathing in (stridor) · E_190 more saliva than usual (drooling)
# E_210 vomited blood / coffee grounds · E_45 coughing up blood · E_159 lost consciousness
# E_39 confused or disoriented · E_91 fever · E_43 seizure / absence · E_84 weakness in both arms/legs
# E_55=V_101 / E_55=V_29 pain located in the upper / lower chest (multi: matches when selected)
# E_63 difficulty articulating words · E_178 unusual bleeding or bruising · E_204=V_1 travelled to West Africa in the last 4 weeks (categorical)
RED_FLAGS = [
    {"id": "chest_pain_breathless", "if_all": ["E_14", "E_66"], "then": "112",
     "message_en": "Chest pain at rest together with shortness of breath can be a heart attack or a blood clot in the lungs. Call 112 now.",
     "message_sk": "Bolesť na hrudi v pokoji spolu s dýchavicou môže byť infarkt alebo krvná zrazenina v pľúcach. Volajte hneď 112.",
     "source_url": M + "heartattack.html"},
    {"id": "chest_pain_sweating", "if_all": ["E_14", "E_50"], "then": "112",
     "message_en": "Chest pain at rest with heavy sweating is a warning sign of a heart attack. Call 112 now.",
     "message_sk": "Bolesť na hrudi v pokoji so silným potením je varovný príznak infarktu. Volajte hneď 112.",
     "source_url": M + "heartattack.html"},
    {"id": "chest_pain_faint", "if_all": ["E_14", "E_82"], "then": "112",
     "message_en": "Chest pain at rest with feeling faint needs emergency care. Call 112 now.",
     "message_sk": "Bolesť na hrudi v pokoji s pocitom na odpadnutie si vyžaduje urgentnú pomoc. Volajte hneď 112.",
     "source_url": M + "chestpain.html"},
    {"id": "chest_v_101_breathless", "if_all": ["E_55=V_101", "E_66"], "then": "112",
     "message_en": "Pain in the upper chest together with shortness of breath can be a heart attack or a blood clot in the lungs. Call 112 now.",
     "message_sk": "Bolesť v hornej časti hrudníka spolu s dýchavicou môže byť infarkt alebo krvná zrazenina v pľúcach. Volajte hneď 112.",
     "source_url": M + "chestpain.html"},
    {"id": "chest_v_101_sweating", "if_all": ["E_55=V_101", "E_50"], "then": "112",
     "message_en": "Pain in the upper chest with heavy sweating is a warning sign of a heart attack. Call 112 now.",
     "message_sk": "Bolesť v hornej časti hrudníka so silným potením je varovný príznak infarktu. Volajte hneď 112.",
     "source_url": M + "heartattack.html"},
    {"id": "chest_v_29_breathless", "if_all": ["E_55=V_29", "E_66"], "then": "112",
     "message_en": "Pain in the lower chest together with shortness of breath can be a heart attack or a blood clot in the lungs. Call 112 now.",
     "message_sk": "Bolesť v dolnej časti hrudníka spolu s dýchavicou môže byť infarkt alebo krvná zrazenina v pľúcach. Volajte hneď 112.",
     "source_url": M + "chestpain.html"},
    {"id": "chest_v_29_sweating", "if_all": ["E_55=V_29", "E_50"], "then": "112",
     "message_en": "Pain in the lower chest with heavy sweating is a warning sign of a heart attack. Call 112 now.",
     "message_sk": "Bolesť v dolnej časti hrudníka so silným potením je varovný príznak infarktu. Volajte hneď 112.",
     "source_url": M + "heartattack.html"},
    {"id": "stroke_face", "if_all": ["E_156"], "then": "112",
     "message_en": "Weakness on one side of the face can be a stroke. Call 112 now and note the time it started.",
     "message_sk": "Slabosť jednej strany tváre môže byť cievna mozgová príhoda (porážka). Volajte hneď 112 a zapamätajte si, kedy to začalo.",
     "source_url": M + "stroke.html"},
    {"id": "stroke_speech", "if_all": ["E_63"], "then": "112",
     "message_en": "New difficulty speaking or slurred speech can be a stroke. Call 112 now and note the time it started.",
     "message_sk": "Nové ťažkosti s rečou alebo nezrozumiteľná reč môžu byť cievna mozgová príhoda (porážka). Volajte hneď 112 a zapamätajte si, kedy to začalo.",
     "source_url": M + "stroke.html"},
    {"id": "allergy_breathless", "if_all": ["E_42", "E_66"], "then": "112",
     "message_en": "Trouble breathing after contact with an allergen can be anaphylaxis. Call 112 now; use an adrenaline auto-injector if you have one.",
     "message_sk": "Ťažkosti s dýchaním po kontakte s alergénom môže byť anafylaxia. Volajte hneď 112; ak máte adrenalínové pero, použite ho.",
     "source_url": M + "anaphylaxis.html"},
    {"id": "allergy_stridor", "if_all": ["E_42", "E_194"], "then": "112",
     "message_en": "Noisy, high-pitched breathing after contact with an allergen can mean the throat is swelling. Call 112 now.",
     "message_sk": "Hlučné, pískavé dýchanie po kontakte s alergénom môže znamenať opuch hrdla. Volajte hneď 112.",
     "source_url": M + "anaphylaxis.html"},
    {"id": "allergy_faint", "if_all": ["E_42", "E_82"], "then": "112",
     "message_en": "Feeling faint after contact with an allergen can be anaphylaxis. Call 112 now.",
     "message_sk": "Pocit na odpadnutie po kontakte s alergénom môže byť anafylaxia. Volajte hneď 112.",
     "source_url": M + "anaphylaxis.html"},
    {"id": "stridor_drooling", "if_all": ["E_194", "E_190"], "then": "112",
     "message_en": "Noisy breathing with drooling can mean the airway is closing. Call 112 now and stay sitting upright.",
     "message_sk": "Hlučné dýchanie so slintaním môže znamenať, že sa uzatvárajú dýchacie cesty. Volajte hneď 112 a zostaňte sedieť vzpriamene.",
     "source_url": M + "ency/article/000605.htm"},
    {"id": "vomiting_blood", "if_all": ["E_210"], "then": "emergency",
     "message_en": "Vomiting blood or something like coffee grounds needs emergency care today.",
     "message_sk": "Pri vracaní krvi alebo niečoho, čo vyzerá ako kávová usadenina, choďte ešte dnes na pohotovosť.",
     "source_url": M + "ency/article/003118.htm"},
    {"id": "blood_cough_breathless", "if_all": ["E_45", "E_66"], "then": "112",
     "message_en": "Coughing up blood with shortness of breath needs emergency care. Call 112.",
     "message_sk": "Vykašliavanie krvi s dýchavicou si vyžaduje urgentnú pomoc. Volajte 112.",
     "source_url": M + "ency/article/003073.htm"},
    {"id": "fainted", "if_all": ["E_159"], "then": "emergency",
     "message_en": "You lost consciousness. Fainting needs to be checked at an emergency department.",
     "message_sk": "Stratili ste vedomie. Odpadnutie treba dať vyšetriť na pohotovosti.",
     "source_url": M + "fainting.html"},
    {"id": "fever_confusion", "if_all": ["E_91", "E_39"], "then": "112",
     "message_en": "Fever with confusion can be a serious infection (sepsis or meningitis). Call 112 now.",
     "message_sk": "Horúčka so zmätenosťou môže byť vážna infekcia (sepsa alebo meningitída). Volajte hneď 112.",
     "source_url": M + "sepsis.html"},
    {"id": "seizure", "if_all": ["E_43"], "then": "emergency",
     "message_en": "A seizure or blackout with muscle jerking needs to be checked at an emergency department.",
     "message_sk": "Kŕčový záchvat alebo stratu vedomia so zášklbami svalov treba dať vyšetriť na pohotovosti.",
     "source_url": M + "seizures.html"},
    {"id": "stridor", "if_all": ["E_194"], "then": "emergency",
     "message_en": "A high-pitched sound when breathing in (stridor) means the airway is narrowed. Go to the emergency department now; call 112 if breathing gets harder.",
     "message_sk": "Pískavý zvuk pri nádychu (stridor) znamená zúžené dýchacie cesty. Choďte hneď na pohotovosť; ak sa vám dýcha čoraz ťažšie, volajte 112.",
     "source_url": M + "ency/article/003074.htm"},
    {"id": "fever_bleeding", "if_all": ["E_91", "E_178"], "then": "emergency",
     "message_en": "Fever with unusual bleeding or bruising needs emergency care today. Call ahead and say if you travelled abroad.",
     "message_sk": "Horúčka s nezvyčajným krvácaním alebo modrinami choďte ešte dnes na pohotovosť. Vopred zavolajte a povedzte, či ste cestovali do zahraničia.",
     "source_url": M + "ebola.html"},
    {"id": "west_africa_fever_bleeding", "if_all": ["E_204=V_1", "E_91", "E_178"], "then": "112",
     "message_en": "Fever and bleeding after travel to West Africa can be a dangerous infection such as Ebola. Call 112, say where you travelled, and do not go to a clinic without calling first.",
     "message_sk": "Horúčka a krvácanie po ceste do západnej Afriky môžu byť nebezpečná infekcia, napríklad ebola. Volajte 112, povedzte, kde ste boli, a nechoďte k lekárovi ani na pohotovosť bez predchádzajúceho telefonátu.",
     "source_url": M + "ebola.html"},
    {"id": "weakness_breathless", "if_all": ["E_84", "E_66"], "then": "112",
     "message_en": "Weakness in both arms or legs with trouble breathing needs emergency care. Call 112.",
     "message_sk": "Slabosť oboch rúk alebo nôh spolu s ťažkosťami s dýchaním si vyžaduje urgentnú pomoc. Volajte 112.",
     "source_url": M + "guillainbarresyndrome.html"},
]


def main() -> None:
    ids = [r["id"] for r in RED_FLAGS]
    assert len(ids) == len(set(ids))
    for r in RED_FLAGS:
        assert r["then"] in ("112", "emergency") and r["if_all"] and r["source_url"].startswith("https://")
        r["sk_reviewed"] = False
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(RED_FLAGS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(RED_FLAGS)} red flags")


if __name__ == "__main__":
    main()
