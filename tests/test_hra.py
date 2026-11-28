"""Game tests. Run in MOCK mode (no API key):  python -m pytest"""

import json

import pytest
from fastapi.testclient import TestClient

from hra import ai, autopilot, pripady
from hra.pripady import akcia, cena_postupu, norm, verejny_pohlad, vsetky
from hra.skore import vypocitaj


@pytest.fixture(autouse=True)
def bez_kluca(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")


@pytest.fixture
def klient(tmp_path, monkeypatch):
    from hra import server
    monkeypatch.setattr(server, "HRACI", tmp_path / "hraci.jsonl")
    server.llm.mock = True
    return TestClient(server.app)


# ---------------------------------------------------------------- patients
def test_pacienti_su_platni():
    ps = vsetky()
    assert len(ps) >= 3
    for p in ps.values():
        assert {"id", "nazov", "domena", "pacient", "otazky", "vysetrenia",
                "optimalny_postup", "superova_cesta", "pravda"} <= p.keys(), p["id"]
        assert {"meno", "typ", "uvod", "karta"} <= p["pacient"].keys()
        ids = [o["id"] for o in p["otazky"]] + [v["id"] for v in p["vysetrenia"]]
        assert len(ids) == len(set(ids)), f"duplicate id in {p['id']}"
        for v in p["vysetrenia"]:
            assert v["miestnost"] in ("vysetrovna", "archiv") and v["cena"] >= 0
        for i in p["optimalny_postup"]:
            akcia(p, i)  # exists
        assert p["superova_cesta"][-1]["akcia"] == "diagnoza"
        for s in p["superova_cesta"][:-1]:
            akcia(p, s["id"])
        assert p["pravda"]["kluc_slova"]
        if p["pravda"].get("rozhodujuce"):
            akcia(p, p["pravda"]["rozhodujuce"])


def test_verejny_pohlad_neprezradi_nic():
    for p in vsetky().values():
        txt = str(verejny_pohlad(p))
        assert p["pravda"]["pricina"] not in txt
        assert p["superova_cesta"][-1].get("text", "@@") not in txt
        for v in p["vysetrenia"]:
            assert v["vysledok"] not in txt
        for o in p["otazky"]:
            assert o["odpoved"] not in txt
        # super[].popis goes to the game BEFORE the player examines anything - it must not reveal
        # a keyword of the truth, except for what's already public elsewhere (e.g. in an exam's name/description)
        verejne = " ".join(v["nazov"] + " " + v.get("popis", "") for v in p["vysetrenia"])
        verejne += " " + " ".join(o["otazka"] for o in p["otazky"])
        n_verejne = norm(verejne)
        n_popisy = norm(" ".join(s.get("popis", "") for s in p["superova_cesta"]))
        for k in p["pravda"]["kluc_slova"]:
            if norm(k) in n_verejne:
                continue  # already visible elsewhere (e.g. in the exam catalog), not new information
            assert norm(k) not in n_popisy, f"{p['id']}: rival's step description reveals keyword {k!r}"


def test_pravda_sa_nedostane_k_pacientovi_ani_timu():
    for p in vsetky().values():
        assert ai.prompt_neobsahuje_pravdu(p)


def _pacient_zaklad(**vysetrenia_extra) -> dict:
    vysetrenie = {"id": "v1", "nazov": "Test", "miestnost": "vysetrovna", "cena": 10,
                  "cas": 5, "popis": "p", "vysledok": "r", **vysetrenia_extra}
    return {
        "id": "p1", "nazov": "P", "domena": "test",
        "pacient": {"meno": "A", "typ": "clovek", "uvod": "", "karta": []},
        "otazky": [], "vysetrenia": [vysetrenie],
        "optimalny_postup": [], "superova_cesta": [],
        "pravda": {"pricina": "", "falosna_stopa": "", "kluc_slova": []},
    }


def test_prop_sa_dostane_do_verejneho_pohladu():
    vp = verejny_pohlad(_pacient_zaklad(prop="termokamera"))
    assert vp["vysetrenia"][0]["prop"] == "termokamera"


def test_prop_je_volitelne():
    vp = verejny_pohlad(_pacient_zaklad())
    assert "prop" not in vp["vysetrenia"][0]


def test_povaha_a_nevie_v_prompte_pacienta():
    p = pripady.pacient("pacientka-unava")
    ctx = ai._pacient_kontext(p)
    assert p["povaha"] in ctx
    assert p["nevie"][0] in ctx


def test_mock_odpoved_neviem_pouziva_hlasky():
    p = pripady.pacient("pacientka-unava")
    out = ai.odpoved_pacienta(p, "Aký je najobľúbenejší film vesmírneho piráta?")
    hlasky_typu = ai._hlasky()["pacient_nevie"]["clovek"]
    assert out["odpoved"] in hlasky_typu
    assert out["otazka_id"] is None


def test_sprievod_reakcia_cez_api(klient):
    p = pripady.pacient("pacientka-unava")
    reakcie = p.get("sprievod_reakcie", {})
    aid = next(iter(reakcie))
    r = klient.post("/api/akcia", json={"pacient": "pacientka-unava", "id": aid}).json()
    assert r["sprievod"] == reakcie[aid]
    volna_id = next((o["id"] for o in p["otazky"] + p["vysetrenia"] if o["id"] not in reakcie), None)
    if volna_id:
        r2 = klient.post("/api/akcia", json={"pacient": "pacientka-unava", "id": volna_id}).json()
        assert r2["sprievod"] is None


def _ciele_na_mape() -> set[str]:
    koren = pripady.PRIECINOK.parent.parent
    mapa = json.loads((koren / "web" / "mapa" / "nemocnica.json").read_text(encoding="utf-8"))

    def objekty(layers):
        out = []
        for l in layers:
            if l.get("type") == "objectgroup":
                out += l.get("objects", [])
            if "layers" in l:
                out += objekty(l["layers"])
        return out

    return {p["value"] for o in objekty(mapa["layers"]) for p in o.get("properties", []) if p["name"] == "ciel"}


def test_prop_sedi_s_mapou_a_hlaskami():
    koren = pripady.PRIECINOK.parent.parent
    hlasky = json.loads((koren / "web" / "texty" / "hlasky.json").read_text(encoding="utf-8"))
    pristroje = set(hlasky.get("pristroje", {})) - {"_info"}
    ciele = _ciele_na_mape()
    for p in vsetky().values():
        for v in p["vysetrenia"]:
            if "prop" in v:
                assert v["prop"] in ciele, f"{p['id']}: prop {v['prop']!r} is not on the map"
                assert v["prop"] in pristroje, f"{p['id']}: prop {v['prop']!r} missing from hlasky.json -> pristroje"


def test_data_ai_ma_prednost_pred_pacientom(tmp_path, monkeypatch):
    pac_dir, ai_dir = tmp_path / "pacienti", tmp_path / "ai"
    pac_dir.mkdir()
    ai_dir.mkdir()
    (pac_dir / "p1.json").write_text(json.dumps({
        **_pacient_zaklad(),
        "optimalny_postup": ["stary"],
        "superova_cesta": [{"akcia": "diagnoza", "text": "stare", "spravne": False, "istota": 0.3}],
    }), encoding="utf-8")
    (ai_dir / "p1.json").write_text(json.dumps({
        "optimalny_postup": ["novy"],
        "superova_cesta": [{"akcia": "diagnoza", "text": "nove", "spravne": True, "istota": 1.0}],
    }), encoding="utf-8")
    monkeypatch.setattr(pripady, "PRIECINOK", pac_dir)
    monkeypatch.setattr(pripady, "PRIECINOK_AI", ai_dir)
    pripady._vsetky_cache.cache_clear()
    p = pripady.vsetky()["p1"]
    assert p["optimalny_postup"] == ["novy"]
    assert p["superova_cesta"][0]["text"] == "nove"
    pripady._vsetky_cache.cache_clear()  # don't affect other tests


# ---------------------------------------------------------------- scoring
def test_skore():
    assert vypocitaj(True, 3, 100, 0, 3, 100)["body"] == 1000
    assert vypocitaj(True, 6, 100, 0, 3, 100)["rozpis"]["kroky"] == 150
    assert vypocitaj(False, 1, 10, 0, 3, 100)["body"] == 0
    assert vypocitaj(True, 3, 100, 45, 3, 100)["body"] == 955
    assert vypocitaj(True, 3, 100, 0, 3, 100)["znamka"] == "S"


def test_optimum_ma_plny_pocet_bodov():
    from hra.skore import skore_postupu
    for p in vsetky().values():
        assert skore_postupu(p, p["optimalny_postup"], True)["body"] == 1000


# ---------------------------------------------------------------- server
def test_cela_hra_cez_api(klient):
    pid = klient.get("/api/pacienti").json()[0]["id"]
    p = klient.get(f"/api/pacient/{pid}").json()
    prva = p["otazky"][0]["id"]
    r = klient.post("/api/akcia", json={"pacient": pid, "id": prva}).json()
    assert r["typ"] == "otazka" and r["text"]
    assert klient.post("/api/otazka", json={"pacient": pid, "text": "Has anything changed recently?"}).json()["odpoved"]
    for u in (1, 2, 3):
        r = klient.post("/api/tim", json={"pacient": pid, "doktor": "skeptik", "videne": [prva], "uroven": u}).json()
        assert r["rada"] and r["cas"] > 0 and r["trest"] > 0
    assert klient.post("/api/tim", json={"pacient": pid, "doktor": "skeptik", "uroven": 9}).status_code == 400
    v = klient.post("/api/diagnoza", json={"pacient": pid, "text": "i dont know", "akcie": [prva], "rady": [1, 3]}).json()
    assert v["ty"]["rady"] == 2 and v["ty"]["cas"] > 0
    assert v["spravne"] is False and v["ty"]["body"] == 0
    assert {"ty", "super", "optimum", "pravda"} <= v.keys()
    assert klient.get("/api/statistiky").json()["hier"] == 1


def test_spravna_diagnoza_optimalnym_postupom(klient):
    for p in vsetky().values():
        text = " ".join(p["pravda"]["kluc_slova"])
        v = klient.post("/api/diagnoza", json={"pacient": p["id"], "text": text, "akcie": p["optimalny_postup"]}).json()
        assert v["spravne"] and v["ty"]["body"] == 1000, p["id"]
        assert v["optimum"]["cas"] <= v["cas_limit"], f"optimum sa nezmestí do časového limitu: {p['id']}"


def test_index(klient):
    assert "HalušKóderi Hospital" in klient.get("/").text
    assert klient.get("/static/hra.js").status_code == 200


# ---------------------------------------------------------------- rival (with a fake LLM)
class FalosneLLM:
    """Simulates a model: first goes through the given steps, then makes the correct diagnosis."""
    mock = False

    def __init__(self, p, kroky: list[str]):
        self.p, self.kroky, self.krok = p, kroky, 0

    def json(self, rola, system, user, temperature=0.3):
        if rola == "sudca":
            return {"spravne": "harmonic" in user.split("Player's diagnosis:")[-1], "komentar": ""}
        assert self.p["pravda"]["pricina"] not in user, "the rival must not see the truth"
        if self.krok < len(self.kroky):
            aid = self.kroky[self.krok]
            self.krok += 1
            return {"akcia": akcia(self.p, aid)[0], "id": aid, "hypoteza": "harmonics", "istota": 0.5 * self.krok}
        return {"akcia": "diagnoza", "diagnoza": "harmonics in the neutral conductor"}


def test_super_rieši_krok_po_kroku():
    p = vsetky()["rozvadzac-rp2"]
    kroky = p["optimalny_postup"][:2] or [p["vysetrenia"][0]["id"]]
    cesta = autopilot.zahraj_supera(p, FalosneLLM(p, kroky))
    assert [c.get("id") for c in cesta[:-1]] == kroky
    assert cesta[-1]["akcia"] == "diagnoza" and cesta[-1]["spravne"]
    assert cena_postupu(p, p["optimalny_postup"]) > 0


# ---------------------------------------------------------------- show the doctor a finding
class ZachytLLM:
    """Fake model (mock=False) that remembers the prompt."""
    mock = False

    def __init__(self):
        self.prompty = []

    def json(self, rola, system, user, temperature=0.3):
        self.prompty.append(system + "\n" + user)
        return {"rada": "ok"}


def test_nalez_je_v_prompte_bez_pravdy():
    for p in vsetky().values():
        for v in p["vysetrenia"]:
            llm = ZachytLLM()
            out = ai.rada_timu(p, "skeptik", [v["id"]], "", 2, llm, nalez=v["id"])
            prompt = llm.prompty[-1]
            assert out["nalez"] == v["id"]
            assert "FINDING THE DOCTOR IS SHOWING YOU" in prompt and v["vysledok"] in prompt
            assert p["pravda"]["pricina"] not in prompt
            assert p["pravda"]["falosna_stopa"] not in prompt


def test_nalez_cez_api(klient):
    p = next(iter(vsetky().values()))
    v = p["vysetrenia"][0]["id"]
    r = klient.post("/api/tim", json={"pacient": p["id"], "doktor": "detektiv", "videne": [v], "nalez": v})
    assert r.status_code == 200 and r.json()["nalez"] == v and r.json()["rada"]
    # a finding outside the inventory, or one that doesn't exist
    assert klient.post("/api/tim", json={"pacient": p["id"], "doktor": "detektiv", "videne": [], "nalez": v}).status_code == 400
    assert klient.post("/api/tim", json={"pacient": p["id"], "doktor": "detektiv", "videne": ["xx"], "nalez": "xx"}).status_code == 404
    # without a finding it works as before
    assert klient.post("/api/tim", json={"pacient": p["id"], "doktor": "detektiv"}).json()["nalez"] is None
