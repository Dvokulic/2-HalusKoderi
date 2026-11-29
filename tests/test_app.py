import sqlite3
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.main import create_app
from app.security import COOKIE_NAME
from engine import core, mock, model_data


def register(client, email="patient@example.test", role="patient", lang="sk"):
    body = {
        "email": email, "password": "fictional-demo-password", "role": role, "lang": lang,
    }
    if role == "patient":
        body.update(first_name="Test", last_name="Patient")
        body["patient_profile"] = {"age": 30, "sex": "F", "weight_kg": 60}
    response = client.post("/api/register", json=body)
    assert response.status_code == 201
    return response


def test_authenticated_interview_history_and_share(tmp_path):
    db_path = tmp_path / "demo.db"
    app = create_app(db_path, engine=mock)
    with TestClient(app) as patient, TestClient(app) as doctor:
        assert patient.post("/api/sessions").status_code == 401
        registration = register(patient)
        cookie = registration.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=lax" in cookie
        register(doctor, "doctor@example.test", role="doctor", lang="en")
        assert doctor.post("/api/sessions").status_code == 403

        session = patient.post("/api/sessions", json={"age": 32, "sex": "F"}).json()
        case_id = session["session_id"]
        assert "horúčku" in session["question"]["text"]
        for evidence, value in (("fever", True), ("cough", None), ("chest_pain", False), ("onset", "gradual")):
            response = patient.post(f"/api/sessions/{case_id}/answer?lang=en",
                                    json={"evidence_id": evidence, "value": value})
            assert response.status_code == 200, response.text
        assert response.json()["progress"] == {"answered": 4, "done": True}
        assert patient.get(f"/api/sessions/{case_id}/result").json()["mock"] is True
        assert len(patient.get("/api/history").json()[0]["timeline"]) == 4

        code = patient.post(f"/api/sessions/{case_id}/share").json()["code"]
        assert patient.post(f"/api/sessions/{case_id}/share").json()["code"] == code
        assert patient.get(f"/api/doctor/case/{code}").status_code == 403
        report = doctor.get(f"/api/doctor/case/{code}").json()
        assert report["profile"] == {"age": 32, "sex": "F"}
        assert report["top"][0]["name"] == "Influenza"
        assert doctor.post(f"/api/doctor/case/{code}/findings",
                           json={"evidence_id": "fever", "value": True}).status_code == 200
        assert patient.get("/api/history").json()[0]["timeline"][-1]["kind"] == "finding"
        assert patient.post(f"/api/sessions/{case_id}/change",
                            json={"text": "A new synthetic symptom"}).status_code == 200

        with sqlite3.connect(db_path) as db:
            stored = db.execute("SELECT password_hash FROM users WHERE email = 'patient@example.test'").fetchone()[0]
            token_hashes = db.execute("SELECT token_hash FROM login_sessions").fetchall()
        assert "fictional-demo-password" not in stored and ":" in stored
        assert (patient.cookies[COOKIE_NAME],) not in token_hashes
        assert patient.post("/api/logout").status_code == 204
        assert patient.get("/api/me").status_code == 401
        assert patient.post("/api/login", json={
            "email": "patient@example.test", "password": "fictional-demo-password",
        }).status_code == 200


def test_optional_weight_and_pregnancy_are_session_data_visible_to_authorized_clinicians(tmp_path):
    with TestClient(create_app(tmp_path / "demo.db", engine=mock)) as patient, \
         TestClient(create_app(tmp_path / "demo.db", engine=mock)) as doctor:
        register(patient)
        register(doctor, "doctor@example.test", role="doctor")
        for weight in (0, -1, True, "70", [], {}):
            assert patient.post("/api/sessions", json={"weight_kg": weight}).status_code == 422
        for field in ("age", "weight_kg"):
            for raw_value in ("1e999", "-1e999", "NaN"):
                response = patient.post("/api/sessions", content=f'{{"{field}": {raw_value}}}',
                                        headers={"Content-Type": "application/json"})
                assert response.status_code == 422
        assert patient.post("/api/sessions", json={"pregnancy_status": "maybe"}).status_code == 422
        assert patient.patch("/api/me", json={"patient_profile": {}}).status_code == 200

        for profile in ({}, {"age": 30, "sex": "F"},
                        {"sex": "F", "weight_kg": 63.5, "pregnancy_status": "unknown"},
                        {"weight_kg": 65, "pregnancy_status": "yes"}, {"pregnancy_status": "no"}):
            started = patient.post("/api/sessions", json=profile)
            assert started.status_code == 201, started.text
            path = f"/api/sessions/{started.json()['session_id']}"
            code = patient.post(path + "/share").json()["code"]
            report_path = f"/api/doctor/case/{code}"
            assert patient.get(report_path).status_code == 403
            assert doctor.get(report_path).json()["profile"] == profile


def test_account_onboarding_persists_across_logins_and_preserves_case_snapshots(tmp_path):
    db_path = tmp_path / "demo.db"
    app = create_app(db_path, engine=mock)
    with TestClient(app) as patient, TestClient(app) as second_device, TestClient(app) as doctor:
        register(patient)
        with sqlite3.connect(db_path) as db:
            db.execute("UPDATE users SET patient_profile = NULL WHERE email = 'patient@example.test'")
        assert register(doctor, "doctor@example.test", role="doctor").json().get("patient_profile") is None
        assert second_device.get("/api/me").status_code == 401
        assert doctor.patch("/api/me", json={"patient_profile": {}}).status_code == 403
        assert patient.patch("/api/me", json={"patient_profile": {"weight_kg": -1}}).status_code == 422
        assert patient.patch("/api/me", json={}).status_code == 422
        assert patient.patch("/api/me", json={"lang": None}).status_code == 422
        assert patient.get("/api/me").json()["patient_profile"] is None
        assert patient.patch("/api/me", json={"patient_profile": {}}).json()["patient_profile"] == {}

        credentials = {"email": "patient@example.test", "password": "fictional-demo-password"}
        assert second_device.post("/api/login", json=credentials).json()["patient_profile"] == {}
        profile = {"age": 31, "sex": "F", "weight_kg": 60.5, "pregnancy_status": "unknown"}
        assert second_device.patch("/api/me", json={"patient_profile": profile}).json()["patient_profile"] == profile
        assert patient.patch("/api/me?lang=en", json={"lang": "en"}).json()["patient_profile"] == profile

        created = patient.post("/api/sessions", json={"description": "Synthetic opening"}).json()
        shared = patient.post(f"/api/sessions/{created['session_id']}/share").json()
        report_path = f"/api/doctor/case/{shared['code']}"
        assert doctor.get(report_path).json()["profile"] == profile
        replacement = {"age": 32}
        assert patient.patch("/api/me", json={"patient_profile": replacement}).json()["lang"] == "en"
        assert second_device.get("/api/me").json()["patient_profile"] == replacement
        assert doctor.get(report_path).json()["profile"] == profile


def test_patient_signup_requires_profile_fields_and_restricts_pregnancy(tmp_path):
    with TestClient(create_app(tmp_path / "demo.db", engine=mock)) as client:
        body = {"email": "new-patient@example.test", "password": "fictional-demo-password",
                "first_name": "Test", "last_name": "Patient"}
        complete = {"age": 32, "sex": "F", "weight_kg": 61.5}
        for field in ("first_name", "last_name"):
            without_name = {key: value for key, value in body.items() if key != field}
            assert client.post("/api/register", json={**without_name, "patient_profile": complete}).status_code == 422
        assert client.post("/api/register", json=body).status_code == 422
        for field in complete:
            profile = {key: value for key, value in complete.items() if key != field}
            assert client.post("/api/register", json={**body, "patient_profile": profile}).status_code == 422
        for profile in ({**complete, "weight_kg": 0}, {**complete, "sex": "M", "pregnancy_status": "unknown"},
                        {**complete, "age": True}):
            assert client.post("/api/register", json={**body, "patient_profile": profile}).status_code == 422
        registered = client.post("/api/register", json={**body, "patient_profile": complete})
        assert registered.status_code == 201 and registered.json()["patient_profile"] == complete
        assert client.patch("/api/me", json={"patient_profile": {"sex": "M", "pregnancy_status": "no"}}).status_code == 422
        assert client.get("/api/me").json()["patient_profile"] == complete


def test_patient_history_orders_in_same_second_and_upgrades_old_schema(tmp_path):
    db_path = tmp_path / "demo.db"
    with sqlite3.connect(db_path) as db:
        db.execute("""
            CREATE TABLE sessions (
                id TEXT PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES users(id),
                state TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
    with TestClient(create_app(db_path, engine=mock)) as patient:
        register(patient)
        older = patient.post("/api/sessions").json()["session_id"]
        newer = patient.post("/api/sessions").json()["session_id"]
        assert [entry["session_id"] for entry in patient.get("/api/history").json()] == [newer, older]
        with sqlite3.connect(db_path) as db:
            db.executescript("""
                UPDATE sessions SET updated_at = '2026-01-01 12:00:00';
                CREATE TRIGGER fixed_session_timestamp AFTER UPDATE OF state ON sessions BEGIN
                    UPDATE sessions SET updated_at = '2026-01-01 12:00:00' WHERE id = NEW.id;
                END;
            """)
        assert patient.post(f"/api/sessions/{older}/change", json={"text": "Synthetic update"}).status_code == 200
        history = patient.get("/api/history").json()
        assert [entry["session_id"] for entry in history] == [older, newer]
        assert history[0]["updated_at"] == history[1]["updated_at"]


def test_multi_select_requires_a_value_or_explicit_unknown(tmp_path, monkeypatch):
    def next_question(state):
        if "choice" in state["answers"]:
            return None
        return {"id": "choice", "type": "multi", "text": "Synthetic choices",
                "options": [{"value": "a", "label": "Option A"}, {"value": "b", "label": "Option B"}]}

    monkeypatch.setattr(mock, "next_question", next_question)
    with TestClient(create_app(tmp_path / "demo.db", engine=mock)) as patient:
        register(patient)
        case = patient.post("/api/sessions").json()
        path = f"/api/sessions/{case['session_id']}/answer"
        assert patient.post(path, json={"evidence_id": "choice"}).status_code == 422
        assert patient.post(path, json={"evidence_id": "choice", "value": []}).status_code == 422
        history = patient.get("/api/history").json()[0]
        assert history["timeline"] == [] and history["question"]["id"] == "choice"
        accepted = patient.post(path, json={"evidence_id": "choice", "value": None})
        assert accepted.status_code == 200 and accepted.json()["progress"]["done"]


def test_clinician_history_records_only_successful_visits_per_account(tmp_path):
    db_path = tmp_path / "demo.db"
    app = create_app(db_path, engine=mock)
    history_path = "/api/doctor/history"
    with TestClient(app) as patient, TestClient(app) as doctor, TestClient(app) as other_doctor:
        assert other_doctor.get(history_path).status_code == 401
        register(patient)
        register(doctor, "doctor@example.test", role="doctor")
        register(other_doctor, "other-doctor@example.test", role="doctor")
        assert patient.get(history_path).status_code == 403
        assert doctor.get(history_path).json() == []
        assert other_doctor.get(history_path).json() == []
        assert doctor.get("/api/doctor/case/INVALID").status_code == 404
        assert doctor.get(history_path).json() == []

        first = patient.post("/api/sessions").json()["session_id"]
        second = patient.post("/api/sessions").json()["session_id"]
        first_code = patient.post(f"/api/sessions/{first}/share").json()["code"]
        second_code = patient.post(f"/api/sessions/{second}/share").json()["code"]
        assert doctor.get(f"/api/doctor/case/{first_code.lower()}").json()["session_id"] == first
        assert doctor.get(f"/api/doctor/case/{second_code}").json()["session_id"] == second
        assert [item["session_id"] for item in doctor.get(history_path).json()] == [second, first]
        assert other_doctor.get(history_path).json() == []
        assert other_doctor.get(f"/api/doctor/case/{second_code}").status_code == 200
        other_history = other_doctor.get(history_path).json()
        assert [item["session_id"] for item in other_history] == [second]

        previous_visit = "2000-01-01T00:00:00.000Z"
        with sqlite3.connect(db_path) as db:
            db.execute("UPDATE clinician_visits SET last_opened_at = ? WHERE session_id = ?", (previous_visit, first))
        assert doctor.get(f"/api/doctor/case/{first_code}").status_code == 200
        response = doctor.get(history_path)
        assert response.headers["cache-control"] == "no-store"
        history = response.json()
        assert [item["session_id"] for item in history] == [first, second]
        assert history[0] == {"session_id": first, "code": first_code, "last_opened_at": history[0]["last_opened_at"]}
        assert history[0]["last_opened_at"].endswith("Z") and history[0]["last_opened_at"] > previous_visit
        assert other_doctor.get(history_path).json() == other_history

        with sqlite3.connect(db_path) as db:
            db.execute("DELETE FROM shares WHERE code = ?", (first_code,))
        assert [item["session_id"] for item in doctor.get(history_path).json()] == [second]
        assert doctor.get(f"/api/doctor/case/{first_code}").status_code == 404


def test_shares_expire_and_revocation_does_not_leak_replacement_codes(tmp_path):
    db_path = tmp_path / "demo.db"
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE shares (code TEXT PRIMARY KEY, session_id TEXT UNIQUE NOT NULL REFERENCES sessions(id))")
    with TestClient(create_app(db_path, engine=mock)) as patient, TestClient(create_app(db_path, engine=mock)) as doctor:
        register(patient)
        register(doctor, "doctor@example.test", role="doctor")
        case_id = patient.post("/api/sessions").json()["session_id"]
        share_path = f"/api/sessions/{case_id}/share"
        assert patient.get(share_path).json() is None
        original = patient.post(share_path).json()
        assert original["expires_at"] > 0
        assert patient.get(share_path).json() == original == patient.post(share_path).json()
        report_path = f"/api/doctor/case/{original['code']}"
        assert doctor.get(report_path).status_code == 200
        assert doctor.get("/api/doctor/history").json()[0]["code"] == original["code"]
        assert doctor.delete(share_path).status_code == 403

        with sqlite3.connect(db_path) as db:
            db.execute("UPDATE shares SET expires_at = 0 WHERE session_id = ?", (case_id,))
        assert patient.get(share_path).json() is None
        assert doctor.get(report_path).status_code == 404
        assert doctor.post(report_path + "/findings", json={"text": "Synthetic note"}).status_code == 404
        assert doctor.get("/api/doctor/history").json() == []

        replacement = patient.post(share_path).json()
        assert replacement["code"] != original["code"]
        assert doctor.get("/api/doctor/history").json() == []
        replacement_path = f"/api/doctor/case/{replacement['code']}"
        assert doctor.get(replacement_path).status_code == 200
        assert patient.delete(share_path).status_code == 204
        assert patient.delete(share_path).status_code == 204
        assert doctor.get(replacement_path).status_code == 404
        assert doctor.get("/api/doctor/history").json() == []
        assert patient.get(f"/api/sessions/{case_id}/result").status_code == 200


def test_cookie_security_uses_trusted_proxy_scheme_or_deploy_override(tmp_path, monkeypatch):
    monkeypatch.delenv("HOSPITAL_SECURE_COOKIES", raising=False)
    app = create_app(tmp_path / "demo.db", engine=mock)
    proxied = ProxyHeadersMiddleware(app, trusted_hosts=["127.0.0.1"])
    with TestClient(proxied, client=("127.0.0.1", 1234), headers={"X-Forwarded-Proto": "https"}) as client:
        assert "; secure" in register(client, "trusted@example.test").headers["set-cookie"].lower()
    with TestClient(proxied, client=("198.51.100.1", 1234), headers={"X-Forwarded-Proto": "https"}) as client:
        assert "; secure" not in register(client, "untrusted@example.test").headers["set-cookie"].lower()
        monkeypatch.setenv("HOSPITAL_SECURE_COOKIES", "1")
        assert "; secure" in register(client, "forced@example.test").headers["set-cookie"].lower()


def test_synthetic_red_flag_stops_questions_and_hides_routine_result(tmp_path):
    app = create_app(tmp_path / "demo.db", engine=mock)
    with TestClient(app) as patient, TestClient(app) as stranger:
        register(patient, lang="en")
        register(stranger, "stranger@example.test")
        case_id = patient.post("/api/sessions").json()["session_id"]
        path = f"/api/sessions/{case_id}"
        assert stranger.get(path + "/result").status_code == 404
        assert stranger.post(path + "/share").status_code == 404
        assert patient.post(path + "/answer", json={"evidence_id": "onset", "value": "sudden"}).status_code == 409
        for evidence, value in (("fever", False), ("cough", False), ("chest_pain", True), ("onset", "sudden")):
            response = patient.post(path + "/answer", json={"evidence_id": evidence, "value": value})
            assert response.status_code == 200
        assert response.json()["question"] is None
        result = patient.get(path + "/result").json()
        assert result["triage"] == "112" and result["red_flag"]
        assert not result["top"] and not result["advice"] and result["checkback_days"] is None
        assert result["refine_by"] == []
        assert result["confidence_level"] is None and result["no_confident_match"] is None
        assert patient.post(path + "/answer", json={"text": "demo"}).status_code == 409


def test_opening_description_seeds_questions_once_and_bypasses_them_when_urgent(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path / "missing-model")
    monkeypatch.setattr(core, "_get_llm", lambda: SimpleNamespace(mock=True))
    app = create_app(tmp_path / "demo.db")
    with TestClient(app) as patient, TestClient(app) as doctor:
        register(patient)
        register(doctor, "doctor@example.test", role="doctor")
        assert patient.post("/api/sessions", json={"description": "   "}).status_code == 422
        assert patient.get("/api/history").json() == []

        payload = {"age": 32, "description": "  Mám horúčku a kašeľ.  ", "request_id": str(uuid4())}
        started = patient.post("/api/sessions", json=payload)
        assert started.status_code == 201, started.text
        case = started.json()
        assert case["progress"] == {"answered": 2, "done": False}
        assert case["question"]["id"] not in {"fever", "cough"}
        assert patient.post("/api/sessions", json=payload).json() == case
        path = f"/api/sessions/{case['session_id']}"
        code = patient.post(path + "/share").json()["code"]
        report = doctor.get(f"/api/doctor/case/{code}").json()
        assert report["profile"] == {"age": 32}
        assert report["answers"] == {"fever": True, "cough": True}
        assert len(report["timeline"]) == 1
        assert report["timeline"][0]["text"] == "Mám horúčku a kašeľ."
        assert len(patient.get("/api/history").json()) == 1

        urgent = patient.post("/api/sessions?lang=en", json={"description": "Chest pain and short of breath."})
        assert urgent.status_code == 201, urgent.text
        case = urgent.json()
        assert case["question"] is None and case["progress"]["done"]
        result = patient.get(f"/api/sessions/{case['session_id']}/result?lang=en").json()
        assert result["triage"] == "112" and result["red_flag"]
        assert result["red_flag_source_url"] == model_data.load_model().red_flags[0]["source_url"]


def test_core_interview_skips_full_results_and_stops_on_any_triggered_rule(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path / "missing-model")
    model = model_data.load_model()
    emergency, critical = model.red_flags
    model = replace(model, red_flags=[{**emergency, "then": "emergency"}, critical])
    monkeypatch.setattr(core, "load_model", lambda: model)
    monkeypatch.setattr(core, "_get_llm", lambda: SimpleNamespace(mock=True))
    original_result = core.result
    result_calls = []

    def count_result(state):
        result_calls.append(state)
        return original_result(state)

    monkeypatch.setattr(core, "result", count_result)
    with TestClient(create_app(tmp_path / "demo.db")) as patient:
        register(patient, lang="en")
        case = patient.post("/api/sessions").json()
        path = f"/api/sessions/{case['session_id']}"
        answered = patient.post(path + "/answer", json={"evidence_id": case["question"]["id"], "value": None})
        assert answered.status_code == 200, answered.text

        urgent = patient.post("/api/sessions", json={"description": "Chest pain and short of breath."}).json()
        urgent_path = f"/api/sessions/{urgent['session_id']}"
        engine_state = core.free_text(core.new_session({}, "en"), "Chest pain and short of breath.")
        assert core.next_question(engine_state)["id"] == "onset"
        assert urgent["question"] is None and urgent["progress"]["done"]
        assert patient.get("/api/history").status_code == 200
        assert patient.post(urgent_path + "/answer", json={"text": "Synthetic follow-up"}).status_code == 409
        assert result_calls == []

        result = patient.get(urgent_path + "/result").json()
        assert result["triage"] == "emergency" and result["red_flag"]
        assert len(result_calls) == 1


def test_typed_option_answers_only_accept_unambiguous_active_values(tmp_path, monkeypatch):
    options = {
        "en": [("left", "shoulder(L)"), ("right", "shoulder(R)"), ("neck", "neck")],
        "sk": [("left", "rameno (vľavo)"), ("right", "rameno (vpravo)"), ("neck", "krk")],
    }

    def next_question(state):
        if "radiation" not in state["answers"]:
            return {"id": "radiation", "type": "multi", "text": "Synthetic options",
                    "options": [{"value": value, "label": label} for value, label in options[state["lang"]]]}
        if "intensity" not in state["answers"]:
            return {"id": "intensity", "type": "categorical", "text": "Synthetic scale",
                    "options": [{"value": str(number), "label": str(number)} for number in range(11)]}
        return None

    monkeypatch.setattr(mock, "next_question", next_question)
    with TestClient(create_app(tmp_path / "demo.db", engine=mock)) as patient:
        register(patient)
        for lang, text in (("en", "left shoulder and neck"), ("sk", "Rameno vlavo, krk")):
            case = patient.post(f"/api/sessions?lang={lang}").json()
            path = f"/api/sessions/{case['session_id']}/answer?lang={lang}"
            assert patient.post(path, json={"evidence_id": "intensity", "text": "3"}).status_code == 409
            for unmatched in ("shoulder", "neck, somewhere else"):
                response = patient.post(path, json={"evidence_id": "radiation", "text": unmatched})
                assert response.status_code == 422
                assert response.json()["detail"] == "answer_needs_clarification"
            current = patient.get("/api/history").json()[0]
            assert current["timeline"] == [] and current["question"]["id"] == "radiation"

            response = patient.post(path, json={"evidence_id": "radiation", "text": text})
            assert response.status_code == 200, response.text
            assert response.json()["question"]["id"] == "intensity"
            response = patient.post(path, json={"evidence_id": "intensity", "text": " 3 "})
            assert response.status_code == 200 and response.json()["question"] is None
            timeline = patient.get("/api/history").json()[0]["timeline"]
            assert [(entry["text"], entry["value"]) for entry in timeline] == [(text, ["left", "neck"]), ("3", "3")]


def test_typed_options_use_slovak_aliases_and_the_core_resolver(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path / "missing-model")
    raw_options = [
        {"value": "V_194", "label_en": "shoulder(R)", "label_sk": "rameno (vpravo)"},
        {"value": "V_195", "label_en": "shoulder(L)", "label_sk": "rameno (vľavo)"},
        {"value": "neck", "label_en": "neck", "label_sk": "krk"},
    ]
    evidence = {"id": "radiation", "type": "multi", "options": raw_options}
    model = replace(model_data.load_model(), evidences=[evidence])
    monkeypatch.setattr(core, "load_model", lambda: model)
    monkeypatch.setattr(core, "_get_llm", lambda: SimpleNamespace(mock=True))

    def next_question(state):
        return None if "radiation" in state["answers"] else {
            **evidence, "text": "Synthetic question",
            "options": [{"value": item["value"], "label": item[f"label_{state['lang']}"]} for item in raw_options],
        }

    monkeypatch.setattr(core, "next_question", next_question)
    with TestClient(create_app(tmp_path / "demo.db")) as patient:
        register(patient)
        case = patient.post("/api/sessions").json()
        path = f"/api/sessions/{case['session_id']}/answer"
        for text in ("pravé rameno, something unknown", "not my neck", "necklace"):
            response = patient.post(path, json={"evidence_id": "radiation", "text": text})
            assert response.status_code == 422
        assert patient.get("/api/history").json()[0]["timeline"] == []

        response = patient.post(path, json={"evidence_id": "radiation", "text": "prave rameno, krk"})
        assert response.status_code == 200, response.text
        assert patient.get("/api/history").json()[0]["timeline"][0]["value"] == ["V_194", "neck"]

        case = patient.post("/api/sessions?lang=en").json()
        path = f"/api/sessions/{case['session_id']}/answer?lang=en"
        response = patient.post(path, json={"evidence_id": "radiation", "text": "it spreads into my neck"})
        assert response.status_code == 200, response.text
        assert patient.get("/api/history").json()[0]["timeline"][0]["value"] == ["neck"]


def test_engine_resolves_typed_binary_scales_and_inflected_locations(tmp_path, monkeypatch):
    model = model_data.load_model()
    questions = {30: "E_91", 31: "E_56", 32: "E_57", 33: "E_55"}
    monkeypatch.setattr(core, "_get_llm", lambda: SimpleNamespace(mock=True))

    def next_question(state):
        evidence_id = questions[state["profile"]["age"]]
        if evidence_id in state["answers"]:
            return None
        evidence = model.evidences_by_id[evidence_id]
        lang = state["lang"]
        return {"id": evidence_id, "type": evidence["type"], "text": evidence[f"question_{lang}"],
                "options": [{"value": option["value"], "label": option[f"label_{lang}"]}
                            for option in evidence["options"]]}

    monkeypatch.setattr(core, "next_question", next_question)
    with TestClient(create_app(tmp_path / "demo.db")) as patient, TestClient(create_app(tmp_path / "demo.db")) as doctor:
        register(patient)
        register(doctor, "doctor@example.test", role="doctor")
        knee = next(option["value"] for option in model.evidences_by_id["E_57"]["options"]
                    if option["label_en"] == "knee(R)")
        examples = [
            (30, "sk", "áno", True, True), (30, "en", "not really", False, True),
            (30, "sk", "neviem", None, True), (30, "en", "I don't know", None, False),
            (31, "sk", "asi 7", "7", True), (31, "en", "seven out of 10", "7", True),
            (32, "sk", "v pravom kolene", [knee], True), (32, "sk", "nie", ["V_123"], True),
        ]
        locations = {option["label_en"]: option["value"] for option in model.evidences_by_id["E_55"]["options"]}
        examples.extend((33, "sk", text, [locations[label]], True) for text, label in (
            ("ľavé vajco", "testicle(L)"), ("dole na bruchu", "belly"),
            ("v krížoch", "lumbar spine"), ("na pravej strane hlavy", "temple(R)"),
        ))
        for age, lang, text, value, scoped in examples:
            created = patient.post(f"/api/sessions?lang={lang}", json={"age": age, "description": "Synthetic opening"})
            assert created.status_code == 201, created.text
            case = created.json()
            evidence_id = case["question"]["id"]
            path = f"/api/sessions/{case['session_id']}"
            payload = {"text": text, "evidence_id": evidence_id} if scoped else {"text": text}
            with monkeypatch.context() as parser:
                if text == "na pravej strane hlavy":
                    def answer_from_perun(_role, _prompt, reply, **_kwargs):
                        assert reply == text
                        return {"status": "answered", "value": value}

                    parser.setattr(core, "_get_llm", lambda: SimpleNamespace(mock=False, json=answer_from_perun))
                response = patient.post(path + f"/answer?lang={lang}", json=payload)
            assert response.status_code == 200, (text, response.text)
            assert response.json()["progress"]["done"]
            code = patient.post(path + "/share").json()["code"]
            report = doctor.get(f"/api/doctor/case/{code}").json()
            assert report["answers"][evidence_id] == value
            if scoped:
                assert report["timeline"][-1]["value"] == value

        case = patient.post("/api/sessions", json={"age": 31}).json()
        path = f"/api/sessions/{case['session_id']}/answer"
        response = patient.post(path, json={"evidence_id": "E_56", "text": "6 alebo 7"})
        assert response.status_code == 422 and response.json()["detail"] == "answer_needs_clarification"
        assert patient.get("/api/history").json()[0]["question"]["id"] == "E_56"


def test_urgent_result_metadata_is_visible_only_in_clinician_response(tmp_path, monkeypatch):
    original_result = mock.result

    def result_with_metadata(state):
        result = original_result(state)
        return {
            **result,
            "confidence_level": "low",
            "refine_by": [{"id": "cough", "question": "Synthetic question", "expected_gain": 0.24}],
            "no_confident_match": True,
            "likely_nothing_serious": True,
            "rare_watch": [{
                **result["rare_watch"][0],
                "source": "hpo",
                "ai_summary": {"text": "Synthetic description", "source_url": "https://example.test/source"},
            }],
        }

    monkeypatch.setattr(mock, "result", result_with_metadata)
    app = create_app(tmp_path / "demo.db", engine=mock)
    with TestClient(app) as patient, TestClient(app) as doctor:
        register(patient, lang="en")
        register(doctor, "doctor@example.test", role="doctor", lang="en")
        case = patient.post("/api/sessions").json()
        path = f"/api/sessions/{case['session_id']}"
        code = patient.post(path + "/share").json()["code"]
        report_path = f"/api/doctor/case/{code}"
        expected = result_with_metadata(mock.new_session({}, "en"))
        expected_patient = {**expected, "advice": [], "self_care": [],
                            "summary": "Most likely possibility: Influenza."}
        report = doctor.get(report_path).json()
        assert {key: report[key] for key in expected} == expected
        assert patient.get(path + "/result").json() == expected_patient
        assert patient.post(path + "/change", json={"text": "Synthetic follow-up"}).json() == expected_patient
        assert doctor.post(report_path + "/findings", json={"text": "Synthetic finding"}).json() == expected

        for evidence, value in (("fever", False), ("cough", False), ("chest_pain", True), ("onset", "sudden")):
            response = patient.post(path + "/answer", json={"evidence_id": evidence, "value": value})
            assert response.status_code == 200, response.text
        result = patient.get(path + "/result").json()
        assert result["triage"] == "112"
        assert result["refine_by"] == result["missing"] == result["rare_watch"] == []
        assert result["confidence_level"] is None and result["no_confident_match"] is None
        assert result["likely_nothing_serious"] is False
        assert patient.post(path + "/change", json={"text": "Synthetic follow-up"}).json() == result
        assert patient.get(report_path).status_code == 403
        assert patient.post(report_path + "/findings", json={"text": "Synthetic finding"}).status_code == 403

        expected_urgent = result_with_metadata({**mock.new_session({}, "en"), "answers": {
            "fever": False, "cough": False, "chest_pain": True, "onset": "sudden",
        }})
        urgent_report = doctor.get(report_path).json()
        assert {key: urgent_report[key] for key in expected_urgent} == expected_urgent
        assert doctor.post(report_path + "/findings", json={"text": "Synthetic finding"}).json() == expected_urgent


def test_patient_responses_only_expose_sourced_non_drug_self_care(tmp_path, monkeypatch):
    original = mock.result
    drug = "SYNTHETIC_RX_ONLY"
    care = {"kind": "non_drug", "text": "Synthetic source-backed comfort measure",
            "source_url": "https://example.test/review"}

    def result_with_treatment(state):
        result = original(state)
        if state["profile"].get("age") == 42:
            result["triage"] = "emergency"
        result["top"][0]["treatment_references"] = [drug]
        return {**result, "advice": [drug], "summary": drug, "treatment_summary": drug,
                "treatment_references": [{"medicine": drug}],
                "self_care": [{**care, "clinician_summary": drug},
                              {**care, "kind": "prescription", "text": drug},
                              {**care, "source_url": "", "text": "unsourced comfort measure"}]}

    monkeypatch.setattr(mock, "result", result_with_treatment)
    app = create_app(tmp_path / "demo.db", engine=mock)
    with TestClient(app) as patient, TestClient(app) as doctor:
        register(patient, lang="en")
        register(doctor, "doctor@example.test", role="doctor", lang="en")
        case = patient.post("/api/sessions").json()
        path = f"/api/sessions/{case['session_id']}"
        shared = patient.post(path + "/share").json()
        report_path = f"/api/doctor/case/{shared['code']}"
        for response in (patient.get(path + "/result"), patient.post(path + "/change", json={"text": "Synthetic update"})):
            assert response.status_code == 200
            assert response.json()["self_care"] == [{"text": care["text"], "source_url": care["source_url"]}]
            assert drug not in response.text
        assert drug not in patient.get("/api/history").text
        assert patient.get(report_path).status_code == 403
        assert doctor.get(report_path).json()["treatment_references"] == [{"medicine": drug}]

        emergency_case = patient.post("/api/sessions", json={"age": 42}).json()
        emergency = patient.get(f"/api/sessions/{emergency_case['session_id']}/result").json()
        assert emergency["summary"].startswith("Go to the emergency department now.")
        assert emergency["top"] and emergency["checkback_days"] is None
        assert emergency["self_care"] == [] and drug not in emergency["summary"]

        for evidence, value in (("fever", False), ("cough", False), ("chest_pain", True), ("onset", "sudden")):
            assert patient.post(path + "/answer", json={"evidence_id": evidence, "value": value}).status_code == 200
        urgent = patient.get(path + "/result")
        assert urgent.json()["triage"] == "112" and urgent.json()["self_care"] == []
        assert drug not in urgent.text


def test_clinician_findings_recompute_core_result_and_can_stop_the_interview(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path / "missing-model")
    app = create_app(tmp_path / "demo.db")
    with TestClient(app) as patient, TestClient(app) as doctor:
        register(patient, lang="en")
        register(doctor, "doctor@example.test", role="doctor", lang="en")
        response = patient.post("/api/sessions", json={"age": 0})
        assert response.status_code == 201
        path = f"/api/sessions/{response.json()['session_id']}"
        code = patient.post(path + "/share").json()["code"]
        report_path = f"/api/doctor/case/{code}"
        before = doctor.get(report_path).json()
        assert before["profile"] == {"age": 0}
        assert not before.get("mock")

        invalid_findings = [
            {"evidence_id": "fever", "value": "yes"},
            {"evidence_id": "fever", "value": 1},
            {"evidence_id": "onset", "value": "unlisted"},
            {"evidence_id": "unknown", "value": True},
        ]
        for finding in invalid_findings:
            assert doctor.post(report_path + "/findings", json=finding).status_code == 422
        assert doctor.get(report_path).json() == before

        response = doctor.post(report_path + "/findings", json={"evidence_id": "fever", "value": True})
        assert response.status_code == 200, response.text
        after = doctor.get(report_path).json()
        assert {entry["id"]: entry["probability"] for entry in after["top"]} != {
            entry["id"]: entry["probability"] for entry in before["top"]
        }
        assert patient.get(path + "/result").json()["top"] == after["top"]
        assert after["timeline"][-1]["kind"] == "finding"

        for evidence in ("chest_pain", "shortness_of_breath"):
            response = doctor.post(report_path + "/findings", json={"evidence_id": evidence, "value": True})
            assert response.status_code == 200, response.text
        urgent = response.json()
        assert urgent["triage"] == "112" and urgent["red_flag"]
        assert urgent["top"] and urgent["confidence"] is not None
        assert urgent["likely_nothing_serious"] is False
        report = doctor.get(report_path).json()
        assert {key: report[key] for key in urgent} == urgent

        patient_result = patient.get(path + "/result").json()
        assert patient_result["triage"] == urgent["triage"] and patient_result["summary"] == urgent["red_flag"]
        for key in ("top", "rare_watch", "missing", "refine_by", "advice"):
            assert patient_result[key] == []
        for key in ("confidence", "confidence_level", "no_confident_match", "checkback_days"):
            assert patient_result[key] is None
        assert patient.get("/api/history").json()[0]["question"] is None
        assert patient.post(path + "/answer", json={"text": "demo"}).status_code == 409


def test_interview_started_with_mock_can_resume_with_default_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(model_data, "DATA_DIR", tmp_path / "missing-model")
    db_path = tmp_path / "demo.db"
    with TestClient(create_app(db_path, engine=mock)) as patient:
        register(patient, lang="en")
        case = patient.post("/api/sessions", json={"age": 32}).json()
        path = f"/api/sessions/{case['session_id']}"
        response = patient.post(path + "/answer", json={"evidence_id": "fever", "value": True})
        assert response.status_code == 200
        token = patient.cookies[COOKIE_NAME]

    with TestClient(create_app(db_path)) as patient:
        patient.cookies.set(COOKIE_NAME, token)
        history = patient.get("/api/history").json()[0]
        assert history["session_id"] == case["session_id"]
        assert history["timeline"][0]["evidence_id"] == "fever"
        question = history["question"]
        assert question["id"] != "fever"
        response = patient.post(path + "/answer", json={"evidence_id": question["id"], "value": None})
        assert response.status_code == 200
        assert response.json()["progress"]["answered"] == 2
        result = patient.get(path + "/result").json()
        assert result["top"] and not result.get("mock")
