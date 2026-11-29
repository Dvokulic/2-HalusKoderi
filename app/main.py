"""HTTP API and static entry points for the educational prototype."""

from __future__ import annotations

import json
import math
import os
import re
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from unicodedata import combining, normalize
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints, ValidationInfo, field_validator

from engine import core as core_engine

from .security import COOKIE_NAME, SESSION_SECONDS, hash_password, hash_token, verify_password
from .storage import Storage

ROOT = Path(__file__).resolve().parents[1]
Language = Literal["sk", "en"]
Role = Literal["patient", "doctor"]
LanguageOverride = Annotated[Language | None, Query()]
SHARE_SECONDS = 24 * 60 * 60
PATIENT_RESULT_FIELDS = (
    "triage", "red_flag", "red_flag_source_url", "mock", "confidence", "confidence_level", "no_confident_match",
    "likely_nothing_serious", "missing", "checkback_days", "source_url",
)
PATIENT_DIAGNOSIS_FIELDS = ("id", "name", "probability", "match", "source_url", "source", "rule_out_by")


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class PatientProfile(BaseModel):
    age: int | None = Field(default=None, ge=0, le=120)
    sex: Literal["F", "M"] | None = None
    weight_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False, strict=True)
    pregnancy_status: Literal["yes", "no", "unknown"] | None = None

    @field_validator("age", "weight_kg", mode="before")
    @classmethod
    def reject_non_finite_profile_number(cls, value, info: ValidationInfo):
        if isinstance(value, float) and not math.isfinite(value):
            detail = "Age must be a finite number" if info.field_name == "age" else "Weight must be a positive finite number"
            raise HTTPException(422, detail)
        return value


class RegistrationPatientProfile(PatientProfile):
    age: int = Field(ge=0, le=120, strict=True)
    sex: Literal["F", "M"]
    weight_kg: float = Field(gt=0, allow_inf_nan=False, strict=True)


class Registration(Credentials):
    password: str = Field(min_length=8, max_length=128)
    first_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    last_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None = None
    role: Role = "patient"
    lang: Language = "sk"
    patient_profile: RegistrationPatientProfile | None = None


class AccountUpdate(BaseModel):
    lang: Language | None = None
    patient_profile: PatientProfile | None = None


class SessionStart(PatientProfile):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)] | None = None
    request_id: UUID | None = None


class Finding(BaseModel):
    evidence_id: str | None = Field(default=None, min_length=1, max_length=160)
    text: str | None = Field(default=None, min_length=1, max_length=2000)
    value: bool | int | float | str | list[str] | None = None

    def record(self) -> dict:
        if self.text is not None and self.evidence_id is None and self.text.strip():
            return {"text": self.text.strip()}
        if self.evidence_id is not None and self.text is None:
            if "value" not in self.model_fields_set:
                raise HTTPException(422, "Provide a value for the evidence ID")
            return {"evidence_id": self.evidence_id, "value": self.value}
        raise HTTPException(422, "Provide either text or an evidence ID")


class Change(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class InterviewAnswer(Finding):
    def record(self) -> dict:
        if self.evidence_id is not None and self.text is not None:
            if self.value is not None or not 1 <= len(self.text.strip()) <= 160:
                raise HTTPException(422, "answer_needs_clarification")
            return {"evidence_id": self.evidence_id, "text": self.text.strip()}
        return super().record()


def option_key(text: str) -> str:
    text = normalize("NFKD", text.casefold())
    without_accents = "".join(char for char in text if not combining(char))
    return " ".join(re.findall(r"[^\W_]+", without_accents))


@lru_cache(maxsize=1)
def slovak_option_aliases():
    path = ROOT / "data" / "curated" / "option_aliases_sk.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


OPTION_SEPARATOR = re.compile(r"[,;]|\s+(?:and|a)\s+", flags=re.IGNORECASE)


def match_option_labels(question, alternate, text):
    labels = {}
    aliases = slovak_option_aliases()
    for option in question["options"] + alternate:
        key = option_key(option["label"])
        if not key:
            continue
        labels.setdefault(key, set()).add(option["value"])
        for alias in aliases.get(option["value"], []):
            labels.setdefault(option_key(alias), set()).add(option["value"])
        label, _, side = key.rpartition(" ")
        if side in ("l", "r") and label:
            direction = "left" if side == "l" else "right"
            labels.setdefault(f"{direction} {label}", set()).add(option["value"])

    def match(part):
        candidates = labels.get(option_key(part), set())
        return next(iter(candidates)) if len(candidates) == 1 else None

    parts = OPTION_SEPARATOR.split(text)
    if option_key(text) in labels or len(parts) == 1:
        exact = match(text)
        return [exact] if exact is not None and question["type"] == "multi" else exact
    if question["type"] == "categorical":
        return None
    values = [match(part) for part in parts]
    return list(dict.fromkeys(values)) if None not in values else None


def alternate_question_options(engine, state, question_id):
    other_language = "sk" if state["lang"] == "en" else "en"
    alternate = engine.next_question({**state, "lang": other_language})
    return alternate["options"] if alternate and alternate["id"] == question_id else []


def typed_answer_state(engine, state, question, text):
    resolve = getattr(engine, "answer_active_question_text", None)
    if resolve is not None:
        resolution = resolve(state, text)
        if resolution["resolved"]:
            resolved = resolution["state"]
            value = resolved["answers"][question["id"]]
            validate_evidence_value(question, value)
            if isinstance(value, list):
                # Reject a partial list and literal labels matched only inside a larger word.
                alternate = alternate_question_options(engine, state, question["id"])
                key = option_key(text)
                parts = OPTION_SEPARATOR.split(text)
                exact_label = any(option_key(option["label"]) == key for option in question["options"] + alternate)
                incomplete_list = len(parts) > len(set(value)) and not exact_label
                if incomplete_list and not all(resolve(state, part)["resolved"] for part in parts):
                    raise HTTPException(422, "answer_needs_clarification")
                english = question["options"] if state["lang"] == "en" else alternate
                for option in english:
                    label = option_key(option["label"])
                    if option["value"] in value and label and label in key and f" {label} " not in f" {key} ":
                        raise HTTPException(422, "answer_needs_clarification")
            return resolved, value

    if question["type"] in ("categorical", "multi"):
        labels = alternate_question_options(engine, state, question["id"])
        value = match_option_labels(question, labels, text)
        if value is not None:
            validate_evidence_value(question, value)
            return engine.answer(state, question["id"], value), value
    raise HTTPException(422, "answer_needs_clarification")


def public_user(user):
    profile = {key: user[key] for key in ("email", "role", "lang", "first_name", "last_name")}
    if user["role"] == "patient":
        stored = user["patient_profile"]
        profile["patient_profile"] = json.loads(stored) if stored is not None else None
    return profile


def serialize_account_profile(profile: PatientProfile) -> str:
    if profile.pregnancy_status is not None and profile.sex != "F":
        raise HTTPException(422, "Pregnancy status requires female sex in the account profile")
    return profile.model_dump_json(exclude_none=True)


def localized_state(row, language: Language | None):
    state = json.loads(row["state"])
    if language:
        state["lang"] = language
    return state


def validate_evidence_value(evidence, value):
    valid_options = [option["value"] for option in evidence["options"]]
    valid = (
        value is None
        or (evidence["type"] == "binary" and type(value) is bool)
        or (evidence["type"] == "categorical" and value in valid_options)
        or (evidence["type"] == "multi" and isinstance(value, list) and bool(value)
            and all(item in valid_options for item in value))
    )
    if not valid:
        raise HTTPException(422, "Answer does not match the evidence options")


def selected_fields(data, keys):
    return {key: data[key] for key in keys if key in data}


def patient_diagnosis(entry):
    diagnosis = selected_fields(entry, PATIENT_DIAGNOSIS_FIELDS)
    diagnosis["why"] = [selected_fields(item, ("evidence", "effect")) for item in entry.get("why", [])]
    if "ai_summary" in entry:
        ai_summary = entry["ai_summary"]
        diagnosis["ai_summary"] = selected_fields(ai_summary, ("text", "source_url")) if ai_summary else None
    return diagnosis


def sourced_self_care(items):
    public = []
    for item in items:
        if not isinstance(item, dict):
            continue
        text, source_url = item.get("text"), item.get("source_url")
        if item.get("kind") != "non_drug" or not isinstance(text, str) or not text.strip() or not isinstance(source_url, str):
            continue
        try:
            source = urlsplit(source_url)
        except ValueError:
            continue
        if source.scheme == "https" and source.hostname:
            public.append({"text": text, "source_url": source_url})
    return public


def create_app(db_path: Path | str | None = None, *, engine=core_engine) -> FastAPI:
    storage = Storage(Path(db_path or os.getenv("HOSPITAL_DB_PATH") or ROOT / "app" / "app.db"))

    def patient_result(state):
        calculated = engine.result(state)
        result = selected_fields(calculated, PATIENT_RESULT_FIELDS)
        if result["red_flag"] or result["triage"] == "112":
            # Stop the interview and suppress differential and routine follow-up in urgent cases.
            return {**result, "top": [], "rare_watch": [], "missing": [], "refine_by": [],
                    "confidence": None, "confidence_level": None, "no_confident_match": None,
                    "likely_nothing_serious": False, "checkback_days": None, "advice": [], "self_care": [],
                    "summary": result["red_flag"] or ("Volajte 112." if state["lang"] == "sk" else "Call 112.")}
        top = [patient_diagnosis(entry) for entry in calculated.get("top", [])]
        name = top[0]["name"] if top else ""
        lead = "Najpravdepodobnejšia možnosť" if state["lang"] == "sk" else "Most likely possibility"
        summary = f"{lead}: {name}." if name else ""
        if result["triage"] == "emergency":
            guidance = "Choďte hneď na pohotovosť." if state["lang"] == "sk" else "Go to the emergency department now."
            summary = f"{guidance} {summary}".strip()
            result["checkback_days"] = None
        self_care = sourced_self_care(calculated.get("self_care") or []) if result["triage"] in ("home", "doctor") else []
        return {**result, "top": top, "summary": summary, "advice": [],
                "rare_watch": [patient_diagnosis(entry) for entry in calculated.get("rare_watch", [])],
                "refine_by": [selected_fields(item, ("id", "question", "expected_gain"))
                              for item in calculated.get("refine_by", [])],
                "self_care": self_care}

    def interview_status(state):
        if engine is core_engine:
            # The portal stops on any triggered rule, even if the engine can ask about a more urgent one.
            red_flag = core_engine.has_red_flag(state)
        else:
            red_flag = engine.result(state)["red_flag"]
        question = None if red_flag else engine.next_question(state)
        return {"question": question, "progress": {"answered": len(state.get("answers", {})),
                                                    "done": question is None}}

    @asynccontextmanager
    async def lifespan(_app):
        storage.initialize()
        yield

    app = FastAPI(title="HalušKóderi Virtual Doctor", lifespan=lifespan)

    def current_user(request: Request):
        token = request.cookies.get(COOKIE_NAME)
        if token:
            with storage.connection() as db:
                user = db.execute("""
                    SELECT users.* FROM users JOIN login_sessions ON login_sessions.user_id = users.id
                    WHERE login_sessions.token_hash = ? AND login_sessions.expires_at > ?
                """, (hash_token(token), int(time.time()))).fetchone()
                if user:
                    return user
        raise HTTPException(401, "Sign in required")

    def require_role(user, role):
        if user["role"] != role:
            raise HTTPException(403, "This account cannot access that resource")

    def start_login(db, request, response, user_id):
        token = secrets.token_urlsafe(32)
        previous = request.cookies.get(COOKIE_NAME)
        if previous:
            db.execute("DELETE FROM login_sessions WHERE token_hash = ?", (hash_token(previous),))
        db.execute("DELETE FROM login_sessions WHERE expires_at <= ?", (int(time.time()),))
        db.execute("INSERT INTO login_sessions VALUES (?, ?, ?)",
                   (hash_token(token), user_id, int(time.time()) + SESSION_SECONDS))
        response.set_cookie(COOKIE_NAME, token, max_age=SESSION_SECONDS, httponly=True,
                            secure=request.url.scheme == "https" or os.getenv("HOSPITAL_SECURE_COOKIES") == "1",
                            samesite="lax")

    def owned_session(db, case_id, user):
        require_role(user, "patient")
        row = db.execute("SELECT * FROM sessions WHERE id = ? AND patient_id = ?",
                         (case_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(404, "Session not found")
        return row

    def shared_session(db, code, user):
        require_role(user, "doctor")
        row = db.execute("""
            SELECT sessions.* FROM shares JOIN sessions ON shares.session_id = sessions.id
            WHERE shares.code = ? AND shares.expires_at > ?
        """, (code.strip().upper(), int(time.time()))).fetchone()
        if not row:
            raise HTTPException(404, "Shared case not found")
        return row

    def active_share(db, case_id, now):
        row = db.execute("SELECT code, expires_at FROM shares WHERE session_id = ? AND expires_at > ?",
                         (case_id, now)).fetchone()
        return dict(row) if row else None

    def timeline(db, case_id):
        rows = db.execute("""
            SELECT kind, payload, created_at FROM messages WHERE session_id = ? ORDER BY id
        """, (case_id,))
        return [{"kind": row["kind"], "created_at": row["created_at"],
                 **json.loads(row["payload"])} for row in rows]

    def save_update(db, row, state, kind, payload):
        saved = db.execute("""
            UPDATE sessions SET state = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP,
                history_order = (SELECT COALESCE(MAX(history_order), 0) + 1 FROM sessions WHERE patient_id = ?)
            WHERE id = ? AND version = ?
        """, (json.dumps(state), row["patient_id"], row["id"], row["version"]))
        if not saved.rowcount:
            raise HTTPException(409, "The session changed. Please try again.")
        db.execute("INSERT INTO messages (session_id, kind, payload) VALUES (?, ?, ?)",
                   (row["id"], kind, json.dumps(payload)))

    @app.post("/api/register", status_code=201)
    def register(body: Registration, request: Request, response: Response, lang: LanguageOverride = None):
        email = body.email.strip().casefold()
        local, separator, domain = email.partition("@")
        if not local or not separator or not domain or "@" in domain or any(c.isspace() for c in email):
            raise HTTPException(422, "Enter a valid email")
        language = lang or body.lang
        if body.role == "patient":
            if body.patient_profile is None:
                raise HTTPException(422, "A patient profile is required for registration")
            if body.first_name is None or body.last_name is None:
                raise HTTPException(422, "First and last name are required for patient registration")
        profile = None
        if body.patient_profile is not None:
            if body.role != "patient":
                raise HTTPException(403, "Only patient accounts have a patient profile")
            profile = serialize_account_profile(body.patient_profile)
        password = hash_password(body.password)
        with storage.connection() as db:
            try:
                cursor = db.execute(
                    "INSERT INTO users (email, password_hash, role, lang, patient_profile, first_name, last_name) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (email, password, body.role, language, profile, body.first_name, body.last_name))
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, "Email is already registered") from exc
            start_login(db, request, response, cursor.lastrowid)
            user = db.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return public_user(user)

    @app.post("/api/login")
    def login(body: Credentials, request: Request, response: Response, lang: LanguageOverride = None):
        with storage.connection() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (body.email.strip().casefold(),)).fetchone()
            stored = user["password_hash"] if user else "00" * 16 + ":" + "00" * 32
            if not verify_password(body.password, stored) or not user:
                raise HTTPException(401, "Invalid email or password")
            start_login(db, request, response, user["id"])
            return {**public_user(user), "lang": lang or user["lang"]}

    @app.post("/api/logout", status_code=204)
    def logout(request: Request, response: Response, lang: LanguageOverride = None):
        token = request.cookies.get(COOKIE_NAME)
        if token:
            with storage.connection() as db:
                db.execute("DELETE FROM login_sessions WHERE token_hash = ?", (hash_token(token),))
        response.delete_cookie(COOKIE_NAME)

    @app.get("/api/me")
    def me(user=Depends(current_user), lang: LanguageOverride = None):
        return {**public_user(user), "lang": lang or user["lang"]}

    @app.patch("/api/me")
    def update_account(body: AccountUpdate, user=Depends(current_user), lang: LanguageOverride = None):
        if not body.model_fields_set:
            raise HTTPException(422, "Provide a language or patient profile")
        if "lang" in body.model_fields_set and body.lang is None:
            raise HTTPException(422, "Provide a language")
        profile = None
        if "patient_profile" in body.model_fields_set:
            require_role(user, "patient")
            if body.patient_profile is None:
                raise HTTPException(422, "Provide a patient profile object")
            profile = serialize_account_profile(body.patient_profile)
        language = (lang or body.lang) if body.lang is not None else None
        with storage.connection() as db:
            db.execute("UPDATE users SET lang = COALESCE(?, lang), patient_profile = COALESCE(?, patient_profile) WHERE id = ?",
                       (language, profile, user["id"]))
            updated = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return {**public_user(updated), "lang": lang or updated["lang"]}

    @app.post("/api/sessions", status_code=201)
    def start_session(body: SessionStart | None = None, user=Depends(current_user), lang: LanguageOverride = None):
        require_role(user, "patient")
        body = body or SessionStart()
        case_id = hash_token(f"case:{user['id']}:{body.request_id}") if body.request_id else secrets.token_urlsafe(18)
        if body.request_id:
            with storage.connection() as db:
                existing = db.execute("SELECT state FROM sessions WHERE id = ? AND patient_id = ?",
                                      (case_id, user["id"])).fetchone()
            if existing:
                return {"session_id": case_id, **interview_status(localized_state(existing, lang))}

        profile_fields = set(PatientProfile.model_fields)
        if body.model_fields_set & profile_fields:
            profile = body.model_dump(include=profile_fields, exclude_none=True)
        else:
            profile = public_user(user)["patient_profile"] or {}
        state = engine.new_session(profile, lang or user["lang"])
        if body.description:
            state = engine.free_text(state, body.description)
        status = interview_status(state)
        with storage.connection() as db:
            saved = db.execute("""
                INSERT INTO sessions (id, patient_id, state, history_order)
                VALUES (?, ?, ?, (SELECT COALESCE(MAX(history_order), 0) + 1 FROM sessions WHERE patient_id = ?))
                ON CONFLICT(id) DO NOTHING
            """, (case_id, user["id"], json.dumps(state), user["id"]))
            if not saved.rowcount:
                state = localized_state(owned_session(db, case_id, user), lang)
            elif body.description:
                db.execute("INSERT INTO messages (session_id, kind, payload) VALUES (?, ?, ?)",
                           (case_id, "answer", json.dumps({"text": body.description})))
        return {"session_id": case_id, **(status if saved.rowcount else interview_status(state))}

    @app.post("/api/sessions/{case_id}/answer")
    def answer(case_id: str, body: InterviewAnswer, user=Depends(current_user), lang: LanguageOverride = None):
        payload = body.record()
        with storage.connection() as db:
            row = owned_session(db, case_id, user)
            state = localized_state(row, lang)
            question = interview_status(state)["question"]
            if not question:
                raise HTTPException(409, "The interview has ended")
            if "evidence_id" not in payload:
                state = engine.free_text(state, payload["text"])
            else:
                if payload["evidence_id"] != question["id"]:
                    raise HTTPException(409, "This question is no longer active")
                if "text" in payload:
                    state, payload["value"] = typed_answer_state(engine, state, question, payload["text"])
                else:
                    value = payload["value"]
                    validate_evidence_value(question, value)
                    state = engine.answer(state, question["id"], value)
            save_update(db, row, state, "answer", {**payload, "question": question})
        return interview_status(state)

    @app.get("/api/sessions/{case_id}/result")
    def result(case_id: str, user=Depends(current_user), lang: LanguageOverride = None):
        with storage.connection() as db:
            state = localized_state(owned_session(db, case_id, user), lang)
        return patient_result(state)

    @app.post("/api/sessions/{case_id}/change")
    def record_change(case_id: str, body: Change, user=Depends(current_user), lang: LanguageOverride = None):
        text = body.text.strip()
        if not text:
            raise HTTPException(422, "Describe what changed")
        with storage.connection() as db:
            row = owned_session(db, case_id, user)
            state = engine.update(localized_state(row, lang), text)
            save_update(db, row, state, "change", {"text": text})
        return patient_result(state)

    @app.get("/api/history")
    def history(user=Depends(current_user), lang: LanguageOverride = None):
        require_role(user, "patient")
        with storage.connection() as db:
            rows = db.execute("""
                SELECT * FROM sessions WHERE patient_id = ? ORDER BY history_order DESC, updated_at DESC, rowid DESC
            """, (user["id"],)).fetchall()
            return [{"session_id": row["id"], "updated_at": row["updated_at"],
                     "timeline": timeline(db, row["id"]), **interview_status(localized_state(row, lang))}
                    for row in rows]

    @app.post("/api/sessions/{case_id}/share")
    def share(case_id: str, response: Response, user=Depends(current_user), lang: LanguageOverride = None):
        response.headers["Cache-Control"] = "no-store"
        with storage.connection() as db:
            owned_session(db, case_id, user)
            db.execute("BEGIN IMMEDIATE")
            now = int(time.time())
            current = active_share(db, case_id, now)
            if current:
                return current
            db.execute("DELETE FROM shares WHERE session_id = ?", (case_id,))
            db.execute("DELETE FROM clinician_visits WHERE session_id = ?", (case_id,))
            code = secrets.token_hex(8).upper()
            expires_at = now + SHARE_SECONDS
            saved = db.execute("""
                INSERT INTO shares (code, session_id, expires_at) VALUES (?, ?, ?)
                ON CONFLICT(code) DO NOTHING
            """, (code, case_id, expires_at))
            if not saved.rowcount:
                raise HTTPException(503, "Could not generate a share code. Please try again.")
            return {"code": code, "expires_at": expires_at}

    @app.get("/api/sessions/{case_id}/share")
    def share_status(case_id: str, response: Response, user=Depends(current_user)):
        response.headers["Cache-Control"] = "no-store"
        with storage.connection() as db:
            owned_session(db, case_id, user)
            return active_share(db, case_id, int(time.time()))

    @app.delete("/api/sessions/{case_id}/share", status_code=204)
    def revoke_share(case_id: str, user=Depends(current_user)):
        with storage.connection() as db:
            owned_session(db, case_id, user)
            db.execute("DELETE FROM shares WHERE session_id = ?", (case_id,))
            db.execute("DELETE FROM clinician_visits WHERE session_id = ?", (case_id,))

    @app.get("/api/doctor/history")
    def doctor_history(response: Response, user=Depends(current_user)):
        require_role(user, "doctor")
        response.headers["Cache-Control"] = "no-store"
        with storage.connection() as db:
            rows = db.execute("""
                SELECT clinician_visits.session_id, shares.code, clinician_visits.last_opened_at
                FROM clinician_visits JOIN shares ON shares.session_id = clinician_visits.session_id
                WHERE clinician_visits.doctor_id = ? AND shares.expires_at > ?
                ORDER BY clinician_visits.visit_id DESC
            """, (user["id"], int(time.time()))).fetchall()
        return [dict(row) for row in rows]

    @app.get("/api/doctor/case/{code}")
    def doctor_case(code: str, user=Depends(current_user), lang: LanguageOverride = None):
        with storage.connection() as db:
            row = shared_session(db, code, user)
            state = localized_state(row, lang or user["lang"])
            report = {"session_id": row["id"], "profile": state["profile"],
                      "timeline": timeline(db, row["id"]), "answers": state["answers"], **engine.result(state)}
            db.execute("BEGIN IMMEDIATE")
            shared_session(db, code, user)
            db.execute("""
                INSERT INTO clinician_visits (doctor_id, session_id, last_opened_at)
                VALUES (?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(doctor_id, session_id) DO UPDATE SET
                    visit_id = excluded.visit_id, last_opened_at = excluded.last_opened_at
            """, (user["id"], row["id"]))
        return report

    @app.post("/api/doctor/case/{code}/findings")
    def add_finding(code: str, body: Finding, user=Depends(current_user), lang: LanguageOverride = None):
        payload = body.record()
        with storage.connection() as db:
            row = shared_session(db, code, user)
            if "evidence_id" in payload:
                evidence_id = payload["evidence_id"]
                if engine is core_engine:
                    evidence = core_engine.load_model().evidences_by_id.get(evidence_id)
                else:
                    evidence = next((item for item in engine.QUESTIONS if item["id"] == evidence_id), None)
                if evidence is None:
                    raise HTTPException(422, "Unknown evidence ID")
                validate_evidence_value(evidence, payload["value"])
            state = engine.update(localized_state(row, None), payload)
            db.execute("BEGIN IMMEDIATE")
            shared_session(db, code, user)
            save_update(db, row, state, "finding", payload)
            db.execute("INSERT INTO findings (session_id, doctor_id, payload) VALUES (?, ?, ?)",
                       (row["id"], user["id"], json.dumps(payload)))
        return engine.result({**state, "lang": lang or user["lang"]})

    @app.get("/", include_in_schema=False)
    def index():
        if (ROOT / "web" / "index.html").is_file():
            return FileResponse(ROOT / "web" / "index.html")
        return RedirectResponse("/patient/")

    @app.get("/shared/i18n.js", include_in_schema=False)
    def shared_copy():
        path = ROOT / "web" / "shared" / "i18n.js"
        if path.is_file():
            return FileResponse(path, media_type="text/javascript")
        return Response("export {};", media_type="text/javascript", headers={"Cache-Control": "no-store"})

    for area in ("patient", "doctor", "shared"):
        directory = ROOT / "web" / area
        if directory.is_dir():
            app.mount(f"/{area}", StaticFiles(directory=directory, html=True))
    return app


app = create_app()
