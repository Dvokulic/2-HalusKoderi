"""Keyword dictionary for mapping a patient's free text to DDXPlus evidences WITHOUT an LLM (Patrik, role data).

Used by the engine's deterministic fallback when LLM_API_KEY is unset (the mock mode must still work), e.g. for the
symptoms-first opening (ziadosti/0032-martin-...). With an API key the LLM does this mapping instead.

Writes data/curated/free_text_keywords.json:
  {"_meta": {...matching rules...},
   "<evidence_id>": {"value": true | "<option value>", "keywords_en": [...], "keywords_sk": [...]}}
Matching rule (see _meta): lowercase the text, then a keyword matches as a plain substring. Slovak keywords are
listed both with and without diacritics, because people type both. Keywords are deliberately specific (no bare
"boli", "kas", "hlava") so ordinary sentences don't trigger a symptom. Negation ("nemám horúčku") is NOT handled
here; the engine should skip a match preceded by a negation word (see _meta.negations).
Run: python scripts/data_free_text_keywords.py   (validates against data/model/evidences.json if present)
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "curated" / "free_text_keywords.json"
EVIDENCES = ROOT / "data" / "model" / "evidences.json"

# evidence id: (value, english keywords, slovak keywords). Slovak without diacritics is added automatically.
K = {
    "E_91": (True, ["fever", "feverish", "high temperature", "running a temperature", "high temp"],
             ["horúčk", "mám teplotu", "zvýšenú teplotu", "vysokú teplotu", "zvýšená teplota", "teplotu mám"]),
    "E_201": (True, ["cough"], ["kašl", "kašeľ", "kašle"]),
    "E_66": (True, ["short of breath", "shortness of breath", "can't breathe", "cannot breathe", "breathless",
                    "hard to breathe", "difficulty breathing", "trouble breathing", "cant breathe", "can not breathe",
                    "struggling to breathe", "hard time breathing", "breathing is hard", "out of breath"],
             ["dýchavic", "ťažko sa mi dýcha", "ťažko dýcham", "nemôžem dýchať", "nemôžem sa nadýchnuť", "nedá sa mi dýchať",
              "zle sa mi dýcha", "zle dýcham", "ťažko sa dýcha", "nemôžem sa nadychnúť", "lapám po dychu",
              "nevládzem dýchať", "dusí ma"]),
    "E_14": (True, ["chest pain", "pain in my chest", "chest hurts", "pressure in my chest", "chest pressure",
                    "chest tightness", "tight chest"],
             ["bolesť na hrudi", "bolí ma na hrudi", "bolí ma hrudník", "bolesť hrudníka", "tlak na hrudi",
              "tlačí ma na hrudi", "pichá ma na hrudi"]),
    "E_53": (True, ["pain", "hurts", "aching"], ["bolí ma", "bolia ma", "bolesť", "boľavé", "pichá ma"]),
    "E_159": (True, ["fainted", "passed out", "lost consciousness", "blacked out"],
              ["odpadol", "odpadla", "omdlel", "stratil som vedomie", "stratila som vedomie", "stratil vedomie",
               "stratila vedomie", "bol som v bezvedomí", "bola som v bezvedomí"]),
    "E_155": (True, ["palpitation", "heart racing", "heart is racing", "heart pounding", "heart is pounding",
                     "racing heart"],
              ["búši mi srdce", "srdce mi búši", "mi búši srdce", "búšenie srdca", "palpitáci", "srdce mi bije rýchlo", "búchanie srdca", "búcha mi srdce"]),
    "E_210": (True, ["vomiting blood", "vomited blood", "threw up blood", "throwing up blood", "coffee ground"],
              ["vracal krv", "vracala krv", "vraciam krv", "zvracal krv", "zvracala krv", "zvraciam krv", "krv vo zvratkoch"]),
    "E_140": (True, ["black stool", "tarry stool", "black poop"], ["čierna stolica", "čiernu stolicu", "čierne stolice"]),
    "E_51": (True, ["diarrhea", "diarrhoea", "loose stool", "watery stool"], ["hnačk"]),
    "E_89": (True, ["tired", "fatigue", "exhausted", "no energy", "worn out"],
             ["unaven", "vyčerpan", "bez síl", "únava", "nemám energiu"]),
    "E_82": (True, ["lightheaded", "light-headed", "about to faint", "going to faint", "dizzy", "dizziness"],
             ["závrat", "točí sa mi hlava", "na odpadnutie", "mdlo mi"]),
    "E_148": (True, ["nausea", "nauseous", "feel sick", "queasy"], ["nevoľn", "na vracanie", "na zvracanie", "žalúdok mi dvíha"]),
    "E_211": (True, ["vomit", "throwing up", "threw up", "being sick"],
              ["vraciam", "vracal", "vracala", "zvraciam", "zvracal", "zvracala", "vracanie", "zvracanie"]),
    "E_94": (True, ["chills", "shivering", "shivers"], ["zimnic", "triaška", "trasie ma zima", "striasa ma"]),
    "E_220": (True, ["hurts when i breathe", "pain when breathing", "pain when i breathe", "hurts to breathe",
                     "hurts when i breathe in", "pain on breathing"],
              ["bolí pri nádychu", "bolí ma pri nádychu", "bolesť pri nádychu", "pri dýchaní ma bolí", "pri nádychu ma bolí"]),
    "E_161": (True, ["no appetite", "loss of appetite", "not hungry", "lost my appetite"],
              ["nechutí mi jesť", "nemám chuť do jedla", "nechutenstvo", "stratil som chuť do jedla", "stratila som chuť do jedla"]),
    "E_179": (True, ["blood in stool", "blood in my stool", "bloody stool", "rectal bleeding"],
              ["krv v stolici", "krvácanie z konečníka", "krvavá stolica"]),
    "E_162": (True, ["lost weight", "weight loss", "losing weight"], ["schudol", "schudla", "chudnem", "úbytok hmotnosti"]),
    "E_173": (True, ["heartburn", "acid reflux", "reflux", "burning in my chest"], ["pálenie záhy", "páli ma záha", "reflux"]),
    "E_93": (True, ["numb feet", "tingling in my feet", "feet are numb", "pins and needles in my feet"],
             ["mravčenie v nohách", "tŕpnu mi nohy", "mravčia mi nohy", "necitlivé chodidlá", "mravčia mi chodidlá"]),
    "E_30": (True, ["bloated", "bloating", "swollen belly", "distended"], ["nafúknut", "nadúvanie", "plynatosť", "nafúkané brucho"]),
    "E_181": (True, ["runny nose", "stuffy nose", "blocked nose", "nasal congestion"],
              ["nádch", "tečie mi z nosa", "upchatý nos", "upchaný nos"]),
    "E_43": (True, ["seizure", "convulsion"], ["záchvat kŕčov", "epileptick", "kŕče a bezvedomie"]),
    "E_156": (True, ["face drooping", "drooping face", "facial droop", "one side of my face", "face is drooping"],
              ["ovisnutý kútik", "pokles kútika", "ochrnutie tváre", "jedna strana tváre", "visí mi kútik"]),
    "E_144": (True, ["muscle ache", "muscle pain", "body aches", "aching all over", "ache all over"],
              ["bolia ma svaly", "bolesť svalov", "všetko ma bolí"]),
    "E_217": (True, ["worse when lying down", "can't lie flat", "cannot lie flat"],
              ["horšie v ľahu", "v ľahu sa mi horšie dýcha", "nemôžem ležať na chrbte"]),
    "E_64": (True, ["out of breath when walking", "breathless on exertion", "out of breath easily", "winded"],
             ["zadýcham", "zadýchavam", "zadýchaný", "zadýchaná"]),
    "E_96": (True, ["gained weight", "weight gain"], ["pribral", "pribrala", "priberám"]),
    "E_50": (True, ["sweating", "sweaty", "night sweats", "cold sweat"],
             ["potím", "spotený", "spotená", "nočné potenie", "studený pot", "potenie"]),
    "E_97": (True, ["sore throat", "throat hurts", "scratchy throat"],
             ["bolí ma hrdlo", "bolesť hrdla", "hrdlo ma bolí", "škriabe ma v hrdle"]),
    "E_9": (True, ["swollen glands", "swollen lymph nodes", "lumps in my neck"], ["zdurené uzliny", "opuchnuté uzliny", "uzliny"]),
    "E_65": (True, ["difficulty swallowing", "hard to swallow", "can't swallow", "trouble swallowing"],
             ["ťažko prehĺtam", "nemôžem prehĺtať", "bolí ma prehĺtanie", "problém s prehĺtaním"]),
    "E_63": (True, ["slurred speech", "trouble speaking", "can't speak properly", "slurring"],
             ["nezrozumiteľne hovorím", "ťažko sa mi rozpráva", "zle vyslovujem", "nezrozumiteľná reč", "zadrháva sa mi reč"]),
    "E_212": (True, ["hoarse", "lost my voice"], ["chrapľav", "chrapot", "stratil som hlas", "stratila som hlas"]),
    "E_52": (True, ["double vision", "seeing double"], ["vidím dvojmo", "dvojité videnie"]),
    "E_172": (True, ["drooping eyelid", "eyelid droops", "eyelids droop"], ["padá mi viečko", "ovisnuté viečko", "padajú mi viečka"]),
    "E_84": (True, ["weak arms", "weak legs", "weakness in my arms", "weakness in my legs", "legs feel weak",
                    "arms feel weak", "arms and legs feel weak"],
             ["slabé ruky", "slabé nohy", "slabosť v rukách", "slabosť v nohách", "ruky a nohy mám slabé", "nohy mi slabnú"]),
    "E_45": (True, ["coughing up blood", "coughed up blood", "blood when i cough"],
             ["vykašliavam krv", "vykašľal som krv", "vykašľala som krv", "krv pri kašli"]),
    "E_194": (True, ["whistling when i breathe in", "high-pitched breathing", "stridor", "noisy breathing"],
              ["pískanie pri nádychu", "stridor", "hlučné dýchanie"]),
    "E_214": (True, ["wheez"], ["pískanie pri výdychu", "pískot", "pískav"]),
    "E_39": (True, ["confused", "disoriented", "confusion"], ["zmätený", "zmätená", "zmätenos", "dezorientovan"]),
    "E_103": (True, ["lost my sense of smell", "can't smell", "no sense of smell"],
              ["necítim pachy", "stratil som čuch", "stratila som čuch", "nemám čuch"]),
    "E_42": (True, ["allergic", "allergy", "bee sting", "stung by a bee", "stung by a wasp"],
             ["alergi", "bodla ma včela", "bodla ma osa", "uštipla ma"]),
    "E_151": (True, ["swelling", "swollen"], ["opuch"]),
    "E_154": (True, ["pale", "pallor"], ["bledý", "bledá", "bledos"]),
    "E_178": (True, ["bruising", "bruises", "unusual bleeding", "bleeding gums", "nosebleed"],
              ["modrin", "krvácajú mi ďasná", "krvácanie z nosa", "nezvyčajné krvácanie"]),
    "E_206": (True, ["mouth ulcer", "mouth sores", "canker sore"], ["afty", "vriedky v ústach", "rany v ústach"]),
    "E_74": (True, ["red eye", "red eyes", "pink eye", "bloodshot"], ["červené oči", "červené oko", "zapálené oči"]),
    "E_127": (True, ["watery eyes", "eyes are watering", "teary eyes"], ["slzia mi oči", "slzenie"]),
    "E_170": (True, ["itchy eyes", "eyes itch"], ["svrbia ma oči"]),
    "E_169": (True, ["itchy nose", "itchy throat"], ["svrbí ma nos", "svrbí ma v hrdle"]),
    "E_182": (True, ["green snot", "yellow mucus", "green mucus", "yellow snot"], ["zelený hlien", "žltý hlien", "zelené sople"]),
    "E_77": (True, ["coughing up phlegm", "coughing up mucus", "productive cough", "phlegm"],
             ["vykašliavam hlien", "hlien"]),
    "E_203": (True, ["coughing fits", "coughing spells"], ["záchvaty kašľa", "dávivý kašeľ"]),
    "E_67": (True, ["wake up short of breath", "wake up gasping"], ["v noci sa dusím", "budím sa a nemôžem dýchať"]),
    "E_75": (True, ["choking", "suffocating"], ["dusím sa", "pocit dusenia"]),
    "E_111": (True, ["feel like i'm dying", "afraid i'm dying", "going to die"], ["zomriem", "umriem", "strach zo smrti"]),
    "E_92": (True, ["flushed", "red cheeks", "face turned red"], ["sčervenali mi líca", "červené líca", "návaly horúčavy"]),
    "E_129": (True, ["a rash", "skin rash", "rash on", "hives", "red spots", "skin lesion"], ["vyrážk", "žihľavk", "ekzém"]),
    "E_176": (True, ["one side of my body", "can't move my arm", "can't move my leg", "paralysis"],
              ["ochrnut", "slabosť na jednej strane", "nemôžem hýbať rukou", "nemôžem hýbať nohou"]),
    "E_205": (True, ["can't open my mouth", "lockjaw", "jaw is locked"], ["neviem otvoriť ústa", "nemôžem otvoriť ústa", "zovretá čeľusť"]),
    "E_192": (True, ["stiff neck", "can't turn my head"], ["stuhnutý krk", "neviem otočiť hlavu", "nemôžem otočiť hlavu"]),
    "E_193": (True, ["muscle spasm", "twitching", "cramps"], ["kŕče", "sťahuje mi svaly", "šklbanie"]),
    "E_216": (True, ["hurts when i move", "pain when moving"], ["bolí pri pohybe", "bolí ma pri pohybe"]),
    "E_218": (True, ["worse when i exercise", "worse with exertion", "when i climb stairs"], ["pri námahe", "do schodov"]),
    "E_215": (True, ["after eating", "after meals"], ["po jedle"]),
    "E_219": (True, ["worse at night"], ["v noci horšie", "horšie v noci"]),
    "E_221": (True, ["hurts when i cough", "worse when i cough"], ["bolí pri kašli", "bolí ma pri kašli"]),
    "E_33": (True, ["better when i lean forward", "leaning forward helps"], ["lepšie keď sa predkloním", "pomáha predklon"]),
    "E_190": (True, ["drooling", "too much saliva"], ["slintám", "veľa slín"]),
    "E_23": (True, ["stop breathing in my sleep", "stop breathing while asleep"],
             ["v spánku prestávam dýchať", "zastavuje sa mi dych v spánku"]),
    "E_145": (True, ["heavy periods", "heavy menstruation"], ["silná menštruácia", "dlhá menštruácia"]),
    "E_163": (True, ["vaginal discharge"], ["výtok"]),
    "E_188": (True, ["dark urine", "pale stool"], ["tmavý moč", "svetlá stolica"]),
    "E_202": (True, ["whooping"], ["čierny kašeľ"]),
    "E_166": (True, ["vomit after coughing", "throw up after coughing"], ["po kašli vraciam", "vraciam po kašli"]),
    # categorical: travel in the last 4 weeks (E_204), value = option code
    "E_204=V_1": ("V_1", ["west africa", "guinea", "sierra leone", "liberia", "nigeria"],
                  ["západnej afrik", "západná afrika", "guine", "sierra leone", "libéri", "nigéri"]),
    "E_204=V_5": ("V_5", ["south america", "brazil", "bolivia", "peru", "argentina", "colombia"],
                  ["južnej amerik", "južná amerika", "brazíli", "bolívi", "peru", "argentín", "kolumbi"]),
    "E_204=V_3": ("V_3", ["central america", "mexico", "guatemala", "honduras"],
                  ["strednej amerik", "stredná amerika", "mexik", "guatemal", "hondura"]),
}

NEGATIONS = {"en": ["no ", "not ", "don't ", "do not ", "never ", "without "],
             "sk": ["nemám ", "nemam ", "nie ", "bez ", "nikdy ", "ani "]}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


CLAUSE_BREAK = re.compile(r"[,.;!?]|\b(?:but|ale|len|iba|only)\b")


def match(text: str, data: dict) -> dict:
    """Reference matcher (what the engine's fallback should do): {evidence_id: value}."""
    low = text.lower()
    negs = data["_meta"]["negations"]["en"] + data["_meta"]["negations"]["sk"]
    found = {}
    for key, item in data.items():
        if key == "_meta":
            continue
        for kw in item["keywords_en"] + item["keywords_sk"]:
            i = low.find(kw)
            if i < 0:
                continue
            clause = CLAUSE_BREAK.split(low[:i])[-1]
            before = " ".join(clause.split()[-3:]) + " "
            if any(before.startswith(n) or f" {n}" in f" {before}" for n in negs):
                continue
            found[item["evidence_id"]] = item["value"]
            break
    return found


def build() -> dict:
    out = {"_meta": {
        "match": "lowercase the patient's text, a keyword matches as a plain substring; keys 'E_204=V_x' set E_204 to that value",
        "negations": NEGATIONS,
        "negation_rule": "skip a match if a negation word is among the 3 words before it within the same clause "
                         "(stop at , . ; ! ? and the words 'but', 'ale', 'len', 'iba')",
        "reference_implementation": "scripts/data_free_text_keywords.py: match()",
        "note": "fallback only (no LLM); never use it to rule a symptom out",
    }}
    for key, (value, en, sk) in K.items():
        sk_all = []
        for k in sk:
            for v in (k.lower(), strip_accents(k.lower())):
                if v not in sk_all:
                    sk_all.append(v)
        out[key] = {"evidence_id": key.split("=")[0], "value": value,
                    "keywords_en": [k.lower() for k in en], "keywords_sk": sk_all}
    return out


def validate(data: dict) -> list[str]:
    problems = []
    if EVIDENCES.exists():
        ev = {e["id"]: e for e in json.loads(EVIDENCES.read_text(encoding="utf-8"))}
        for key, item in data.items():
            if key == "_meta":
                continue
            e = ev.get(item["evidence_id"])
            if e is None:
                problems.append(f"{key}: unknown evidence")
            elif item["value"] is True and e["type"] != "binary":
                problems.append(f"{key}: value True but evidence is {e['type']}")
            elif item["value"] is not True and item["value"] not in {o["value"] for o in e["options"]}:
                problems.append(f"{key}: unknown option {item['value']}")
    for key, item in data.items():
        if key == "_meta":
            continue
        for k in item["keywords_en"] + item["keywords_sk"]:
            if len(k) < 4:
                problems.append(f"{key}: keyword '{k}' too short")
    return problems


def main() -> int:
    data = build()
    problems = validate(data)
    for p in problems:
        print("-", p)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    n = sum(len(v["keywords_en"]) + len(v["keywords_sk"]) for k, v in data.items() if k != "_meta")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data) - 1} evidences, {n} keywords, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
