"""Game backend.   Run with:  uvicorn hra.server:app --reload --port 8000
Then open http://localhost:8000  (others can also play via http://<your-IP>:8000
if you run it with --host 0.0.0.0).
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import ai
from .llm import LLM
from .pripady import UROVNE_RADY, akcia, cas_akcie, cas_postupu, cena_postupu, pacient, popis_akcie, verejny_pohlad, vsetky
from .skore import skore_postupu

KOREN = Path(__file__).resolve().parent.parent
HRACI = KOREN / "vysledky" / "hraci.jsonl"
_lock = threading.Lock()

app = FastAPI(title="Dr. House – Nemocnica HalušKóderi")
llm = LLM()


def _p(pid: str) -> dict:
    try:
        return pacient(pid)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/api/info")
def info():
    return {"mock": llm.mock}


@app.get("/api/pacienti")
def zoznam():
    return [{"id": p["id"], "nazov": p["nazov"], "domena": p["domena"], "typ": p["pacient"]["typ"],
             "meno": p["pacient"]["meno"]} for p in vsetky().values()]


@app.get("/api/pacient/{pid}")
def detail(pid: str):
    return verejny_pohlad(_p(pid))


class Akcia(BaseModel):
    pacient: str
    id: str


@app.post("/api/akcia")
def vykonaj(a: Akcia):
    """A prepared question, exam, or archive lookup. Returns the answer / result."""
    p = _p(a.pacient)
    try:
        typ, z = akcia(p, a.id)
    except KeyError as e:
        raise HTTPException(404, str(e)) from e
    sprievod = p.get("sprievod_reakcie", {}).get(a.id)
    if typ == "otazka":
        return {"typ": typ, "id": a.id, "text": z["odpoved"], "nazov": z["otazka"], "cena": 0,
                "cas": cas_akcie(p, a.id), "sprievod": sprievod}
    return {"typ": typ, "id": a.id, "text": z["vysledok"], "nazov": z["nazov"], "cena": z["cena"],
            "cas": cas_akcie(p, a.id), "sprievod": sprievod}


class VolnaOtazka(BaseModel):
    pacient: str
    text: str = Field(max_length=300)


@app.post("/api/otazka")
def volna_otazka(o: VolnaOtazka):
    p = _p(o.pacient)
    out = ai.odpoved_pacienta(p, o.text, llm)
    out["sprievod"] = p.get("sprievod_reakcie", {}).get(out.get("otazka_id"))
    return out


class Porada(BaseModel):
    pacient: str
    doktor: str
    videne: list[str] = []
    hypoteza: str = ""
    uroven: int = 2
    nalez: str | None = None  # id of an inventory action (must be in `videne`) for the doctor to comment on


@app.post("/api/tim")
def porada(r: Porada):
    if r.doktor not in ai.TIM:
        raise HTTPException(404, "Unknown doctor")
    if r.uroven not in UROVNE_RADY:
        raise HTTPException(400, "Consultation level must be 1, 2 or 3")
    p = _p(r.pacient)
    if r.nalez:
        try:
            akcia(p, r.nalez)
        except KeyError as e:
            raise HTTPException(404, str(e)) from e
        if r.nalez not in r.videne:
            raise HTTPException(400, "The finding must be in the inventory (in `videne`)")
    _, cas, body = UROVNE_RADY[r.uroven]
    return {**ai.rada_timu(p, r.doktor, r.videne, r.hypoteza, r.uroven, llm, nalez=r.nalez or None),
            "cas": cas, "trest": body}


class Diagnoza(BaseModel):
    pacient: str
    text: str = Field(max_length=500)
    akcie: list[str] = []
    rady: list[int] = []  # levels of all consultations taken, e.g. [1, 3]
    cas: int = 0           # minutes the player spent (frontend computes this, server verifies the actions at least)
    hrac: str = "anonym"


def _cesta(p: dict, ids: list[str]) -> list[dict]:
    out = []
    for i in ids:
        try:
            typ, z = akcia(p, i)
            out.append({"id": i, "typ": typ, "popis": popis_akcie(p, i), "cena": z.get("cena", 0), "cas": cas_akcie(p, i)})
        except KeyError:
            pass
    return out


@app.post("/api/diagnoza")
def diagnoza(d: Diagnoza):
    p = _p(d.pacient)
    posudok = ai.posud_diagnozu(p, d.text, llm)
    rady = [u for u in d.rady if u in UROVNE_RADY]
    trest = sum(UROVNE_RADY[u][2] for u in rady)
    cas_rad = sum(UROVNE_RADY[u][1] for u in rady)
    ty = skore_postupu(p, d.akcie, posudok["spravne"], trest)

    sup = p["superova_cesta"]
    sup_akcie = [s["id"] for s in sup if s["akcia"] != "diagnoza"]
    sup_ok = bool(sup[-1].get("spravne"))
    opt = p["optimalny_postup"]
    falosne = {v["id"] for v in p["vysetrenia"] if v.get("falosna_stopa")}

    vysledok = {
        "spravne": posudok["spravne"], "komentar": posudok["komentar"],
        "pravda": p["pravda"]["pricina"], "falosna_stopa": p["pravda"]["falosna_stopa"],
        "rozhodujuce": popis_akcie(p, p["pravda"]["rozhodujuce"]) if p["pravda"].get("rozhodujuce") else None,
        "cas_limit": p.get("cas_limit", 120),
        "ty": {**ty, "kroky": len(d.akcie), "cena": cena_postupu(p, d.akcie), "rady": len(rady),
               "cas": cas_postupu(p, d.akcie) + cas_rad,
               "cesta": _cesta(p, d.akcie), "falosne_stopy": len(falosne & set(d.akcie)), "diagnoza": d.text},
        "super": {**skore_postupu(p, sup_akcie, sup_ok), "kroky": len(sup_akcie),
                  "cena": cena_postupu(p, sup_akcie), "cas": cas_postupu(p, sup_akcie),
                  "cesta": _cesta(p, sup_akcie), "spravne": sup_ok,
                  "falosne_stopy": len(falosne & set(sup_akcie)), "diagnoza": sup[-1].get("text", "")},
        "optimum": {"kroky": len(opt), "cena": cena_postupu(p, opt), "cas": cas_postupu(p, opt), "cesta": _cesta(p, opt)},
    }
    zaznam = {"cas": datetime.now().isoformat(timespec="seconds"), "hrac": d.hrac[:30], "pacient": p["id"],
              "spravne": posudok["spravne"], "body": ty["body"], "kroky": len(d.akcie), "rady": len(rady),
              "falosne_stopy": vysledok["ty"]["falosne_stopy"]}
    HRACI.parent.mkdir(exist_ok=True)
    with _lock, HRACI.open("a", encoding="utf-8") as f:
        f.write(json.dumps(zaznam, ensure_ascii=False) + "\n")
    return vysledok


def _hry() -> list[dict]:
    if not HRACI.exists():
        return []
    return [json.loads(r) for r in HRACI.read_text(encoding="utf-8").splitlines() if r.strip()]


@app.get("/api/rebricek")
def rebricek():
    return sorted(_hry(), key=lambda h: -h["body"])[:20]


@app.get("/api/statistiky")
def statistiky():
    hry = _hry()

    def pct(xs):
        return round(100 * sum(xs) / len(xs)) if xs else None

    return {
        "hier": len(hry),
        "spravne_pct": pct([h["spravne"] for h in hry]),
        "s_timom_pct": pct([h["spravne"] for h in hry if h["rady"] > 0]),
        "bez_timu_pct": pct([h["spravne"] for h in hry if h["rady"] == 0]),
        "falosna_stopa_pct": pct([h["falosne_stopy"] > 0 for h in hry]),
        "ai_spravne_pct": pct([bool(p["superova_cesta"][-1].get("spravne")) for p in vsetky().values()]),
    }


WEB = KOREN / "web"
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")
