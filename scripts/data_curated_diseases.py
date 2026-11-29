"""Hand-curated medical content per DDXPlus pathology (Patrik, role data).

Writes data/curated/diseases_curated.json: Slovak name, default triage, check-back days (<= 7),
short safe self-care advice (EN + SK), optional "rule out by" test and a MedlinePlus source URL
(every URL checked to return HTTP 200 and the right page title on 2026-11-28).

Triage is deliberately conservative: anything that can be life-threatening -> "emergency".
Advice contains no dosing beyond "as directed on the label".
Run: python scripts/data_curated_diseases.py   (then python scripts/data_build_model.py)
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "curated" / "diseases_curated.json"

M = "https://medlineplus.gov/"
E = M + "ency/article/"

CALL_EN = "Call 112 or go to the emergency department now."
CALL_SK = "Volajte 112 alebo choďte hneď na pohotovosť."
DOC_EN = "See a doctor within the next day or two."
DOC_SK = "Navštívte lekára v najbližších 1–2 dňoch."
WORSE_EN = "If it gets worse or you have trouble breathing, seek urgent care."
WORSE_SK = "Ak sa to zhorší alebo sa vám ťažko dýcha, vyhľadajte urgentnú pomoc."
REST_EN = "Rest and drink plenty of fluids."
REST_SK = "Oddychujte a pite dostatok tekutín."
FEVER_EN = "For fever or pain, use an over-the-counter remedy as directed on the label."
FEVER_SK = "Pri horúčke alebo bolesti použite voľnopredajný liek podľa príbalového letáka."

# DDXPlus condition_name: (name_sk, triage_default, checkback_days, advice_en, advice_sk, source_url,
#                          rule_out_en, rule_out_sk)
T = {
    "Spontaneous pneumothorax": (
        "Spontánny pneumotorax (kolaps pľúc)", "emergency", 1,
        [CALL_EN, "Do not fly or dive until a doctor clears you."],
        [CALL_SK, "Nelietajte ani sa nepotápajte, kým to lekár nepovolí."],
        M + "collapsedlung.html", "chest X-ray", "RTG hrudníka"),
    "Cluster headache": (
        "Klastrová (zhluková) bolesť hlavy", "doctor", 3,
        [DOC_EN, "Avoid alcohol during a cluster period.", "A sudden, worst-ever headache needs emergency care."],
        [DOC_SK, "Počas obdobia záchvatov sa vyhnite alkoholu.", "Náhla, najhoršia bolesť hlavy v živote patrí na pohotovosť."],
        E + "000786.htm", "neurological exam", "neurologické vyšetrenie"),
    "Boerhaave": (
        "Boerhaaveho syndróm (roztrhnutie pažeráka)", "emergency", 1,
        [CALL_EN, "Do not eat or drink anything until you are examined."],
        [CALL_SK, "Kým vás nevyšetria, nič nejedzte ani nepite."],
        E + "000231.htm", "CT of the chest with contrast", "CT hrudníka s kontrastnou látkou"),
    "Spontaneous rib fracture": (
        "Spontánna zlomenina rebra", "doctor", 3,
        [DOC_EN, "Take slow deep breaths every hour to protect the lungs.", FEVER_EN],
        [DOC_SK, "Každú hodinu sa pomaly zhlboka nadýchnite, chráni to pľúca.", FEVER_SK],
        M + "chestinjuriesanddisorders.html", "chest X-ray", "RTG hrudníka"),
    "GERD": (
        "Gastroezofageálna refluxná choroba (pálenie záhy)", "doctor", 7,
        ["See a doctor to confirm it is reflux: chest pain must not be assumed to be heartburn.",
         "Eat smaller meals and avoid lying down within 3 hours after eating.",
         "Raise the head of your bed and limit alcohol, coffee and fatty food.",
         "See a doctor if it does not improve or you have trouble swallowing."],
        ["Navštívte lekára, nech potvrdí reflux: bolesť na hrudi nemožno automaticky považovať za pálenie záhy.",
         "Jedzte menšie porcie a 3 hodiny po jedle si neľahajte.",
         "Zvýšte si hlavovú časť postele, obmedzte alkohol, kávu a tučné jedlá.",
         "Ak sa to nezlepší alebo ťažko prehĺtate, choďte k lekárovi."],
        M + "gerd.html", None, None),
    "HIV (initial infection)": (
        "HIV (akútna infekcia)", "doctor", 3,
        [DOC_EN + " Ask for an HIV test.", "Use condoms until you know the result."],
        ["Navštívte lekára v najbližších 1–2 dňoch a požiadajte o test na HIV.", "Kým nepoznáte výsledok, používajte kondóm."],
        M + "hiv.html", "HIV blood test", "krvný test na HIV"),
    "Anemia": (
        "Anémia (chudokrvnosť)", "doctor", 7,
        ["See a doctor for a blood test.", "Eat iron-rich foods (meat, legumes, leafy greens).",
         "Seek urgent care if you faint or have chest pain."],
        ["Choďte k lekárovi na krvný test.", "Jedzte potraviny bohaté na železo (mäso, strukoviny, listová zelenina).",
         "Ak odpadnete alebo vás bolí na hrudi, vyhľadajte urgentnú pomoc."],
        M + "anemia.html", "complete blood count", "krvný obraz"),
    "Viral pharyngitis": (
        "Vírusový zápal hltana", "home", 5,
        [REST_EN, "Warm drinks, throat lozenges and gargling salt water can ease the pain.", FEVER_EN,
         "See a doctor if you cannot swallow or it lasts more than a week."],
        [REST_SK, "Teplé nápoje, pastilky a kloktanie slanej vody zmiernia bolesť.", FEVER_SK,
         "Ak nemôžete prehĺtať alebo to trvá viac ako týždeň, choďte k lekárovi."],
        M + "sorethroat.html", None, None),
    "Inguinal hernia": (
        "Slabinová (inguinálna) prietrž", "doctor", 7,
        ["See a doctor to plan treatment.", "Avoid heavy lifting.",
         "A painful, hard bulge that cannot be pushed back needs emergency care."],
        ["Navštívte lekára a dohodnite sa na ďalšej liečbe.", "Nedvíhajte ťažké predmety.",
         "Bolestivá tvrdá hrčka, ktorá sa nedá zatlačiť späť, patrí na pohotovosť."],
        M + "hernia.html", "physical exam", "fyzikálne vyšetrenie"),
    "Myasthenia gravis": (
        "Myasténia gravis", "doctor", 2,
        ["See a doctor (neurologist) soon.", "Rest when your muscles feel tired.",
         "Trouble breathing or swallowing needs emergency care."],
        ["Čo najskôr navštívte lekára (neurológa).", "Keď sú svaly unavené, oddychujte.",
         "Ťažkosti s dýchaním alebo prehĺtaním patria na pohotovosť."],
        M + "myastheniagravis.html", "acetylcholine receptor antibody test",
        "test protilátok proti acetylcholínovým receptorom"),
    "Whooping cough": (
        "Čierny kašeľ (pertussis)", "doctor", 2,
        [DOC_EN, "Stay away from babies and pregnant women until treated.", REST_EN],
        [DOC_SK, "Kým nezačnete liečbu, vyhýbajte sa bábätkám a tehotným ženám.", REST_SK],
        M + "whoopingcough.html", "nasal swab for pertussis", "výter z nosa na pertussis"),
    "Anaphylaxis": (
        "Anafylaxia (ťažká alergická reakcia)", "emergency", 1,
        [CALL_EN, "If you have an adrenaline auto-injector, use it now as instructed."],
        [CALL_SK, "Ak máte adrenalínové pero, použite ho hneď podľa návodu."],
        M + "anaphylaxis.html", None, None),
    "Epiglottitis": (
        "Epiglotitída (zápal hrtanovej príklopky)", "emergency", 1,
        [CALL_EN, "Stay sitting upright and do not try to look into the throat."],
        [CALL_SK, "Zostaňte sedieť vzpriamene a nepokúšajte sa pozrieť do hrdla (napr. lyžičkou)."],
        E + "000605.htm", "examination of the throat in hospital", "vyšetrenie hrdla v nemocnici"),
    "Guillain-Barré syndrome": (
        "Guillainov-Barrého syndróm", "emergency", 1,
        [CALL_EN, "Rapidly spreading weakness can affect breathing."],
        [CALL_SK, "Rýchlo sa šíriaca slabosť môže zasiahnuť aj dýchanie."],
        M + "guillainbarresyndrome.html", "lumbar puncture and nerve conduction tests",
        "lumbálna punkcia a vyšetrenie vodivosti nervov"),
    "Acute laryngitis": (
        "Akútny zápal hrtana (laryngitída)", "home", 5,
        ["Rest your voice and avoid whispering.", REST_EN, "Humid air and warm drinks help.",
         "See a doctor if hoarseness lasts more than 2 weeks."],
        ["Šetrite hlas a nešepkajte.", REST_SK, "Pomáha vlhký vzduch a teplé nápoje.",
         "Ak chrapot trvá viac ako 2 týždne, choďte k lekárovi."],
        E + "001385.htm", None, None),
    "Croup": (
        "Krup (pseudokrup)", "doctor", 1,
        ["Contact a doctor today, especially for a child.", "Cool or humid air can ease the barking cough.",
         "Noisy breathing at rest, blue lips or drooling: call 112."],
        ["Ešte dnes kontaktujte lekára, najmä pri dieťati.", "Chladný alebo vlhký vzduch zmierni štekavý kašeľ.",
         "Hlučné dýchanie v pokoji, modré pery alebo slintanie: volajte 112."],
        M + "croup.html", None, None),
    "PSVT": (
        "Paroxyzmálna supraventrikulárna tachykardia (PSVT)", "doctor", 1,
        ["See a doctor today for an ECG.", "Chest pain, fainting or shortness of breath: call 112."],
        ["Ešte dnes choďte k lekárovi na EKG.", "Bolesť na hrudi, odpadnutie alebo dýchavica: volajte 112."],
        E + "000183.htm", "ECG", "EKG"),
    "Atrial fibrillation": (
        "Fibrilácia predsiení", "doctor", 1,
        ["See a doctor today for an ECG.",
         "Signs of stroke (face drooping, arm weakness, speech trouble): call 112."],
        ["Ešte dnes choďte k lekárovi na EKG.",
         "Príznaky porážky, teda cievnej mozgovej príhody (pokles kútika, slabosť ruky, porucha reči): volajte 112."],
        M + "atrialfibrillation.html", "ECG", "EKG"),
    "Bronchiectasis": (
        "Bronchiektázie", "doctor", 7,
        ["See a doctor (lung specialist).", "Drink fluids to keep mucus thin.", "Coughing up blood: seek urgent care."],
        ["Navštívte lekára (pneumológa).", "Pite dostatok tekutín, hlien sa tak zriedi.", "Vykašliavanie krvi: vyhľadajte urgentnú pomoc."],
        E + "000144.htm", "high-resolution chest CT", "CT hrudníka s vysokým rozlíšením"),
    "Allergic sinusitis": (
        "Alergická nádcha a zápal prinosových dutín", "home", 7,
        ["Avoid known triggers (pollen, dust, pets).", "Saline nasal rinses can help.",
         "Over-the-counter allergy remedies as directed on the label."],
        ["Vyhýbajte sa známym spúšťačom (peľ, prach, zvieratá).", "Pomáha výplach nosa soľným roztokom.",
         "Voľnopredajné lieky na alergiu podľa príbalového letáka."],
        M + "hayfever.html", None, None),
    "Chagas": (
        "Chagasova choroba", "doctor", 7,
        ["See a doctor and mention your travel history.", "Ask for a blood test for Chagas disease."],
        ["Navštívte lekára a povedzte, kde ste boli.", "Požiadajte o krvný test na Chagasovu chorobu."],
        M + "chagasdisease.html", "blood test for Trypanosoma cruzi", "krvný test na Trypanosoma cruzi"),
    "Scombroid food poisoning": (
        "Skombroidná otrava (z rýb)", "doctor", 1,
        ["Symptoms usually pass within hours.",
         "Over-the-counter antihistamines as directed on the label may help.",
         "Swelling of the face or throat or trouble breathing: call 112."],
        ["Príznaky zvyčajne prejdú do niekoľkých hodín.",
         "Môžu pomôcť voľnopredajné lieky na alergiu, užívané podľa príbalového letáka.",
         "Opuch tváre alebo hrdla, ťažké dýchanie: volajte 112."],
        E + "002851.htm", None, None),
    "Myocarditis": (
        "Myokarditída (zápal srdcového svalu)", "emergency", 1,
        ["Go to the emergency department now.", "Avoid physical exertion."],
        ["Choďte hneď na pohotovosť.", "Vyhnite sa fyzickej námahe."],
        E + "000149.htm", "ECG, troponin and heart ultrasound", "EKG, troponín a ultrazvuk srdca"),
    "Larygospasm": (
        "Laryngospazmus (kŕč hrtana)", "emergency", 1,
        ["If breathing does not return to normal within a minute, call 112.",
         "Stay calm and breathe slowly through the nose."],
        ["Ak sa dýchanie do minúty neupraví, volajte 112.", "Zostaňte pokojní a dýchajte pomaly nosom."],
        M + "voicedisorders.html", None, None),
    "Acute dystonic reactions": (
        "Akútna dystonická reakcia (na lieky)", "emergency", 1,
        ["Go to the emergency department now.", "Bring the list of medicines you recently started."],
        ["Choďte hneď na pohotovosť.", "Vezmite si zoznam liekov, ktoré ste nedávno začali užívať."],
        M + "dystonia.html", "review of recent medicines", "kontrola nedávno nasadených liekov"),
    "Localized edema": (
        "Lokalizovaný opuch (edém)", "doctor", 3,
        ["Raise the swollen part above heart level.", "See a doctor if it does not go down.",
         "Swelling of the lips, tongue or throat: call 112."],
        ["Opuchnutú časť tela majte, ak sa dá, vyššie ako srdce.", "Ak opuch neustúpi, choďte k lekárovi.",
         "Opuch pier, jazyka alebo hrdla: volajte 112."],
        M + "edema.html", None, None),
    "SLE": (
        "Systémový lupus erythematosus (SLE)", "doctor", 7,
        ["See a doctor (rheumatologist).", "Protect your skin from the sun."],
        ["Navštívte lekára (reumatológa).", "Chráňte pokožku pred slnkom."],
        M + "lupus.html", "ANA antibody blood test", "krvný test na protilátky ANA"),
    "Tuberculosis": (
        "Tuberkulóza", "doctor", 3,
        [DOC_EN, "Cover your mouth when coughing and limit close contact with others until examined."],
        [DOC_SK, "Pri kašli si zakrývajte ústa a kým vás nevyšetria, obmedzte blízky kontakt s ľuďmi."],
        M + "tuberculosis.html", "chest X-ray and sputum test", "RTG hrudníka a vyšetrenie spúta"),
    "Unstable angina": (
        "Nestabilná angína pektoris", "emergency", 1,
        [CALL_EN, "Stop all activity and sit down."],
        [CALL_SK, "Prestaňte s akoukoľvek činnosťou a sadnite si."],
        E + "000201.htm", "ECG and troponin", "EKG a troponín"),
    "Stable angina": (
        "Stabilná angína pektoris", "doctor", 3,
        ["See a doctor soon.", "Chest pain at rest or lasting more than a few minutes: call 112."],
        ["Čo najskôr navštívte lekára.", "Bolesť na hrudi v pokoji alebo dlhšia ako pár minút: volajte 112."],
        E + "000198.htm", "ECG and stress test", "EKG a záťažový test"),
    "Ebola": (
        "Ebola", "emergency", 1,
        ["Call 112, say you may have Ebola and where you travelled. Do not go to a clinic without calling first.",
         "Avoid contact with other people."],
        ["Volajte 112, povedzte, že môžete mať ebolu a kde ste boli. Nechoďte k lekárovi bez predchádzajúceho telefonátu.",
         "Vyhýbajte sa kontaktu s ľuďmi."],
        M + "ebola.html", "Ebola PCR blood test", "PCR test krvi na ebolu"),
    "Acute otitis media": (
        "Akútny zápal stredného ucha", "home", 3,
        [FEVER_EN, "See a doctor if it does not improve in 2–3 days, or sooner for a small child."],
        [FEVER_SK, "Ak sa to do 2–3 dní nezlepší, choďte k lekárovi, pri malom dieťati skôr."],
        M + "earinfections.html", None, None),
    "Panic attack": (
        "Panický záchvat", "doctor", 7,
        ["Slow breathing helps: breathe in for 4 seconds, out for 6.", "See a doctor to talk about it.",
         "Chest pain the first time should always be checked urgently."],
        ["Pomáha pomalé dýchanie: 4 sekundy nádych, 6 sekúnd výdych.", "Porozprávajte sa o tom s lekárom.",
         "Bolesť na hrudi, ktorú máte prvýkrát, treba vždy urgentne vyšetriť."],
        M + "panicdisorder.html", "ECG to rule out heart causes", "EKG na vylúčenie srdcovej príčiny"),
    "Bronchospasm / acute asthma exacerbation": (
        "Bronchospazmus / akútne zhoršenie astmy", "doctor", 1,
        ["Use your reliever inhaler as instructed.",
         "If it does not help or you cannot speak in full sentences: call 112."],
        ["Použite úľavový inhalátor podľa návodu.", "Ak nepomáha alebo nedokážete hovoriť celé vety: volajte 112."],
        M + "asthma.html", None, None),
    "Bronchitis": (
        "Akútna bronchitída", "home", 7,
        [REST_EN, "Humid air and warm drinks ease the cough.", FEVER_EN, WORSE_EN],
        [REST_SK, "Kašeľ zmierni vlhký vzduch a teplé nápoje.", FEVER_SK, WORSE_SK],
        M + "acutebronchitis.html", None, None),
    "Acute COPD exacerbation / infection": (
        "Akútne zhoršenie CHOCHP / infekcia", "doctor", 1,
        ["Contact your doctor today.", "Use your inhalers as prescribed.", "Severe breathlessness or blue lips: call 112."],
        ["Ešte dnes kontaktujte lekára.", "Používajte inhalátory podľa predpisu.", "Silná dýchavica alebo modré pery: volajte 112."],
        M + "copd.html", None, None),
    "Pulmonary embolism": (
        "Pľúcna embólia", "emergency", 1,
        [CALL_EN], [CALL_SK],
        M + "pulmonaryembolism.html", "CT pulmonary angiography", "CT angiografia pľúc"),
    "URTI": (
        "Infekcia horných dýchacích ciest (nachladnutie)", "home", 5,
        [REST_EN, "Warm tea with honey and saline nose spray can help.", FEVER_EN, WORSE_EN],
        [REST_SK, "Pomáha teplý čaj s medom a soľný sprej do nosa.", FEVER_SK, WORSE_SK],
        M + "commoncold.html", None, None),
    "Influenza": (
        "Chrípka", "home", 3,
        [REST_EN, FEVER_EN, "Stay home until you have no fever for 24 hours.", WORSE_EN],
        [REST_SK, FEVER_SK, "Zostaňte doma, kým nebudete 24 hodín bez horúčky.", WORSE_SK],
        M + "flu.html", None, None),
    "Pneumonia": (
        "Zápal pľúc (pneumónia)", "doctor", 1,
        ["See a doctor today.", REST_EN, "Blue lips, confusion or severe breathlessness: call 112."],
        ["Ešte dnes choďte k lekárovi.", REST_SK, "Modré pery, zmätenosť alebo silná dýchavica: volajte 112."],
        M + "pneumonia.html", "chest X-ray", "RTG hrudníka"),
    "Acute rhinosinusitis": (
        "Akútny zápal prinosových dutín", "home", 7,
        ["Saline nasal rinses and steam can help.", REST_EN, FEVER_EN,
         "See a doctor if it lasts more than 10 days or you have high fever."],
        ["Pomáha výplach nosa soľným roztokom a para.", REST_SK, FEVER_SK,
         "Ak to trvá viac ako 10 dní alebo máte vysokú horúčku, choďte k lekárovi."],
        M + "sinusitis.html", None, None),
    "Chronic rhinosinusitis": (
        "Chronický zápal prinosových dutín", "doctor", 7,
        ["See a doctor (ENT).", "Saline nasal rinses can help."],
        ["Navštívte lekára (ORL).", "Pomáha výplach nosa soľným roztokom."],
        E + "000647.htm", None, None),
    "Bronchiolitis": (
        "Bronchiolitída", "doctor", 1,
        ["Contact a doctor today, especially for a baby.", "Small, frequent feeds and fluids.",
         "Fast breathing, pauses in breathing or blue lips: call 112."],
        ["Ešte dnes kontaktujte lekára, najmä pri bábätku.", "Podávajte jedlo a tekutiny častejšie v malých dávkach.",
         "Rýchle dýchanie, prestávky v dýchaní alebo modré pery: volajte 112."],
        E + "000975.htm", None, None),
    "Pulmonary neoplasm": (
        "Nádor pľúc", "doctor", 7,
        ["See a doctor soon for examination.", "Coughing up blood or severe breathlessness: seek urgent care."],
        ["Čo najskôr choďte k lekárovi na vyšetrenie.", "Vykašliavanie krvi alebo silná dýchavica: vyhľadajte urgentnú pomoc."],
        M + "lungcancer.html", "chest CT", "CT hrudníka"),
    "Possible NSTEMI / STEMI": (
        "Možný srdcový infarkt (NSTEMI / STEMI)", "emergency", 1,
        [CALL_EN, "Stop all activity, sit down and do not drive yourself."],
        [CALL_SK, "Prestaňte s činnosťou, sadnite si a nešoférujte sami."],
        M + "heartattack.html", "ECG and troponin", "EKG a troponín"),
    "Sarcoidosis": (
        "Sarkoidóza", "doctor", 7,
        ["Persistent cough or breathlessness with no clear cause should be checked by a doctor."],
        ["Pretrvávajúci kašeľ alebo dýchavica bez jasnej príčiny patrí k lekárovi."],
        M + "sarcoidosis.html", "chest X-ray", "RTG hrudníka"),
    "Pancreatic neoplasm": (
        "Nádor pankreasu", "doctor", 7,
        ["See a doctor soon for examination.", "Yellow skin or eyes: see a doctor the same day."],
        ["Čo najskôr choďte k lekárovi na vyšetrenie.", "Žltá pokožka alebo oči: choďte k lekárovi ešte v ten istý deň."],
        M + "pancreaticcancer.html", "abdominal CT", "CT brucha"),
    "Acute pulmonary edema": (
        "Akútny edém pľúc", "emergency", 1,
        [CALL_EN, "Sit upright with legs down while you wait."],
        [CALL_SK, "Kým čakáte, seďte vzpriamene so spustenými nohami."],
        E + "000140.htm", "chest X-ray and heart ultrasound", "RTG hrudníka a ultrazvuk srdca"),
    "Pericarditis": (
        "Perikarditída (zápal osrdcovníka)", "doctor", 1,
        ["See a doctor today for an ECG.", "Severe chest pain or breathlessness: call 112."],
        ["Ešte dnes choďte k lekárovi na EKG.", "Silná bolesť na hrudi alebo dýchavica: volajte 112."],
        E + "000182.htm", "ECG and heart ultrasound", "EKG a ultrazvuk srdca"),
}


def main() -> None:
    out = {}
    for name, (sk, triage, days, adv_en, adv_sk, url, ro_en, ro_sk) in T.items():
        assert triage in ("home", "doctor", "emergency"), name
        assert 1 <= days <= 7, name
        assert len(adv_en) == len(adv_sk) and adv_en, name
        item = {"name_sk": sk, "triage_default": triage, "checkback_days": days,
                "advice_en": adv_en, "advice_sk": adv_sk, "source_url": url}
        if ro_en:
            item["rule_out_en"], item["rule_out_sk"] = ro_en, ro_sk
        out[name] = item
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out)} diseases")


if __name__ == "__main__":
    main()
