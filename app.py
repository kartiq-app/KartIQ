from copy import deepcopy
from collections.abc import MutableMapping
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
import re
import io
import zipfile
import threading
import webbrowser
import urllib.parse
import urllib.request
import os
import time
import secrets
import unicodedata
import hashlib

try:
    import websocket
except ImportError:
    websocket = None

from flask import Flask, jsonify, render_template, request, send_file, session, redirect, url_for, abort, has_request_context, g

try:
    import qrcode
except ImportError:
    qrcode = None

from apex_decoder import decode_frame, updates_to_dicts
from apex_grid import parse_grid_frame
from apex_table import ApexTable
from protocol_engine import ProtocolEngine
from event_store import ApexEventStore
from backend.config import APP_DIR, APP_RELEASE_NAME, APP_VERSION, load_circuits
from backend.logging_tools import ApexLogManager
from backend.network import local_ip
from backend.services.race_state import RaceStateService
from backend.services.relay_score_engine import fetch_and_compute
from data_recorder import RecorderStore, RecorderManager
from spotter_registry_scope import RegistryRuns, kv_scoped_workspace, kv_migrate_legacy_scope
from backend.services.kart_scoring_scope import KartScoringScope
from spotter_invariants import spotter_snapshot_error

app = Flask(__name__)

# V7.2.1759 — Velocity Lab Data Recorder. Initialisation paresseuse : une base
# Postgres momentanément indisponible ne doit jamais empêcher Velocity de démarrer.
RECORDER_INIT_LOCK = threading.RLock()
RECORDER_STORE = None
RECORDER_MANAGER = None
RECORDER_INIT_ERROR = None

def _get_recorder_manager():
    global RECORDER_STORE, RECORDER_MANAGER, RECORDER_INIT_ERROR
    with RECORDER_INIT_LOCK:
        if RECORDER_MANAGER is not None:
            return RECORDER_MANAGER
        try:
            RECORDER_STORE = RecorderStore(APP_DIR)
            RECORDER_MANAGER = RecorderManager(RECORDER_STORE, load_circuits)
            RECORDER_INIT_ERROR = None
            return RECORDER_MANAGER
        except Exception as exc:
            RECORDER_INIT_ERROR = str(exc)
            raise

# Only an explicitly started Session Course may own an automatic recorder.
# HARD STOP also protects Render spending after a forgotten 24-hour race.
VELOCITY_SESSION_RECORDER_PREFIX = "SESSION_V1796:"
try:
    VELOCITY_RECORDER_MAX_HOURS = max(1, min(72, int(os.getenv("VELOCITY_RECORDER_MAX_HOURS", "30"))))
except (TypeError, ValueError):
    VELOCITY_RECORDER_MAX_HOURS = 30


def _session_recorder_active_ids():
    now = int(time.time() * 1000)
    maximum = VELOCITY_RECORDER_MAX_HOURS * 3600 * 1000
    with TEAM_DATA_LOCK:
        active = set()
        expired = False
        for race in TEAM_DATA.get("sessions", []):
            if race.get("status") != "active" or not race.get("recorder_id"):
                continue
            if now - int(race.get("created_at_ms") or now) > maximum:
                race["status"] = "ended"
                race["ended_at_ms"] = now
                race["end_reason"] = "automatic_recorder_timeout"
                expired = True
            else:
                active.add(str(race["recorder_id"]))
        if expired:
            for workspace in list(TEAM_DATA.get("active_session_ids", {})):
                sid = TEAM_DATA["active_session_ids"].get(workspace)
                if not any(s.get("id") == sid and s.get("status") == "active" for s in TEAM_DATA["sessions"]):
                    TEAM_DATA["active_session_ids"].pop(workspace, None)
            _save_team_data(TEAM_DATA, force_db=True)
        return active


def _reap_session_recorders():
    """Stop abandoned automatic records, including after a Render restart."""
    manager = _get_recorder_manager()
    active = _session_recorder_active_ids()
    for rec in manager.store.active_recordings():
        rid = str(rec.get("id") or "")
        name = str(rec.get("name") or "")
        # Only session-owned recorders are reaped automatically. Autonomous Lab
        # recorders have their own hard time limit in the guard below.
        created_ms = int(rec.get("created_at_ms") or rec.get("started_at_ms") or 0)
        lab_expired = (not name.startswith(VELOCITY_SESSION_RECORDER_PREFIX) and created_ms > 0
                       and int(time.time() * 1000) - created_ms > VELOCITY_RECORDER_MAX_HOURS * 3600 * 1000)
        if (name.startswith(VELOCITY_SESSION_RECORDER_PREFIX) and rid not in active) or lab_expired:
            manager.store.request_stop(rid)
            try:
                manager.stop(rid)
            except Exception:
                app.logger.exception("Arrêt Recorder session abandonnée %s", rid)


def _session_recorder_watchdog():
    while True:
        try:
            _reap_session_recorders()
        except Exception:
            app.logger.exception("Surveillance du plafond de durée des sessions")
        time.sleep(60)

def _retire_obsolete_vvce_recorders(manager, circuit_id=None):
    """Retire ONLY obsolete VVCE collectors (all historical generations).

    Never stop a user-owned Session, KV or Lab recording. A Render restart
    does not necessarily clean up the older VVCE_V1864/V1865 records.
    """
    stopped = 0
    for rec in manager.store.active_recordings():
        rid = str(rec.get('id') or '')
        if not str(rec.get('name') or '').startswith('VVCE_V'):
            continue
        if circuit_id is not None and str(rec.get('circuit_id') or '') != str(circuit_id):
            continue
        try:
            manager.store.request_stop(rid)
            manager.stop(rid)
            stopped += 1
        except Exception:
            app.logger.exception('Unable to stop obsolete VVCE recorder %s', rid)
    return stopped


def _resume_velocity_recorders():
    try:
        global TEAM_DATA, TEAM_DATA_LAST_DB_HASH
        manager = _get_recorder_manager()
        restored = manager.store.get_race_team_state()
        if restored and isinstance(restored.get("sessions"), list):
            with TEAM_DATA_LOCK:
                TEAM_DATA = restored
                TEAM_DATA_LAST_DB_HASH = hashlib.sha256(json.dumps(restored, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
        _reap_session_recorders()
        # Remove ALL historical VVCE generations, including V1864/V1865.
        _retire_obsolete_vvce_recorders(manager)
        _get_recorder_manager().resume_active()
        threading.Thread(target=_session_recorder_watchdog, name="velocity-session-recorder-budget-guard", daemon=True).start()
    except Exception:
        # L'état est exposé dans Velocity Lab ; pas de crash global de l'application.
        pass

# V7.2.1740 — Private Google Authentication
app.secret_key = os.environ.get("VELOCITY_SESSION_SECRET") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
)

def _velocity_allowed_emails():
    raw = os.environ.get("VELOCITY_ALLOWED_EMAILS", "")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}

def _velocity_google_configured():
    return bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"))

# V7.2.1916: emergency public VIEW access for race day. Never elevate to admin.
# Intentionally enabled only in this dedicated emergency release; restoring the
# normal release restores Google authorization. Administrative APIs stay gated.
VELOCITY_EMERGENCY_PUBLIC = False  # V7.2.1923: retour au privé, même si Render conserve le flag de secours


def _emergency_public_guard(path):
    """Minimal public timing access. Never expose admin, SQL, recordings or sessions."""
    if path == "/" or path.startswith("/static/") or path == "/favicon.ico":
        return True
    if request.method in ("GET", "HEAD") and path in (
        "/api/state", "/api/weather", "/api/access/me",
        "/api/analyzer-rules", "/api/analyzer-strategy",
    ):
        return True
    if request.method == "POST" and path in (
        "/api/circuit", "/api/follow", "/api/apex/frame", "/api/apex/status",
    ):
        # Public circuit/follow selections are VIEW preferences only, scoped to
        # this browser's session runtime. Never authorize admin or SQL writes.
        # Keep payloads small; Apex decoder frames have a separate upper bound.
        max_size = 524288 if path == "/api/apex/frame" else 32768
        if request.content_length and request.content_length > max_size:
            return False
        return True
    return False


def _emergency_revoke_access_records():
    """Revoke historical grants/invites in persistent team state, without touching races.

    Runs outside request handling, and never blocks live or startup if SQL is down.
    Old links are *also* rejected immediately in request middleware.
    """
    if not VELOCITY_EMERGENCY_PUBLIC:
        return
    try:
        global TEAM_DATA
        _get_recorder_manager()
        _refresh_team_data()
        with TEAM_DATA_LOCK:
            snapshot = deepcopy(TEAM_DATA)
            count = 0
            for record in (TEAM_DATA.get("access_grants") or {}).values():
                if isinstance(record, dict) and not record.get("revoked"):
                    record["revoked"] = True
                    count += 1
            for record in (TEAM_DATA.get("invites") or {}).values():
                if isinstance(record, dict) and not record.get("revoked"):
                    record["revoked"] = True
                    count += 1
            if count:
                try:
                    _save_team_data(TEAM_DATA, force_db=True, strict_db=True)
                except Exception:
                    TEAM_DATA = snapshot
                    app.logger.exception("EMERGENCY: cannot persist revoked invitations")
                    return
            app.logger.warning("EMERGENCY PUBLIC: %s grants/invitations revoked; privileged routes still protected", count)
    except Exception:
        app.logger.exception("EMERGENCY: grant cleanup failed (all old links remain blocked)")


def _velocity_is_authorized():
    email = str(session.get("velocity_email") or "").strip().lower()
    return bool(email and email in _velocity_allowed_emails())

def _velocity_external_base():
    return (os.environ.get("VELOCITY_PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL") or request.url_root).rstrip("/")



WORKSPACE_DATA_LOCK = threading.RLock()
WORKSPACE_DATA_PATH = APP_DIR / "velocity_workspaces.json"
LEGACY_WORKSPACE_ID = "LEGACY"


def _default_workspace_data():
    return {"workspaces": []}


def _load_workspace_data():
    try:
        if WORKSPACE_DATA_PATH.exists():
            data = json.loads(WORKSPACE_DATA_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                base = _default_workspace_data()
                base.update(data)
                if not isinstance(base.get("workspaces"), list):
                    base["workspaces"] = []
                return base
    except Exception:
        pass
    return _default_workspace_data()


def _save_workspace_data(data):
    # SQL commit first. Never accept a local-only workspace change on Render.
    _save_workspaces_persistent(data)
    try:
        WORKSPACE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = WORKSPACE_DATA_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(WORKSPACE_DATA_PATH)
    except Exception:
        app.logger.warning("Copie locale Sessions Velocity indisponible ; Postgres reste à jour")


WORKSPACE_DATA = _load_workspace_data()
WORKSPACE_DATA_REVISION = None
WORKSPACE_DATA_LAST_LOAD = 0.0


def _refresh_workspace_data(force=False):
    """V1808: PostgreSQL is authoritative, even after Render redeploy or across workers.

    Safely seeds from the old disk file only when no DB document exists. The
    old file remains a local backup, not an authoritative source on Render.
    """
    global WORKSPACE_DATA, WORKSPACE_DATA_REVISION, WORKSPACE_DATA_LAST_LOAD
    if not force and WORKSPACE_DATA_REVISION is not None and time.monotonic()-WORKSPACE_DATA_LAST_LOAD < 2.0:
        return WORKSPACE_DATA
    with WORKSPACE_DATA_LOCK:
        if not force and WORKSPACE_DATA_REVISION is not None and time.monotonic()-WORKSPACE_DATA_LAST_LOAD < 2.0:
            return WORKSPACE_DATA
        store = _spotter_persistent_store()
        if WORKSPACE_DATA_REVISION is None:
            old = json.dumps(WORKSPACE_DATA, ensure_ascii=False)
            store._execute("""INSERT INTO velocity_workspaces_shared
                (state_id,revision,payload_json,updated_at_ms) VALUES('global',0,?,?)
                ON CONFLICT(state_id) DO NOTHING""", (old, int(time.time()*1000)))
        row = store._execute("SELECT revision,payload_json FROM velocity_workspaces_shared WHERE state_id='global'", fetchone=True)
        if not row:
            raise RuntimeError('Session Velocity : PostgreSQL indisponible')
        WORKSPACE_DATA = json.loads(row['payload_json'])
        WORKSPACE_DATA_REVISION = int(row['revision'])
        WORKSPACE_DATA_LAST_LOAD = time.monotonic()
        return WORKSPACE_DATA


def _save_workspaces_persistent(data):
    """CAS prevents an outdated Render worker from erasing new memberships."""
    global WORKSPACE_DATA_REVISION, WORKSPACE_DATA_LAST_LOAD
    store = _spotter_persistent_store()
    revision = WORKSPACE_DATA_REVISION
    if revision is None:
        raise RuntimeError('Session Velocity : révision SQL non chargée')
    row = store._execute("""UPDATE velocity_workspaces_shared SET revision=?,payload_json=?,updated_at_ms=?
        WHERE state_id='global' AND revision=? RETURNING revision""",
        (revision+1,json.dumps(data,ensure_ascii=False),int(time.time()*1000),revision),fetchone=True)
    if not row:
        _refresh_workspace_data(force=True)
        raise RuntimeError('Session Velocity modifiée sur un autre appareil ; réessayez.')
    WORKSPACE_DATA_REVISION = int(row['revision'])



def _workspace_member_emails(workspace):
    values = workspace.get("members") or []
    return {str(value or "").strip().lower() for value in values if str(value or "").strip()}


def _workspace_by_id_unlocked(workspace_id):
    wid = str(workspace_id or "").strip()
    return next((item for item in WORKSPACE_DATA.get("workspaces", []) if str(item.get("id") or "") == wid), None)


def _workspace_by_code_unlocked(code):
    wanted = re.sub(r"[^A-Z0-9]", "", str(code or "").upper())
    if not wanted:
        return None
    for item in WORKSPACE_DATA.get("workspaces", []):
        current = re.sub(r"[^A-Z0-9]", "", str(item.get("code") or "").upper())
        if current == wanted:
            return item
    return None


def _workspace_unique_code_unlocked():
    existing = {str(item.get("code") or "").upper() for item in WORKSPACE_DATA.get("workspaces", [])}
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        raw = "".join(secrets.choice(alphabet) for _ in range(6))
        code = f"VK-{raw}"
        if code not in existing:
            return code


def _workspace_default_name():
    name = str(session.get("velocity_name") or "").strip() if has_request_context() else ""
    email = str(session.get("velocity_email") or "").strip() if has_request_context() else ""
    identity = name.split()[0] if name else (email.split("@", 1)[0] if email else "Velocity")
    return f"Session {identity}"[:80]


def _create_workspace_unlocked(email, name=None):
    email = str(email or "").strip().lower()
    now_ms = int(time.time() * 1000)
    workspace = {
        "id": secrets.token_hex(6).upper(),
        "code": _workspace_unique_code_unlocked(),
        "name": str(name or _workspace_default_name() or "Session Velocity").strip()[:80] or "Session Velocity",
        "owner_email": email,
        "members": [email] if email else [],
        "created_at_ms": now_ms,
        "updated_at_ms": now_ms,
    }
    WORKSPACE_DATA.setdefault("workspaces", []).append(workspace)
    _save_workspace_data(WORKSPACE_DATA)
    return workspace


def _workspace_for_authorized_email(create=True):
    if not has_request_context():
        return None
    email = str(session.get("velocity_email") or "").strip().lower()
    if not email:
        return None
    selected = str(session.get("velocity_workspace_id") or "").strip()
    _refresh_workspace_data()
    with WORKSPACE_DATA_LOCK:
        if selected:
            current = _workspace_by_id_unlocked(selected)
            if current and email in _workspace_member_emails(current):
                return current
        memberships = [
            item for item in WORKSPACE_DATA.get("workspaces", [])
            if email in _workspace_member_emails(item)
        ]
        if memberships:
            memberships.sort(key=lambda item: int(item.get("updated_at_ms") or item.get("created_at_ms") or 0), reverse=True)
            current = memberships[0]
        elif create:
            current = _create_workspace_unlocked(email)
        else:
            current = None
    if current:
        session["velocity_workspace_id"] = current.get("id")
    return current


def _paired_device_workspace_id():
    """Return the workspace explicitly assigned to this trusted device.

    Legacy devices can still use a Session Course assignment. Otherwise
    do not guess: LEGACY is exposed as a diagnostic so users can re-pair.
    """
    if not has_request_context() or "TEAM_DATA" not in globals():
        return None
    device_id = str(request.headers.get("X-Velocity-Device") or request.cookies.get("velocity_device_id") or "").strip()
    if not device_id:
        return None
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        dev = TEAM_DATA.get("devices", {}).get(device_id)
        if not dev:
            return None
        permanent = str(dev.get("workspace_id") or "").strip()
        if permanent:
            return permanent
        member_id = str(dev.get("member_id") or "")
        candidates = [item for item in TEAM_DATA.get("sessions", [])
                      if item.get("status") == "active" and item.get("workspace_id")]
        candidates.sort(key=lambda item: int(item.get("created_at_ms") or 0), reverse=True)
        for race in candidates:
            assignments = race.get("assignments") or {}
            if any(member_id in {str(mid) for mid in (assignments.get(role) or [])}
                   for role in ("team_manager", "spotter", "pilot")):
                return str(race.get("workspace_id") or "").strip() or None
    return None


def _current_workspace_id(create=True):
    if not has_request_context():
        return LEGACY_WORKSPACE_ID
    if _velocity_is_authorized():
        workspace = _workspace_for_authorized_email(create=create)
        return str((workspace or {}).get("id") or LEGACY_WORKSPACE_ID)
    if VELOCITY_EMERGENCY_PUBLIC:
        # The public live has no grant and no privileged rights, but selecting
        # a circuit must not switch another visitor's timing or the admin's KV.
        # Flask signs the session cookie: a revoked invitation is not reused.
        guest_id = session.get("velocity_public_runtime")
        if not isinstance(guest_id, str) or not re.fullmatch(r"[0-9a-f]{24}", guest_id):
            guest_id = secrets.token_hex(12)
            session["velocity_public_runtime"] = guest_id
        return "PUBLIC-VIEW-" + guest_id
    grant = _velocity_access_grant()
    if grant:
        # V1848: one private runtime per invitation. Selecting another circuit
        # or following a driver must never change the administrator's live race,
        # another guest's circuit or the Session Course/Spotter registry.
        return _velocity_guest_runtime_id(grant)
    paired = _paired_device_workspace_id()
    if paired:
        return paired
    return LEGACY_WORKSPACE_ID


def _workspace_public(workspace_id=None):
    wid = str(workspace_id or _current_workspace_id()).strip()
    if wid == LEGACY_WORKSPACE_ID:
        return {
            "id": wid,
            "code": "",
            "name": "Session partagée",
            "owner": False,
            "can_manage": False,
        }
    email = str(session.get("velocity_email") or "").strip().lower() if has_request_context() else ""
    with WORKSPACE_DATA_LOCK:
        workspace = _workspace_by_id_unlocked(wid)
        if not workspace:
            return {"id": wid, "code": "", "name": "Session Velocity", "owner": False, "can_manage": False}
        return {
            "id": workspace.get("id"),
            "code": workspace.get("code"),
            "name": workspace.get("name"),
            "owner": bool(email and email == str(workspace.get("owner_email") or "").lower()),
            "can_manage": bool(email and email in _workspace_member_emails(workspace)),
            "members_count": len(_workspace_member_emails(workspace)),
        }


def _new_velocity_state():
    return {
        "version": APP_VERSION,
        "mode": "qualification",
        "circuit_id": "",
        "circuit_selected_at_ms": 0,
        "apex_session_title_seen_at_ms": 0,
        "connection": "HORS LIGNE",
        "live": {
            "status": "idle",
            "messages": 0,
            "last_message_at": None,
            "last_error": None,
            "websocket_url": None,
            "parsed_updates": 0,
            "last_frame_preview": None,
        },
        "followed_driver": "",
        "followed_locked": False,
        "followed_snapshot": None,
        "time_remaining": "—",
        "time_remaining_ms": None,
        "time_remaining_updated_at_ms": None,
        "time_remaining_end_at_ms": None,
        "apex_laps_remaining": "—",
        "current_lap": 0,
        "total_laps": 0,
        "session_best": {"driver": "—", "lap": "—"},
        "fastest_last_lap": {"driver": "—", "lap": "—"},
        "drivers": [],
        "penalties": [],
        "penalty_history": [],
        "comment_penalties": [],
        "comment_events": [],
        "quick_change": [],
        "qualif_crossing": None,
        "generic_alert": None,
        "developer_mode": False,
        "traffic_recording": False,
        "traffic_recording_started_at": None,
        "driver_message": None,
        "spotter": {
            "configured": False,
            "updated_at_ms": None,
            "queue_mode": 1,
            "setup_karts": ["X"],
            "setup_queue_files": [1],
            "queue": [],
            "maintenance": [],
            "incoming": [],
            "assignments": {},
            "kart_tracking_enabled": False,
            "mutation_at_ms": 0,
            "mode": "live",
            "app_release": APP_VERSION,
            "client_id": "server",
        },
        "spotter_registry": {},
        "kart_setup_mode": None,
        "kart_scoring_epoch": secrets.token_hex(8),
        "analyzer_rules": None,
        "analyzer_strategy": None,
    }


class _WorkspaceRuntime:
    def __init__(self, workspace_id):
        self.workspace_id = str(workspace_id or LEGACY_WORKSPACE_ID)
        self.state = _new_velocity_state()
        self.apex_table = ApexTable()
        self.protocol_engine = ProtocolEngine()
        safe = re.sub(r"[^A-Za-z0-9_-]+", "-", self.workspace_id).strip("-") or "legacy"
        self.event_store = ApexEventStore(APP_DIR / "recordings" / safe)
        self.race_state = RaceStateService(self.state)
        self.recent_frame_hashes = {}
        self.frame_lock = threading.Lock()

    def duplicate_frame(self, circuit_id, frame, window_ms=1200):
        """Évite qu'un même live soit interprété deux fois si deux appareils partagent la session."""
        now_ms = int(time.time() * 1000)
        digest = hashlib.sha1((str(circuit_id or "") + "\\0" + str(frame or "")).encode("utf-8", errors="replace")).hexdigest()
        with self.frame_lock:
            stale_before = now_ms - max(5000, window_ms * 4)
            for key, seen_at in list(self.recent_frame_hashes.items()):
                if seen_at < stale_before:
                    self.recent_frame_hashes.pop(key, None)
            previous = self.recent_frame_hashes.get(digest)
            self.recent_frame_hashes[digest] = now_ms
            return previous is not None and now_ms - previous <= window_ms


RUNTIME_LOCK = threading.RLock()
RUNTIMES = {}


def _runtime_for_workspace(workspace_id=None):
    wid = str(workspace_id or _current_workspace_id()).strip() or LEGACY_WORKSPACE_ID
    with RUNTIME_LOCK:
        runtime = RUNTIMES.get(wid)
        if runtime is None:
            runtime = _WorkspaceRuntime(wid)
            RUNTIMES[wid] = runtime
        return runtime


class _WorkspaceStateProxy(MutableMapping):
    def _target(self):
        return _runtime_for_workspace().state

    def __getitem__(self, key):
        return self._target()[key]

    def __setitem__(self, key, value):
        self._target()[key] = value

    def __delitem__(self, key):
        del self._target()[key]

    def __iter__(self):
        return iter(self._target())

    def __len__(self):
        return len(self._target())

    def get(self, key, default=None):
        return self._target().get(key, default)

    def update(self, *args, **kwargs):
        return self._target().update(*args, **kwargs)

    def setdefault(self, key, default=None):
        return self._target().setdefault(key, default)


class _WorkspaceObjectProxy:
    def __init__(self, attribute):
        object.__setattr__(self, "_attribute", attribute)

    def _target(self):
        return getattr(_runtime_for_workspace(), object.__getattribute__(self, "_attribute"))

    def __getattr__(self, name):
        return getattr(self._target(), name)


STATE = _WorkspaceStateProxy()
APEX_TABLE = _WorkspaceObjectProxy("apex_table")
PROTOCOL_ENGINE = _WorkspaceObjectProxy("protocol_engine")
EVENT_STORE = _WorkspaceObjectProxy("event_store")
RACE_STATE = _WorkspaceObjectProxy("race_state")


WEATHER_CACHE = {}
WEATHER_LOCATION_CACHE = {}
WEATHER_LOCK = threading.Lock()
DRIVER_MESSAGE_LOCK = threading.Lock()
SPOTTER_LOCK = threading.Lock()
ANALYZER_RULES_LOCK = threading.Lock()
ANALYZER_STRATEGY_LOCK = threading.Lock()
RACE_SESSION_LOCK = threading.Lock()
RACE_SESSION = None
TEAM_DATA_LOCK = threading.Lock()
TEAM_DATA_PATH = APP_DIR / "velocity_team_management.json"
TEAM_DATA_LAST_DB_HASH = ''
TEAM_DATA_DB_LAST_AT = 0.0

def _default_team_data():
    return {"teams": [], "invites": {}, "devices": {}, "active_session_id": None, "active_session_ids": {}, "sessions": [], "access_grants": {}}

def _load_team_data():
    try:
        if TEAM_DATA_PATH.exists():
            data = json.loads(TEAM_DATA_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                base = _default_team_data(); base.update(data); return base
    except Exception:
        pass
    return _default_team_data()

def _save_team_data(data, force_db=False, strict_db=False):
    global TEAM_DATA_LAST_DB_HASH, TEAM_DATA_DB_LAST_AT
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    # Security transitions must be committed to PostgreSQL before any local
    # mirror changes, otherwise a failed write could leave a phantom grant.
    if strict_db:
        if RECORDER_STORE is None:
            raise RuntimeError("Stockage PostgreSQL indisponible pour les droits d'accès")
        RECORDER_STORE.put_race_team_state(data)
        TEAM_DATA_LAST_DB_HASH = hashlib.sha256(raw.encode()).hexdigest()
        TEAM_DATA_DB_LAST_AT = time.monotonic()
    try:
        TEAM_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = TEAM_DATA_PATH.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(TEAM_DATA_PATH)
    except Exception:
        pass
    # Mirror team/session membership into the persistent Recorder database.
    # Do not connect to the database when no Session Course has ever started.
    # Limit incidental device heartbeat writes to 15s, without delaying an
    # important active-session creation or closure.
    if RECORDER_STORE is None:
        return
    now = time.monotonic()
    signature = hashlib.sha256(raw.encode()).hexdigest()
    if signature == TEAM_DATA_LAST_DB_HASH:
        return
    # Frequent paired-device heartbeat updates need not write the entire
    # Session Course document to PostgreSQL several times per second.
    if not force_db and now-TEAM_DATA_DB_LAST_AT<15:
        return
    try:
        RECORDER_STORE.put_race_team_state(data)
        TEAM_DATA_LAST_DB_HASH = signature
        TEAM_DATA_DB_LAST_AT = now
    except Exception:
        app.logger.exception("Sessions Course : sauvegarde Postgres impossible")
        if strict_db:
            raise

TEAM_DATA = _load_team_data()
TEAM_DATA_LAST_READ_AT = 0.0


def _refresh_team_data():
    global TEAM_DATA, TEAM_DATA_LAST_DB_HASH, TEAM_DATA_LAST_READ_AT
    if time.monotonic()-TEAM_DATA_LAST_READ_AT < 2.0:
        return
    with TEAM_DATA_LOCK:
        if time.monotonic()-TEAM_DATA_LAST_READ_AT < 2.0:
            return
        try:
            data = _spotter_persistent_store().get_race_team_state()
            if data and isinstance(data.get('sessions'),list):
                TEAM_DATA = data
                TEAM_DATA_LAST_DB_HASH = hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()
        except Exception:
            app.logger.warning('Device/workspace refresh could not reach shared state')
        TEAM_DATA_LAST_READ_AT = time.monotonic()

WEATHER_TTL_SECONDS = 300
WEATHER_LOCATION_TTL_SECONDS = 86400


def _json_urlopen(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"Velocity/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def _weather_location(circuit):
    now = datetime.now(timezone.utc).timestamp()
    circuit_id = str(circuit.get("id") or "")
    latitude = circuit.get("latitude")
    longitude = circuit.get("longitude")
    if latitude is not None and longitude is not None:
        return {
            "latitude": float(latitude),
            "longitude": float(longitude),
            "name": circuit.get("name") or circuit_id,
            "timezone": circuit.get("timezone") or "auto",
            "source": "circuit",
        }
    cached = WEATHER_LOCATION_CACHE.get(circuit_id)
    if cached and now - cached.get("cached_at", 0) < WEATHER_LOCATION_TTL_SECONDS:
        return cached
    query = str(circuit.get("name") or circuit_id).strip()
    country = str(circuit.get("country") or "").strip()
    params = {"name": query, "count": 10, "language": "fr", "format": "json"}
    url = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode(params)
    data = _json_urlopen(url)
    results = data.get("results") or []
    if not results and query:
        simplified = re.sub(r"\b(karting|circuit|racing|indoor|outdoor|loisir|concept|club|rko|rkc|pks|brk)\b", " ", query, flags=re.I)
        simplified = re.sub(r"\s+", " ", simplified).strip(" -")
        candidates = [simplified]
        words = re.findall(r"[A-Za-zÀ-ÿ0-9'-]+", simplified or query)
        if words:
            candidates.extend([words[-1], " ".join(words[-2:])])
        for candidate in dict.fromkeys(item for item in candidates if item):
            if candidate.lower() == query.lower():
                continue
            params["name"] = candidate
            data = _json_urlopen("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode(params))
            results = data.get("results") or []
            if results:
                break
    if not results:
        raise ValueError(f"Localisation météo introuvable pour {query}")
    country_lower = country.lower()
    def score(item):
        value = 0
        if country_lower and str(item.get("country") or "").lower() == country_lower:
            value += 20
        label = " ".join(str(item.get(k) or "") for k in ("name", "admin1", "admin2", "admin3")).lower()
        for token in re.findall(r"[a-zà-ÿ0-9]+", query.lower()):
            if len(token) >= 4 and token in label:
                value += 3
        value += min(float(item.get("population") or 0) / 1_000_000, 5)
        return value
    best = max(results, key=score)
    location = {
        "latitude": float(best["latitude"]),
        "longitude": float(best["longitude"]),
        "name": best.get("name") or query,
        "admin1": best.get("admin1"),
        "country": best.get("country") or country,
        "timezone": best.get("timezone") or "auto",
        "source": "geocoding",
        "cached_at": now,
    }
    WEATHER_LOCATION_CACHE[circuit_id] = location
    return location


def _met_symbol_parts(symbol_code):
    symbol = str(symbol_code or "cloudy").strip().lower()
    is_day = not symbol.endswith("_night")
    base = re.sub(r"_(day|night|polartwilight)$", "", symbol)
    return base, is_day


def _weather_icon_from_met_symbol(symbol_code):
    base, is_day = _met_symbol_parts(symbol_code)
    if base in {"clearsky", "fair"}:
        return "clear-day" if is_day else "clear-night"
    if base in {"partlycloudy"}:
        return "partly-cloudy-day" if is_day else "partly-cloudy-night"
    if base in {"cloudy"}:
        return "cloudy"
    if "fog" in base:
        return "fog"
    if "thunder" in base:
        return "thunderstorm"
    if "snow" in base or "sleet" in base:
        return "snow"
    if "heavyrain" in base:
        return "rain-heavy"
    if "rain" in base or "showers" in base:
        return "rain"
    if "drizzle" in base:
        return "drizzle"
    return "cloudy"


def _weather_label_from_met_symbol(symbol_code):
    base, _ = _met_symbol_parts(symbol_code)
    labels = {
        "clearsky": "Ciel dégagé",
        "fair": "Peu nuageux",
        "partlycloudy": "Partiellement nuageux",
        "cloudy": "Couvert",
        "fog": "Brouillard",
        "lightrain": "Pluie faible",
        "rain": "Pluie",
        "heavyrain": "Forte pluie",
        "lightrainshowers": "Averses faibles",
        "rainshowers": "Averses",
        "heavyrainshowers": "Fortes averses",
        "lightsnow": "Neige faible",
        "snow": "Neige",
        "heavysnow": "Forte neige",
        "lightsnowshowers": "Averses de neige faibles",
        "snowshowers": "Averses de neige",
        "heavysnowshowers": "Fortes averses de neige",
        "lightsleet": "Faible neige fondue",
        "sleet": "Neige fondue",
        "heavysleet": "Forte neige fondue",
    }
    if base in labels:
        return labels[base]
    if "thunder" in base:
        return "Orage"
    if "snow" in base:
        return "Neige"
    if "sleet" in base:
        return "Neige fondue"
    if "rain" in base or "showers" in base:
        return "Pluie"
    return "Conditions variables"


def _met_request(location):
    params = {
        "lat": f"{float(location['latitude']):.5f}",
        "lon": f"{float(location['longitude']):.5f}",
    }
    altitude = location.get("altitude")
    if altitude is not None:
        params["altitude"] = int(round(float(altitude)))
    url = "https://api.met.no/weatherapi/locationforecast/2.0/complete?" + urllib.parse.urlencode(params)
    user_agent = os.environ.get(
        "MET_NO_USER_AGENT",
        f"Velocity/{APP_VERSION} (weather client; contact via application owner)",
    )
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def _met_period(entry):
    data = entry.get("data") or {}
    for key in ("next_1_hours", "next_6_hours", "next_12_hours"):
        period = data.get(key)
        if isinstance(period, dict):
            return period, key
    return {}, None


def _met_row(entry, local_zone):
    raw_time = entry.get("time")
    if not raw_time:
        return None
    try:
        dt = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_local = dt.astimezone(local_zone)
    except Exception:
        return None
    data = entry.get("data") or {}
    instant = ((data.get("instant") or {}).get("details") or {})
    period, period_key = _met_period(entry)
    summary = period.get("summary") or {}
    details = period.get("details") or {}
    symbol = summary.get("symbol_code") or "cloudy"
    probability = details.get("probability_of_precipitation")
    precipitation = details.get("precipitation_amount")
    return {
        "dt": dt_local,
        "temperature": instant.get("air_temperature"),
        "wind_speed": instant.get("wind_speed"),
        "wind_gusts": instant.get("wind_speed_of_gust"),
        "humidity": instant.get("relative_humidity"),
        "cloud_fraction": instant.get("cloud_area_fraction"),
        "probability": probability,
        "precipitation": precipitation,
        "symbol": symbol,
        "period": period_key,
    }


def _weather_for_circuit(circuit):
    circuit_id = str(circuit.get("id") or "")
    now_ts = datetime.now(timezone.utc).timestamp()
    cached = WEATHER_CACHE.get(circuit_id)
    if cached and now_ts - cached.get("cached_at", 0) < WEATHER_TTL_SECONDS:
        return cached["payload"]

    location = _weather_location(circuit)
    circuit_timezone = str(circuit.get("timezone") or location.get("timezone") or "UTC")
    try:
        local_zone = ZoneInfo(circuit_timezone)
    except Exception:
        local_zone = timezone.utc
        circuit_timezone = "UTC"

    met_data = _met_request(location)
    entries = (((met_data.get("properties") or {}).get("timeseries")) or [])
    rows = [row for row in (_met_row(entry, local_zone) for entry in entries) if row]
    rows.sort(key=lambda row: row["dt"])
    if not rows:
        raise ValueError("MET Norway n'a renvoyé aucune prévision exploitable")

    now_local = datetime.now(timezone.utc).astimezone(local_zone)
    first_slot_local = now_local.replace(minute=0, second=0, microsecond=0)
    if now_local.minute >= 30:
        first_slot_local += timedelta(hours=1)

    selected = [row for row in rows if row["dt"] >= first_slot_local][:12]
    if len(selected) < 6:
        selected = [row for row in rows if row["dt"] >= now_local - timedelta(hours=1)][:12]
    if len(selected) < 6:
        selected = rows[:12]

    timeline = []
    for row in selected:
        local_dt = row["dt"]
        timeline.append({
            "timestamp": int(local_dt.astimezone(timezone.utc).timestamp()),
            "time": local_dt.isoformat(timespec="minutes"),
            "display_time": local_dt.strftime("%H:%M"),
            "temperature": row.get("temperature"),
            "probability": row.get("probability"),
            "precipitation": row.get("precipitation"),
            "rain": row.get("precipitation"),
            "weather_code": row.get("symbol"),
            "label": _weather_label_from_met_symbol(row.get("symbol")),
            "icon": _weather_icon_from_met_symbol(row.get("symbol")),
            "wind_speed": row.get("wind_speed"),
            "wind_gusts": row.get("wind_gusts"),
            "period": row.get("period"),
        })

    current_row = min(rows, key=lambda row: abs((row["dt"] - now_local).total_seconds()))
    next_rain = None
    for row in rows:
        if row["dt"] < now_local:
            continue
        precipitation = float(row.get("precipitation") or 0)
        probability = row.get("probability")
        symbol = str(row.get("symbol") or "")
        if precipitation >= 0.1 or (probability is not None and float(probability) >= 45) or any(token in symbol for token in ("rain", "sleet", "snow", "thunder")):
            next_rain = {
                "timestamp": int(row["dt"].astimezone(timezone.utc).timestamp()),
                "time": row["dt"].isoformat(timespec="minutes"),
                "display_time": row["dt"].strftime("%H:%M"),
                "probability": probability,
                "precipitation": row.get("precipitation"),
                "weather_code": symbol,
                "label": _weather_label_from_met_symbol(symbol),
            }
            break

    current_symbol = current_row.get("symbol") or "cloudy"
    payload_data = {
        "circuit_id": circuit_id,
        "circuit_name": circuit.get("name"),
        "location": location,
        "timezone": circuit_timezone,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "MET Norway Locationforecast 2.0",
        "current": {
            "temperature": current_row.get("temperature"),
            "apparent_temperature": None,
            "precipitation": current_row.get("precipitation"),
            "rain": current_row.get("precipitation"),
            "weather_code": current_symbol,
            "label": _weather_label_from_met_symbol(current_symbol),
            "icon": _weather_icon_from_met_symbol(current_symbol),
            "wind_speed": current_row.get("wind_speed"),
            "wind_gusts": current_row.get("wind_gusts"),
            "is_day": not str(current_symbol).endswith("_night"),
            "time": current_row["dt"].isoformat(timespec="minutes"),
        },
        "next_rain": next_rain,
        "timeline": timeline,
        "hourly_debug": {
            "times_received": len(rows),
            "slots_built": len(timeline),
            "first_slot_local": first_slot_local.isoformat(timespec="minutes"),
            "source": "met_no_locationforecast_complete",
        },
    }
    WEATHER_CACHE[circuit_id] = {"cached_at": now_ts, "payload": payload_data}
    return payload_data


LIVE_LOCK = threading.Lock()
LIVE_THREAD = None
LIVE_STOP = threading.Event()
LIVE_WS = None


LOG_MANAGER = ApexLogManager(APP_DIR)
LOG_FILE = LOG_MANAGER.live_file
TRAFFIC_IN_FILE = LOG_MANAGER.traffic_in_file
TRAFFIC_OUT_FILE = LOG_MANAGER.traffic_out_file
TRAFFIC_LOCK = LOG_MANAGER.traffic_lock


def write_live_log(message):
    LOG_MANAGER.write_live(message)


def write_traffic(direction, message):
    LOG_MANAGER.write_traffic(direction, message, enabled=STATE.get("traffic_recording", False))

def set_live_status(status, connection, error=None):
    with LIVE_LOCK:
        STATE["live"]["status"] = status
        STATE["connection"] = connection
        STATE["live"]["last_error"] = error


def stop_live_connection():
    global LIVE_WS
    LIVE_STOP.set()
    ws = LIVE_WS
    if ws is not None:
        try:
            ws.close()
        except Exception:
            pass
    LIVE_WS = None


def start_live_connection(circuit_id):
    global LIVE_THREAD
    stop_live_connection()
    LIVE_STOP.clear()
    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit or not circuit.get("websocket_url"):
        set_live_status("error", "CONFIG INCOMPLÈTE", "Aucune URL WebSocket configurée")
        return
    STATE["live"].update({
        "status": "connecting", "messages": 0, "last_message_at": None,
        "last_error": None, "websocket_url": circuit["websocket_url"],
        "parsed_updates": 0, "last_frame_preview": None
    })
    STATE["connection"] = "CONNEXION…"
    LIVE_THREAD = threading.Thread(target=live_worker, args=(circuit,), daemon=True)
    LIVE_THREAD.start()


APEX_UPDATE_RE = re.compile(r"^r(?P<row>\d+)(?:c(?P<column>\d+))?\|(?P<code>[^|]*)\|(?P<value>.*?)(?:\|)?$")


def parse_apex_frame(message):
    """Parse les mises à jour élémentaires du protocole texte Apex.

    Le mapping métier des colonnes dépend de la configuration du circuit ; cette
    fonction compte et journalise les mises à jour sans inventer leur signification.
    """
    if not isinstance(message, str):
        return []
    updates = []
    for raw_line in message.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = APEX_UPDATE_RE.match(line)
        if not match:
            continue
        item = match.groupdict()
        item["row"] = int(item["row"])
        item["column"] = int(item["column"]) if item["column"] else None
        item["raw"] = line
        updates.append(item)
    return updates


def live_worker(circuit):
    global LIVE_WS
    if websocket is None:
        set_live_status("error", "MODULE MANQUANT", "Installe websocket-client via pip3 install -r requirements.txt")
        return

    url = circuit["websocket_url"]
    request_message = (circuit.get("session_request") or "").strip()
    write_live_log(f"Connexion à {circuit['name']} — {url}")

    def on_open(ws):
        set_live_status("connected", "LIVE")
        write_live_log("WebSocket connecté")
        if request_message:
            ws.send(request_message)
            write_traffic("OUT", request_message)
            write_live_log(f"Requête envoyée : {request_message}")

    def on_message(ws, message):
        now = datetime.now().isoformat(timespec="seconds")
        preview = message if isinstance(message, str) else repr(message)
        write_traffic("IN", message)
        updates = parse_apex_frame(message)
        with LIVE_LOCK:
            STATE["live"]["messages"] += 1
            STATE["live"]["parsed_updates"] += len(updates)
            STATE["live"]["last_message_at"] = now
            STATE["live"]["last_frame_preview"] = preview[:180].replace("\n", " · ")
            STATE["live"]["status"] = "receiving"
            STATE["connection"] = "LIVE • DONNÉES"
        write_live_log(f"RX {preview[:4000]}")
        if updates:
            write_live_log(f"PARSED {len(updates)} mise(s) à jour Apex")

    def on_error(ws, error):
        if LIVE_STOP.is_set():
            return
        message = str(error)
        set_live_status("error", "ERREUR LIVE", message)
        write_live_log(f"ERREUR {message}")

    def on_close(ws, code, reason):
        if LIVE_STOP.is_set():
            return
        set_live_status("closed", "LIVE DÉCONNECTÉ", f"{code or ''} {reason or ''}".strip() or None)
        write_live_log(f"Fermeture {code} {reason}")

    retry_delay = 5
    while not LIVE_STOP.is_set():
        try:
            set_live_status("connecting", "CONNEXION…")
            LIVE_WS = websocket.WebSocketApp(
                url,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close,
                header=[
                    "User-Agent: Mozilla/5.0 Velocity/3.1",
                    "Cache-Control: no-cache",
                    "Pragma: no-cache",
                ],
            )
            LIVE_WS.run_forever(
                ping_interval=20,
                ping_timeout=10,
                suppress_origin=False,
                origin=circuit.get("live_url") or "https://live.apex-timing.com",
            )
        except Exception as exc:
            if LIVE_STOP.is_set():
                break
            set_live_status("error", "ERREUR LIVE", str(exc))
            write_live_log(f"EXCEPTION {exc}")
        finally:
            LIVE_WS = None

        if LIVE_STOP.is_set():
            break
        set_live_status("retrying", f"RECONNEXION DANS {retry_delay} S")
        write_live_log(f"Nouvelle tentative dans {retry_delay} secondes")
        LIVE_STOP.wait(retry_delay)


def time_to_seconds(value):
    return RACE_STATE.time_to_seconds(value)


def fmt_delta(seconds):
    return RACE_STATE.fmt_delta(seconds)


def driver_by_name(name):
    return RACE_STATE.driver_by_name(name)


def sync_state_from_race(snapshot, interpreted_events=None):
    return RACE_STATE.sync_state_from_race(snapshot, interpreted_events)


def payload():
    data = RACE_STATE.payload()
    now_ms = int(time.time() * 1000)
    with DRIVER_MESSAGE_LOCK:
        message = STATE.get("driver_message")
        if message:
            target = driver_by_name(message.get("target_driver"))
            if not message.get("delivered_at_ms") and target:
                current_laps = int(target.get("laps") or 0)
                baseline_laps = int(message.get("baseline_laps") or 0)
                if current_laps > baseline_laps:
                    message["delivered_at_ms"] = now_ms
                    message["delivery_reason"] = "line_crossing"
            delivered_at = message.get("delivered_at_ms")
            if delivered_at and now_ms - int(delivered_at) >= 15000:
                STATE["driver_message"] = None
                message = None
        data["driver_message"] = deepcopy(message) if message else None
    with SPOTTER_LOCK:
        data["spotter"] = deepcopy(STATE.get("spotter") or {})
    with ANALYZER_RULES_LOCK:
        data["analyzer_rules"] = deepcopy(STATE.get("analyzer_rules"))
    with ANALYZER_STRATEGY_LOCK:
        data["analyzer_strategy"] = deepcopy(STATE.get("analyzer_strategy"))
    data["workspace"] = _workspace_public()
    return data


def _team_public(team):
    if not isinstance(team, dict):
        return None
    return deepcopy(team)


def _member_by_id(data, member_id):
    for team in data.get("teams", []):
        for member in team.get("members", []):
            if str(member.get("id")) == str(member_id):
                return team, member
    return None, None


def _session_by_id(data, session_id):
    for session in data.get("sessions", []):
        if str(session.get("id")) == str(session_id):
            return session
    return None


def _active_session_for_workspace(data, workspace_id=None):
    wid = str(workspace_id or _current_workspace_id()).strip() or LEGACY_WORKSPACE_ID
    mapping = data.setdefault("active_session_ids", {})
    sid = str(mapping.get(wid) or "").strip()
    current = _session_by_id(data, sid) if sid else None
    if current and current.get("status") == "active":
        return current
    # Migration douce : une ancienne session sans workspace appartient au runtime LEGACY.
    legacy_sid = str(data.get("active_session_id") or "").strip()
    legacy = _session_by_id(data, legacy_sid) if legacy_sid else None
    if wid == LEGACY_WORKSPACE_ID and legacy and legacy.get("status") == "active":
        return legacy
    candidates = [
        item for item in data.get("sessions", [])
        if item.get("status") == "active" and str(item.get("workspace_id") or LEGACY_WORKSPACE_ID) == wid
    ]
    if not candidates:
        mapping.pop(wid, None)
        return None
    candidates.sort(key=lambda item: int(item.get("created_at_ms") or 0), reverse=True)
    current = candidates[0]
    mapping[wid] = current.get("id")
    return current


def _set_active_session_for_workspace(data, workspace_id, session_id):
    wid = str(workspace_id or LEGACY_WORKSPACE_ID).strip() or LEGACY_WORKSPACE_ID
    mapping = data.setdefault("active_session_ids", {})
    if session_id:
        mapping[wid] = str(session_id)
    else:
        mapping.pop(wid, None)
    if wid == LEGACY_WORKSPACE_ID:
        data["active_session_id"] = str(session_id) if session_id else None


def _race_session_public(session, include_assignments=True):
    if not isinstance(session, dict):
        return None
    public = {
        "id": session.get("id"), "name": session.get("name"), "status": session.get("status"),
        "circuit_id": session.get("circuit_id"), "circuit_name": session.get("circuit_name"),
        "followed_driver": session.get("followed_driver"), "pilot_focus_driver": session.get("pilot_focus_driver") or session.get("followed_driver"), "pilot_focus_apex_row": session.get("pilot_focus_apex_row"), "team_id": session.get("team_id"),
        "team_name": session.get("team_name"), "workspace_id": session.get("workspace_id"), "created_at_ms": session.get("created_at_ms"),
        "ended_at_ms": session.get("ended_at_ms"),
        "recorder_id": session.get("recorder_id"), "recorder_status": session.get("recorder_status"),
    }
    if include_assignments:
        public["assignments"] = deepcopy(session.get("assignments") or {})
    return public


def _device_id_from_request():
    return str(request.headers.get("X-Velocity-Device") or request.cookies.get("velocity_device_id") or "").strip()


@app.get("/login")
def velocity_login_page():
    if _velocity_is_authorized():
        return redirect("/")
    return render_template("login.html", google_ready=_velocity_google_configured())

@app.get("/auth/google")
def velocity_google_login():
    if not _velocity_google_configured():
        return render_template("login.html", google_ready=False, auth_error="Google OAuth n'est pas encore configuré sur Render."), 503
    state = secrets.token_urlsafe(32)
    session["oauth_state"] = state
    redirect_uri = _velocity_external_base() + "/auth/google/callback"
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return redirect("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params))

@app.get("/auth/google/callback")
def velocity_google_callback():
    if request.args.get("state") != session.pop("oauth_state", None):
        abort(400)
    code = request.args.get("code")
    if not code:
        return render_template("login.html", google_ready=True, auth_error="Connexion Google annulée ou refusée."), 401
    redirect_uri = _velocity_external_base() + "/auth/google/callback"
    token_body = urllib.parse.urlencode({
        "code": code,
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=token_body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            token_data = json.loads(resp.read().decode("utf-8"))
        access_token = token_data.get("access_token")
        if not access_token:
            raise ValueError("Jeton Google absent")
        user_req = urllib.request.Request(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urllib.request.urlopen(user_req, timeout=10) as resp:
            user = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return render_template("login.html", google_ready=True, auth_error="Impossible de vérifier le compte Google."), 401
    email = str(user.get("email") or "").strip().lower()
    if not user.get("email_verified") or email not in _velocity_allowed_emails():
        session.clear()
        return render_template("login.html", google_ready=True, denied_email=email), 403
    session.clear()
    session["velocity_email"] = email
    session["velocity_name"] = str(user.get("name") or "")
    session.permanent = True
    return redirect("/")

@app.get("/logout")
def velocity_logout():
    session.clear()
    response = redirect("/login")
    # La déconnexion retire aussi l'identité d'appareil de ce navigateur :
    # Velocity ne doit plus rester accessible sur l'ordinateur après logout.
    response.delete_cookie("velocity_device_id")
    response.delete_cookie("velocity_access_device")
    return response


def _velocity_paired_device():
    """Retourne l'appareil associé si le cookie/header correspond à un membre connu."""
    device_id = _device_id_from_request()
    if not device_id:
        return None
    with TEAM_DATA_LOCK:
        dev = TEAM_DATA.get("devices", {}).get(str(device_id))
        return deepcopy(dev) if dev else None


def _velocity_invite_session_valid():
    """Autorisation temporaire pendant l'écran d'association via QR/lien membre."""
    token = str(session.get("velocity_invite_token") or "").strip()
    if not token:
        return False
    with TEAM_DATA_LOCK:
        invite = TEAM_DATA.get("invites", {}).get(token)
        return bool(invite and not invite.get("revoked"))


def _velocity_member_access():
    return bool(_velocity_paired_device() or _velocity_invite_session_valid())


VELOCITY_ACCESS_MODES = frozenset(("qualification", "sprint", "endurance", "spotter", "analyzer"))
VELOCITY_ACCESS_COOKIE = "velocity_access_device"


def _velocity_guest_runtime_id(grant):
    # Server-generated grant ids cannot be supplied by the browser.
    return "ACCESS-" + str(grant.get("id") or "")


def _velocity_access_device_id():
    # Never authorize a grant using a user-supplied X-Velocity-Device header.
    return str(request.cookies.get(VELOCITY_ACCESS_COOKIE) or "").strip()


def _velocity_access_grant():
    """Validate on every HTTP request; reuse that decision inside the SAME request.

    Access rights are never cached across requests. A revoke/expiry therefore
    keeps the existing shared-store refresh semantics (<= 2 seconds), while
    index, workspace, state and guard no longer repeat the SQL-backed lookup.
    """
    if not has_request_context() or VELOCITY_EMERGENCY_PUBLIC:
        return None
    if hasattr(g, "velocity_validated_grant"):
        return g.velocity_validated_grant
    g.velocity_validated_grant = None
    device_id = _velocity_access_device_id()
    if not device_id:
        return None
    _refresh_team_data()
    now_ms = int(time.time() * 1000)
    with TEAM_DATA_LOCK:
        for grant in (TEAM_DATA.get("access_grants") or {}).values():
            if (isinstance(grant, dict) and not grant.get("revoked")
                and str(grant.get("bound_device_id") or "") == device_id
                and now_ms < int(grant.get("expires_at_ms") or 0)
                and set(grant.get("modes") or []).issubset(VELOCITY_ACCESS_MODES)
                and bool(grant.get("modes"))):
                g.velocity_validated_grant = deepcopy(grant)
                break
    return g.velocity_validated_grant


def _velocity_access_public(grant):
    return {key: grant.get(key) for key in ("id", "name", "modes", "workspace_id",
            "expires_at_ms")}


def _velocity_access_store_ready():
    manager = _get_recorder_manager()  # does not launch a recorder
    return bool(manager.store.persistent) if os.environ.get("RENDER") == "true" else True


@app.post("/api/access-grants")
def create_access_grant():
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte administrateur requis."), 403
    body = request.get_json(silent=True) or {}
    name = str(body.get("name") or "").strip()[:80]
    modes = body.get("modes") or []
    if not name or len(name) < 2:
        return jsonify(ok=False, error="Nom de l'utilisateur requis (2 caractères minimum)."), 400
    if not isinstance(modes, list) or not modes or len(modes) > 5 or any(mode not in VELOCITY_ACCESS_MODES for mode in modes):
        return jsonify(ok=False, error="Sélectionnez entre 1 et 5 modes Velocity valides."), 400
    try:
        hours = int(body.get("hours", 3))
    except (ValueError, TypeError):
        hours = 0
    if hours not in (1, 3, 6, 12, 24, 48, 72, 168):
        return jsonify(ok=False, error="Durée non autorisée."), 400
    try:
        if not _velocity_access_store_ready():
            raise RuntimeError("Base SQL persistante obligatoire sur Render")
    except Exception:
        return jsonify(ok=False, error="Stockage des invitations indisponible."), 503
    wid = _current_workspace_id()
    # Access grants authorize Velocity modes, never a specific circuit, race
    # session, team or driver. The invited user chooses their circuit and Focus.
    raw_token = secrets.token_urlsafe(32)
    now_ms = int(time.time() * 1000)
    entry = {"id": secrets.token_hex(8).upper(), "name": name,
             "name_key": name.casefold(), "token_hash": hashlib.sha256(raw_token.encode()).hexdigest(),
             "modes": sorted(set(modes)), "workspace_id": wid,
             "bound_device_id": "", "created_at_ms": now_ms,
             "expires_at_ms": now_ms + hours * 3600000, "revoked": False}
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        original = deepcopy(TEAM_DATA.get("access_grants") or {})
        grants = TEAM_DATA.setdefault("access_grants", {})
        # A new invitation invalidates every previous grant for this name,
        # across all devices, without accumulating permissions.
        for previous in grants.values():
            if (previous.get("workspace_id") == wid and previous.get("name_key") == name.casefold()):
                previous["revoked"] = True
        grants[entry["id"]] = entry
        if len(grants) > 500:
            for obsolete in sorted(grants, key=lambda key: int(grants[key].get("created_at_ms") or 0)):
                if len(grants) <= 400:
                    break
                if obsolete != entry["id"] and (grants[obsolete].get("revoked") or now_ms >= int(grants[obsolete].get("expires_at_ms") or 0)):
                    del grants[obsolete]
        try:
            _save_team_data(TEAM_DATA, force_db=True, strict_db=True)
        except Exception:
            TEAM_DATA["access_grants"] = original
            return jsonify(ok=False, error="Impossible d'enregistrer l'accès en SQL."), 503
    return jsonify(ok=True, id=entry["id"], link=f"{_velocity_external_base()}/access/{raw_token}",
                   expires_at_ms=entry["expires_at_ms"]), 201


VELOCITY_REMOTE_FOCUS_TTL_MS = 40000
VELOCITY_REMOTE_FOCUS_MODES = frozenset(("qualification", "endurance"))


def _velocity_focus_store():
    # Independent SQL rows: no Session Course creation, no Apex worker.
    return _get_recorder_manager().store


def _velocity_focus_presence_public(presence, now_ms):
    if not isinstance(presence, dict) or now_ms - int(presence.get('seen_at_ms') or 0) > VELOCITY_REMOTE_FOCUS_TTL_MS:
        return None
    if presence.get('mode') not in VELOCITY_REMOTE_FOCUS_MODES or not presence.get('session_id'):
        return None
    return {key: presence.get(key) for key in ('mode', 'session_id', 'circuit_id',
                                               'circuit_name', 'followed_driver', 'seen_at_ms', 'teams')}


@app.post("/api/access/focus-presence")
def report_access_focus_presence():
    grant = _velocity_access_grant()
    if not grant:
        return jsonify(ok=False, error="Accès invité requis."), 403
    body = request.get_json(silent=True) or {}
    mode = str(body.get('mode') or '').strip()
    if mode and (mode not in VELOCITY_REMOTE_FOCUS_MODES or mode not in set(grant.get('modes') or [])):
        return jsonify(ok=False, error="Mode Focus non autorisé."), 403
    session_id = str(body.get('session_id') or '')[:80] if mode else ''
    circuit_id = str(body.get('circuit_id') or '')[:80] if mode else ''
    # The invited user may choose any configured circuit. The browser reports
    # its live UI circuit; avoid cross-worker STATE checks (WebSockets/runtime
    # live in one worker while the heartbeat can reach another worker).
    if mode and (not session_id or not circuit_id):
        return jsonify(ok=False, error="Circuit Focus invalide."), 400
    known = {str(c.get('id') or ''): str(c.get('name') or c.get('id') or '')
             for c in load_circuits()}
    if mode and circuit_id not in known:
        return jsonify(ok=False, error="Circuit inconnu."), 400
    reported = body.get('teams') or []
    if not isinstance(reported, list) or len(reported) > 150:
        return jsonify(ok=False, error="Liste des équipes invalide."), 400
    teams = []
    for item in reported if mode else []:
        if not isinstance(item, dict):
            continue
        name = str(item.get('driver') or '').strip()[:120]
        if not name:
            continue
        row = item.get('apex_row')
        try: row = int(row) if row is not None and str(row) != '' else None
        except (ValueError, TypeError): row = None
        if row is not None and not (0 <= row <= 10000):
            row = None
        teams.append({'driver': name, 'apex_row': row})
    presence = {'mode': mode, 'session_id': session_id,
                'circuit_id': circuit_id, 'circuit_name': known.get(circuit_id, ''),
                'followed_driver': str(body.get('followed_driver') or '').strip()[:120] if mode else '',
                'teams': teams, 'seen_at_ms': int(time.time() * 1000)}
    try:
        _velocity_focus_store().put_access_focus_presence(str(grant['id']), presence)
    except Exception:
        app.logger.exception('Focus invité : présence indisponible')
        return jsonify(ok=False, error="État Focus indisponible."), 503
    return jsonify(ok=True)


@app.get("/api/access/focus-command")
def get_access_focus_command():
    grant = _velocity_access_grant()
    if not grant:
        return jsonify(ok=False, error="Accès invité requis."), 403
    try:
        record = _velocity_focus_store().get_access_focus_control(str(grant['id']))
    except Exception:
        return jsonify(ok=False, error="Commande Focus indisponible."), 503
    presence = _velocity_focus_presence_public(record.get('presence'), int(time.time()*1000))
    command = record.get('command') or {}
    if not presence or not command or (command.get('session_id') != presence.get('session_id')
            or command.get('mode') != presence.get('mode')
            or command.get('circuit_id') != presence.get('circuit_id')):
        return jsonify(ok=True, command=None)
    return jsonify(ok=True, command=command)


@app.post("/api/access-grants/<grant_id>/focus")
def set_access_remote_focus(grant_id):
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Administrateur requis."), 403
    _refresh_team_data()
    wid = _current_workspace_id()
    now_ms = int(time.time() * 1000)
    with TEAM_DATA_LOCK:
        grant = deepcopy(TEAM_DATA.get('access_grants', {}).get(str(grant_id)))
    if not grant or grant.get('workspace_id') != wid:
        return jsonify(ok=False, error="Utilisateur introuvable."), 404
    if grant.get('revoked') or not grant.get('bound_device_id') or now_ms >= int(grant.get('expires_at_ms') or 0):
        return jsonify(ok=False, error="L'accès utilisateur n'est plus actif."), 409
    try:
        store = _velocity_focus_store()
        control = store.get_access_focus_control(str(grant_id))
    except Exception:
        return jsonify(ok=False, error="Suivi Focus indisponible."), 503
    presence = _velocity_focus_presence_public(control.get('presence'), now_ms)
    if not presence or presence['mode'] not in set(grant.get('modes') or []):
        return jsonify(ok=False, error="Cet utilisateur n'est plus en Focus."), 409
    body = request.get_json(silent=True) or {}
    target_name = str(body.get('driver') or '').strip()
    target_row = body.get('apex_row')
    # Pick only an exact team from the guest's currently reported circuit;
    # the server never touches the admin's own current followed driver.
    team = next((t for t in (presence.get('teams') or []) if
                 t.get('driver') == target_name and str(t.get('apex_row') or '') == str(target_row or '')), None)
    if not team:
        return jsonify(ok=False, error="Équipe absente du classement du pilote."), 409
    command = {'id': secrets.token_hex(12), 'session_id': presence['session_id'],
               'circuit_id': presence['circuit_id'], 'mode': presence['mode'],
               'driver': target_name, 'apex_row': team.get('apex_row'), 'sent_at_ms': now_ms}
    try:
        store.put_access_focus_command(str(grant_id), command)
    except Exception:
        app.logger.exception('Commande Focus distant indisponible')
        return jsonify(ok=False, error="Commande non enregistrée."), 503
    return jsonify(ok=True, command_id=command['id'], driver=target_name)


@app.get("/api/access-grants")
def list_access_grants():
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte administrateur requis."), 403
    wid = _current_workspace_id()
    _refresh_team_data()
    now_ms = int(time.time()*1000)
    with TEAM_DATA_LOCK:
        grants = [_velocity_access_public(g) | {"revoked": bool(g.get("revoked")),
                   "active": bool(not g.get("revoked") and now_ms < int(g.get("expires_at_ms") or 0)),
                   "activated": bool(g.get("bound_device_id"))}
                  for g in TEAM_DATA.get("access_grants", {}).values() if g.get("workspace_id") == wid]
    try:
        controls = _velocity_focus_store().list_access_focus_controls([g['id'] for g in grants if g.get('activated') and g.get('active')])
    except Exception:
        controls = {}
    for grant_item in grants:
        record = controls.get(grant_item['id']) or {}
        grant_item['focus_presence'] = _velocity_focus_presence_public(record.get('presence'), now_ms)
        # The admin sees status, never any access cookie or bearer token.
        cmd = record.get('command') or {}
        grant_item['focus_command'] = {'driver': cmd.get('driver'), 'sent_at_ms': cmd.get('sent_at_ms')} if cmd else None
    return jsonify(ok=True, grants=sorted(grants, key=lambda g: int(g.get("expires_at_ms") or 0), reverse=True))


@app.post("/api/access-grants/<grant_id>/revoke")
def revoke_access_grant(grant_id):
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte administrateur requis."), 403
    wid = _current_workspace_id()
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        grant = TEAM_DATA.get("access_grants", {}).get(str(grant_id))
        if not grant or grant.get("workspace_id") != wid:
            return jsonify(ok=False, error="Accès introuvable."), 404
        original = bool(grant.get("revoked"))
        grant["revoked"] = True
        try:
            _save_team_data(TEAM_DATA, force_db=True, strict_db=True)
        except Exception:
            grant["revoked"] = original
            return jsonify(ok=False, error="Révocation non enregistrée."), 503
    return jsonify(ok=True)


@app.get("/access/<token>")
def access_invitation(token):
    if VELOCITY_EMERGENCY_PUBLIC:
        return redirect("/")
    # The access link only displays the universal Velocity onboarding screen.
    # Device activation requires a POST to avoid link-preview bot claims.
    digest = hashlib.sha256(str(token).encode()).hexdigest() if len(str(token)) >= 32 else ""
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        grant = next((deepcopy(g) for g in TEAM_DATA.get("access_grants", {}).values()
                      if digest and secrets.compare_digest(str(g.get("token_hash") or ""), digest)), None)
    valid = bool(grant and not grant.get("revoked") and int(grant.get("expires_at_ms") or 0) > int(time.time()*1000))
    response = app.make_response(render_template("access_invite.html", app_version=APP_VERSION,
        token=str(token) if valid else "", valid=valid,
        grant=_velocity_access_public(grant) if valid else {}))
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response, (200 if valid else 410)


@app.post("/api/access/activate")
def activate_access_grant():
    body = request.get_json(silent=True) or {}
    raw = str(body.get("token") or "").strip()
    if raw.startswith("http"):
        try:
            parsed = urllib.parse.urlsplit(raw)
            if parsed.netloc != request.host or not parsed.path.startswith("/access/"):
                return jsonify(ok=False, error="Lien Velocity invalide."), 400
            raw = parsed.path.split("/access/", 1)[1].strip("/")
        except ValueError:
            return jsonify(ok=False, error="Lien Velocity invalide."), 400
    if len(raw) < 32 or len(raw) > 200:
        return jsonify(ok=False, error="Invitation invalide."), 400
    digest = hashlib.sha256(raw.encode()).hexdigest()
    try:
        if not _velocity_access_store_ready():
            raise RuntimeError("Stockage non durable")
    except Exception:
        return jsonify(ok=False, error="Stockage des accès indisponible."), 503
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        grant = next((g for g in TEAM_DATA.get("access_grants", {}).values()
                      if secrets.compare_digest(str(g.get("token_hash") or ""), digest)), None)
        if not grant or grant.get("revoked") or int(grant.get("expires_at_ms") or 0) <= int(time.time()*1000):
            return jsonify(ok=False, error="Invitation expirée ou remplacée."), 410
        existing = str(request.cookies.get(VELOCITY_ACCESS_COOKIE) or "").strip()
        bound = str(grant.get("bound_device_id") or "")
        # Safari and standalone iOS PWA can have distinct cookie stores.
        # Redeeming the SAME bearer link in the installed PWA transfers its
        # device binding instead of demanding a second installation/link.
        device_id = existing or secrets.token_urlsafe(32)
        previous = deepcopy(TEAM_DATA.get("access_grants") or {})
        # Replacement also works if the same browser redeems another person's
        # invite: one device holds exactly one grant at any time.
        for candidate in TEAM_DATA.get("access_grants", {}).values():
            if candidate is not grant and str(candidate.get("bound_device_id") or "") == device_id:
                candidate["revoked"] = True
        grant["bound_device_id"] = device_id
        devices_before = deepcopy(TEAM_DATA.get("devices") or {})
        if bound and bound != device_id:
            prior_device = TEAM_DATA.setdefault("devices", {}).get(bound)
            if prior_device and str(prior_device.get("access_grant_id") or "") == str(grant.get("id") or ""):
                prior_device.pop("access_grant_id", None)
        device = TEAM_DATA.setdefault("devices", {}).setdefault(device_id, {"id": device_id})
        device.update({"name": "Velocity — " + str(grant.get("name") or "Invité"),
                       "workspace_id": str(grant.get("workspace_id") or LEGACY_WORKSPACE_ID),
                       "access_grant_id": str(grant.get("id") or ""), "kind": "velocity_access",
                       "last_seen_ms": int(time.time()*1000), "version": APP_VERSION})
        try:
            _save_team_data(TEAM_DATA, force_db=True, strict_db=True)
        except Exception:
            TEAM_DATA["access_grants"] = previous
            TEAM_DATA["devices"] = devices_before
            return jsonify(ok=False, error="Activation non enregistrée."), 503
        public = _velocity_access_public(grant)
    response = jsonify(ok=True, access=public)
    response.set_cookie(VELOCITY_ACCESS_COOKIE, device_id, httponly=True,
                        samesite="Lax", secure=request.is_secure or os.environ.get("RENDER") == "true",
                        max_age=max(1,int((public["expires_at_ms"] - int(time.time()*1000))/1000)), path="/")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/access/me")
def access_me():
    if VELOCITY_EMERGENCY_PUBLIC and not _velocity_is_authorized():
        return jsonify(ok=True, admin=False, public=True, modes=sorted(VELOCITY_ACCESS_MODES),
                       access={"id":"PUBLIC-EMERGENCY","name":"Accès course public",
                               "modes":sorted(VELOCITY_ACCESS_MODES),"workspace_id":"PUBLIC-EMERGENCY",
                               "expires_at_ms":4102444800000})
    if _velocity_is_authorized():
        return jsonify(ok=True, admin=True, modes=sorted(VELOCITY_ACCESS_MODES))
    grant = _velocity_access_grant()
    if not grant:
        return jsonify(ok=False, error="Accès expiré, remplacé ou absent."), 403
    return jsonify(ok=True, admin=False, access=_velocity_access_public(grant))


@app.before_request
def velocity_private_access_guard():
    path = request.path
    if path in ("/login", "/auth/google", "/auth/google/callback", "/logout", "/favicon.ico",
                "/static/manifest.json") or path.startswith(("/static/icons/", "/static/auth/")):
        return None
    if VELOCITY_EMERGENCY_PUBLIC and (path.startswith("/join/") or path.startswith("/invite/")):
        return redirect("/", code=302)
    if path.startswith("/join/") or path.startswith("/api/pilot-access") or path.startswith("/api/race-access/"):
        # Explicitly retire the entire Velocity Pilote and historical /join role system.
        return ("Ancien lien Velocity désactivé. Demandez une invitation Accès Velocity.", 410)
    if path.startswith("/access/") or path == "/api/access/activate":
        if VELOCITY_EMERGENCY_PUBLIC:
            return redirect("/") if path.startswith("/access/") else ("Invitations suspendues", 403)
        return None
    if _velocity_is_authorized():
        return None
    if VELOCITY_EMERGENCY_PUBLIC:
        # Everyone can VIEW live timing without Gmail, never access protected APIs.
        if _emergency_public_guard(path):
            return None
        if path.startswith("/api/") or path.startswith("/static/"):
            return ("Mode course public : action administrative interdite", 403)
        return redirect("/")
    # Existing member pairing remains available, but does not unlock live or
    # privileged APIs without a newly issued, server-validated grant.
    if path.startswith("/invite/"):
        return None
    if _velocity_invite_session_valid() and (path.startswith("/api/invite/") or path.startswith("/static/")):
        return None
    grant = _velocity_access_grant()
    if grant:
        if path == "/" or path.startswith("/static/") or path == "/api/access/me":
            return None
        # The invited user's circuit and followed driver are local VIEW
        # preferences, stored only in their isolated runtime. These are the
        # only allowed POST actions; all admin mutations stay prohibited.
        if request.method == "POST" and path in (
                "/api/circuit", "/api/follow", "/api/apex/frame", "/api/apex/status",
                "/api/access/focus-presence"):
            if path == "/api/access/focus-presence" and request.content_length and request.content_length > 32768:
                return ("Présence Focus trop volumineuse", 413)
            if path == "/api/apex/frame" and request.content_length and request.content_length > 524288:
                return ("Trame Apex trop volumineuse", 413)
            return None
        if request.method in ("GET", "HEAD"):
            mode = set(grant.get("modes") or [])
            if path in ("/api/state", "/api/weather", "/api/access/focus-command") or (
                path == "/api/access/driver-message" and "endurance" in mode):
                return None
            if path == "/api/spotter-registry" and "analyzer" in mode:
                return None
            if path in ("/api/analyzer-rules", "/api/analyzer-strategy") and "analyzer" in mode:
                return None
            if path in ("/api/spotter-registry", "/api/spotter-state") and "spotter" in mode:
                return None
        # All configuration, maintenance, SQL exports and mutation endpoints
        # require an administrator: read-only access irrespective of visible mode.
        return ("Accès invité : opération non autorisée", 403)
    if path.startswith("/api/") or path.startswith("/static/"):
        return ("Accès interdit", 403)
    return redirect("/login")


@app.get("/")
def index():
    # Garantit qu'un compte Google autorisé possède au moins une Session Velocity.
    if _velocity_is_authorized():
        _workspace_for_authorized_email(create=True)
    response = app.make_response(render_template(
        "index.html", app_version=APP_VERSION, race_access_role="", race_access_token="", velocity_invite_token="",
        velocity_public_view=bool(VELOCITY_EMERGENCY_PUBLIC and not _velocity_is_authorized()),
        velocity_workspace_id=_current_workspace_id(create=True), velocity_account_email=str(session.get("velocity_email") or ""),
        velocity_grant=({"id":"PUBLIC-EMERGENCY","name":"Accès course public","modes":["qualification","sprint","endurance","spotter","analyzer"],"workspace_id":"PUBLIC-EMERGENCY","expires_at_ms":4102444800000} if VELOCITY_EMERGENCY_PUBLIC and not _velocity_is_authorized() else _velocity_access_public(_velocity_access_grant()) if not _velocity_is_authorized() else None),
    ))
    response.headers["Cache-Control"] = "no-store, private"
    return response


@app.get("/api/workspaces")
def get_workspaces():
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Gestion des sessions réservée aux comptes Velocity autorisés."), 403
    email = str(session.get("velocity_email") or "").strip().lower()
    current_id = _current_workspace_id(create=True)
    with WORKSPACE_DATA_LOCK:
        workspaces = []
        for item in WORKSPACE_DATA.get("workspaces", []):
            if email not in _workspace_member_emails(item):
                continue
            workspaces.append({
                "id": item.get("id"),
                "code": item.get("code"),
                "name": item.get("name"),
                "owner": email == str(item.get("owner_email") or "").lower(),
                "members_count": len(_workspace_member_emails(item)),
                "created_at_ms": item.get("created_at_ms"),
                "updated_at_ms": item.get("updated_at_ms"),
            })
    workspaces.sort(key=lambda item: int(item.get("updated_at_ms") or item.get("created_at_ms") or 0), reverse=True)
    return jsonify(ok=True, active_workspace_id=current_id, workspaces=workspaces)


@app.post("/api/workspaces/create")
def create_workspace():
    _refresh_workspace_data(force=True)
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte Velocity requis."), 403
    body = request.get_json(force=True, silent=True) or {}
    name = str(body.get("name") or "").strip()[:80]
    email = str(session.get("velocity_email") or "").strip().lower()
    with WORKSPACE_DATA_LOCK:
        workspace = _create_workspace_unlocked(email, name or None)
    session["velocity_workspace_id"] = workspace.get("id")
    return jsonify(ok=True, workspace=_workspace_public(workspace.get("id")))


@app.post("/api/workspaces/join")
def join_workspace():
    _refresh_workspace_data(force=True)
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte Velocity requis."), 403
    body = request.get_json(force=True, silent=True) or {}
    code = str(body.get("code") or "").strip()
    email = str(session.get("velocity_email") or "").strip().lower()
    if not code:
        return jsonify(ok=False, error="Saisissez le code de la session."), 400
    with WORKSPACE_DATA_LOCK:
        workspace = _workspace_by_code_unlocked(code)
        if not workspace:
            return jsonify(ok=False, error="Code de session introuvable."), 404
        members = _workspace_member_emails(workspace)
        if email not in members:
            workspace.setdefault("members", []).append(email)
        workspace["updated_at_ms"] = int(time.time() * 1000)
        _save_workspace_data(WORKSPACE_DATA)
        wid = workspace.get("id")
    session["velocity_workspace_id"] = wid
    return jsonify(ok=True, workspace=_workspace_public(wid))


@app.post("/api/workspaces/select")
def select_workspace():
    _refresh_workspace_data(force=True)
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte Velocity requis."), 403
    body = request.get_json(force=True, silent=True) or {}
    wid = str(body.get("workspace_id") or "").strip()
    email = str(session.get("velocity_email") or "").strip().lower()
    with WORKSPACE_DATA_LOCK:
        workspace = _workspace_by_id_unlocked(wid)
        if not workspace or email not in _workspace_member_emails(workspace):
            return jsonify(ok=False, error="Session Velocity inaccessible."), 403
        workspace["updated_at_ms"] = int(time.time() * 1000)
        _save_workspace_data(WORKSPACE_DATA)
    session["velocity_workspace_id"] = wid
    return jsonify(ok=True, workspace=_workspace_public(wid))


def _select_fallback_workspace_for_email(email: str):
    with WORKSPACE_DATA_LOCK:
        fallback = next((item for item in WORKSPACE_DATA.get("workspaces", []) if email in _workspace_member_emails(item)), None)
        if fallback is None:
            fallback = _create_workspace_unlocked(email)
        return str(fallback.get("id") or LEGACY_WORKSPACE_ID)


@app.delete("/api/workspaces/<workspace_id>")
def delete_workspace(workspace_id):
    _refresh_workspace_data(force=True)
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte Velocity requis."), 403
    email = str(session.get("velocity_email") or "").strip().lower()
    wid = str(workspace_id or "").strip()
    with WORKSPACE_DATA_LOCK:
        workspace = _workspace_by_id_unlocked(wid)
        if not workspace or email not in _workspace_member_emails(workspace):
            return jsonify(ok=False, error="Session Velocity inaccessible."), 404
        if email != str(workspace.get("owner_email") or "").strip().lower():
            return jsonify(ok=False, error="Seul le propriétaire peut supprimer cette Session Velocity."), 403
        WORKSPACE_DATA["workspaces"] = [item for item in WORKSPACE_DATA.get("workspaces", []) if str(item.get("id") or "") != wid]
        _save_workspace_data(WORKSPACE_DATA)
    with RUNTIME_LOCK:
        RUNTIMES.pop(wid, None)
    # Les anciennes Sessions Course restent dans l'historique mais sont terminées
    # pour qu'aucun appareil ne continue à pointer vers un workspace supprimé.
    with TEAM_DATA_LOCK:
        for race_session in TEAM_DATA.get("sessions", []):
            if str(race_session.get("workspace_id") or LEGACY_WORKSPACE_ID) == wid and race_session.get("status") == "active":
                race_session["status"] = "ended"
                race_session["ended_at_ms"] = int(time.time() * 1000)
        TEAM_DATA.setdefault("active_session_ids", {}).pop(wid, None)
        _save_team_data(TEAM_DATA)
    if str(session.get("velocity_workspace_id") or "") == wid:
        session["velocity_workspace_id"] = _select_fallback_workspace_for_email(email)
    return jsonify(ok=True, active_workspace_id=session.get("velocity_workspace_id"))


@app.post("/api/workspaces/<workspace_id>/leave")
def leave_workspace(workspace_id):
    _refresh_workspace_data(force=True)
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Compte Velocity requis."), 403
    email = str(session.get("velocity_email") or "").strip().lower()
    wid = str(workspace_id or "").strip()
    with WORKSPACE_DATA_LOCK:
        workspace = _workspace_by_id_unlocked(wid)
        if not workspace or email not in _workspace_member_emails(workspace):
            return jsonify(ok=False, error="Session Velocity inaccessible."), 404
        if email == str(workspace.get("owner_email") or "").strip().lower():
            return jsonify(ok=False, error="Le propriétaire doit supprimer la session, pas la quitter."), 409
        workspace["members"] = [member for member in workspace.get("members", []) if str(member).strip().lower() != email]
        workspace["updated_at_ms"] = int(time.time() * 1000)
        _save_workspace_data(WORKSPACE_DATA)
    if str(session.get("velocity_workspace_id") or "") == wid:
        session["velocity_workspace_id"] = _select_fallback_workspace_for_email(email)
    return jsonify(ok=True, active_workspace_id=session.get("velocity_workspace_id"))





@app.get("/invite/<token>")
def team_invite(token):
    with TEAM_DATA_LOCK:
        invite = deepcopy(TEAM_DATA.get("invites", {}).get(str(token)))
    if not invite or invite.get("revoked"):
        session.pop("velocity_invite_token", None)
        return render_template("index.html", app_version=APP_VERSION, race_access_role="", race_access_token="", velocity_invite_token="expired"), 410
    session["velocity_invite_token"] = str(token)
    return render_template("index.html", app_version=APP_VERSION, race_access_role="", race_access_token="", velocity_invite_token=str(token), velocity_workspace_id=str(invite.get("workspace_id") or LEGACY_WORKSPACE_ID))



@app.get("/api/team-management/snapshot")
def team_management_snapshot():
    """Snapshot navigateur : Team Management + métadonnées des Sessions Velocity."""
    with TEAM_DATA_LOCK:
        snapshot = {
            "schema": 2,
            "teams": deepcopy(TEAM_DATA.get("teams", [])),
            "devices": deepcopy(TEAM_DATA.get("devices", {})),
            "invites": deepcopy(TEAM_DATA.get("invites", {})),
            "saved_at_ms": int(time.time() * 1000),
        }
    with WORKSPACE_DATA_LOCK:
        snapshot["workspaces"] = deepcopy(WORKSPACE_DATA.get("workspaces", []))
    return jsonify(ok=True, snapshot=snapshot)


@app.post("/api/team-management/restore")
def team_management_restore():
    """Restaure le backup navigateur uniquement si Render n'a plus aucune Team."""
    body = request.get_json(force=True, silent=True) or {}
    snapshot = body.get("snapshot") or {}
    teams = snapshot.get("teams")
    devices = snapshot.get("devices")
    invites = snapshot.get("invites")
    workspaces = snapshot.get("workspaces")
    if workspaces is None:
        workspaces = []
    if not isinstance(teams, list) or not isinstance(devices, dict) or not isinstance(invites, dict) or not isinstance(workspaces, list):
        return jsonify(ok=False, error="Sauvegarde Team Management invalide."), 400
    # Garde-fous simples contre un payload accidentellement énorme.
    if len(teams) > 50 or len(devices) > 500 or len(invites) > 500 or len(workspaces) > 100:
        return jsonify(ok=False, error="Sauvegarde Team Management trop volumineuse."), 400
    with TEAM_DATA_LOCK:
        if TEAM_DATA.get("teams"):
            return jsonify(ok=True, restored=False, reason="server_not_empty", teams=deepcopy(TEAM_DATA.get("teams", [])))
        clean_teams = []
        valid_roles = {"pilot", "spotter", "team_manager"}
        member_ids = set()
        team_ids = set()
        for raw_team in teams:
            if not isinstance(raw_team, dict):
                continue
            tid = str(raw_team.get("id") or "").strip()[:80]
            name = str(raw_team.get("name") or "").strip()[:80]
            if not tid or not name or tid in team_ids:
                continue
            team_ids.add(tid)
            clean_members = []
            for raw_member in raw_team.get("members") or []:
                if not isinstance(raw_member, dict):
                    continue
                mid = str(raw_member.get("id") or "").strip()[:80]
                mname = str(raw_member.get("name") or "").strip()[:80]
                if not mid or not mname or mid in member_ids:
                    continue
                member_ids.add(mid)
                roles = [r for r in (raw_member.get("roles") or []) if r in valid_roles]
                device_ids = [str(x)[:160] for x in (raw_member.get("device_ids") or []) if str(x).strip()]
                clean_members.append({
                    "id": mid,
                    "name": mname,
                    "roles": roles,
                    "device_ids": list(dict.fromkeys(device_ids)),
                    "created_at_ms": int(raw_member.get("created_at_ms") or int(time.time()*1000)),
                })
            clean_teams.append({
                "id": tid,
                "name": name,
                "members": clean_members,
                "created_at_ms": int(raw_team.get("created_at_ms") or int(time.time()*1000)),
            })
        clean_devices = {}
        for did, raw_dev in devices.items():
            if not isinstance(raw_dev, dict):
                continue
            did = str(did).strip()[:160]
            mid = str(raw_dev.get("member_id") or "").strip()
            tid = str(raw_dev.get("team_id") or "").strip()
            if not did or mid not in member_ids or tid not in team_ids:
                continue
            dev = deepcopy(raw_dev)
            dev["id"] = did
            dev["member_id"] = mid
            dev["team_id"] = tid
            dev["version"] = APP_VERSION
            clean_devices[did] = dev
        clean_invites = {}
        for token, raw_invite in invites.items():
            if not isinstance(raw_invite, dict):
                continue
            token = str(token).strip()[:240]
            mid = str(raw_invite.get("member_id") or "").strip()
            tid = str(raw_invite.get("team_id") or "").strip()
            if token and mid in member_ids and tid in team_ids:
                clean_invites[token] = deepcopy(raw_invite)
        TEAM_DATA["teams"] = clean_teams
        TEAM_DATA["devices"] = clean_devices
        TEAM_DATA["invites"] = clean_invites
        # Une MAJ ne restaure jamais une ancienne course active.
        TEAM_DATA["sessions"] = []
        TEAM_DATA["active_session_id"] = None
        TEAM_DATA["active_session_ids"] = {}
        _save_team_data(TEAM_DATA)
    if workspaces:
        clean_workspaces=[];seen_ids=set();seen_codes=set()
        for raw_workspace in workspaces:
            if not isinstance(raw_workspace,dict):
                continue
            wid=str(raw_workspace.get("id") or "").strip()[:80]
            code=str(raw_workspace.get("code") or "").strip().upper()[:20]
            name=str(raw_workspace.get("name") or "Session Velocity").strip()[:80] or "Session Velocity"
            owner=str(raw_workspace.get("owner_email") or "").strip().lower()[:160]
            members=[]
            for value in raw_workspace.get("members") or []:
                email=str(value or "").strip().lower()[:160]
                if email and email not in members:members.append(email)
            if owner and owner not in members:members.insert(0,owner)
            if not wid or not code or wid in seen_ids or code in seen_codes:
                continue
            seen_ids.add(wid);seen_codes.add(code)
            clean_workspaces.append({"id":wid,"code":code,"name":name,"owner_email":owner,"members":members,"created_at_ms":int(raw_workspace.get("created_at_ms") or int(time.time()*1000)),"updated_at_ms":int(raw_workspace.get("updated_at_ms") or int(time.time()*1000))})
        if clean_workspaces:
            with WORKSPACE_DATA_LOCK:
                WORKSPACE_DATA["workspaces"]=clean_workspaces
                _save_workspace_data(WORKSPACE_DATA)
    return jsonify(ok=True, restored=True, teams=deepcopy(clean_teams))


@app.get("/api/teams")
def get_teams():
    with TEAM_DATA_LOCK:
        teams = deepcopy(TEAM_DATA.get("teams", []))
    return jsonify(ok=True, teams=teams)


@app.post("/api/teams")
def create_team():
    body=request.get_json(force=True,silent=True) or {}; name=str(body.get("name") or "").strip()[:80]
    if not name: return jsonify(ok=False,error="Nom de Team requis."),400
    with TEAM_DATA_LOCK:
        team={"id":secrets.token_hex(4).upper(),"name":name,"members":[],"created_at_ms":int(time.time()*1000)}
        TEAM_DATA["teams"].append(team); _save_team_data(TEAM_DATA)
    return jsonify(ok=True,team=team)



@app.patch("/api/teams/<team_id>")
def update_team(team_id):
    body=request.get_json(force=True,silent=True) or {}
    name=str(body.get("name") or "").strip()[:80]
    if not name:return jsonify(ok=False,error="Nom de Team requis."),400
    with TEAM_DATA_LOCK:
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==str(team_id)),None)
        if not team:return jsonify(ok=False,error="Team introuvable."),404
        team["name"]=name
        for dev in TEAM_DATA.get("devices",{}).values():
            if str(dev.get("team_id"))==str(team_id):dev["team_name"]=name
        for invite in TEAM_DATA.get("invites",{}).values():
            if str(invite.get("team_id"))==str(team_id):invite["team_name"]=name
        for race_session in TEAM_DATA.get("sessions",[]):
            if race_session.get("status")=="active" and str(race_session.get("team_id"))==str(team_id):
                race_session["team_name"]=name
        _save_team_data(TEAM_DATA)
    return jsonify(ok=True,team=deepcopy(team))


@app.delete("/api/teams/<team_id>")
def delete_team(team_id):
    with TEAM_DATA_LOCK:
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==str(team_id)),None)
        if not team: return jsonify(ok=False,error="Team introuvable."),404
        active=next((s for s in TEAM_DATA.get("sessions",[]) if s.get("status")=="active" and str(s.get("team_id"))==str(team_id)),None)
        if active:
            return jsonify(ok=False,error="Terminez la Session Course avant de supprimer cette Team."),409
        member_ids={str(m.get("id")) for m in team.get("members",[])}
        device_ids={str(did) for m in team.get("members",[]) for did in (m.get("device_ids") or [])}
        TEAM_DATA["teams"]=[t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))!=str(team_id)]
        for did in device_ids: TEAM_DATA.get("devices",{}).pop(did,None)
        for token,invite in list(TEAM_DATA.get("invites",{}).items()):
            if str(invite.get("team_id"))==str(team_id) or str(invite.get("member_id")) in member_ids:
                TEAM_DATA.get("invites",{}).pop(token,None)
        _save_team_data(TEAM_DATA)
    return jsonify(ok=True)


@app.post("/api/teams/<team_id>/members")
def add_team_member(team_id):
    body=request.get_json(force=True,silent=True) or {}; name=str(body.get("name") or "").strip()[:80]
    roles=[r for r in (body.get("roles") or []) if r in {"pilot","spotter","team_manager"}]
    if not name: return jsonify(ok=False,error="Nom du membre requis."),400
    with TEAM_DATA_LOCK:
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==str(team_id)),None)
        if not team: return jsonify(ok=False,error="Team introuvable."),404
        member={"id":secrets.token_hex(4).upper(),"name":name,"roles":roles,"device_ids":[],"created_at_ms":int(time.time()*1000)}
        team.setdefault("members",[]).append(member); _save_team_data(TEAM_DATA)
    return jsonify(ok=True,member=member)


@app.patch("/api/members/<member_id>")
def update_team_member(member_id):
    body=request.get_json(force=True,silent=True) or {}
    with TEAM_DATA_LOCK:
        team,member=_member_by_id(TEAM_DATA,member_id)
        if not member:return jsonify(ok=False,error="Membre introuvable."),404
        if "name" in body: member["name"]=str(body.get("name") or member.get("name") or "").strip()[:80]
        if "roles" in body: member["roles"]=[r for r in (body.get("roles") or []) if r in {"pilot","spotter","team_manager"}]
        _save_team_data(TEAM_DATA)
    return jsonify(ok=True,member=member)


@app.delete("/api/members/<member_id>")
def delete_team_member(member_id):
    with TEAM_DATA_LOCK:
        team, member = _member_by_id(TEAM_DATA, member_id)
        if not member:
            return jsonify(ok=False,error="Membre introuvable."),404
        # Retire les appareils et invitations liés au membre.
        for device_id in list(member.get("device_ids") or []):
            TEAM_DATA.get("devices", {}).pop(str(device_id), None)
        for token, invite in list(TEAM_DATA.get("invites", {}).items()):
            if str(invite.get("member_id")) == str(member_id):
                TEAM_DATA.get("invites", {}).pop(token, None)
        team["members"]=[m for m in team.get("members",[]) if str(m.get("id"))!=str(member_id)]
        # Retire ce membre de toutes les affectations de sessions.
        for session in TEAM_DATA.get("sessions",[]):
            assignments=session.get("assignments") or {}
            for role, mids in list(assignments.items()):
                if isinstance(mids, list):
                    assignments[role]=[mid for mid in mids if str(mid)!=str(member_id)]
                elif str(mids)==str(member_id):
                    assignments[role]=[]
        _save_team_data(TEAM_DATA)
    return jsonify(ok=True)


@app.post("/api/members/<member_id>/invite")
def create_member_invite(member_id):
    invitation_workspace_id = _current_workspace_id()
    with TEAM_DATA_LOCK:
        team,member=_member_by_id(TEAM_DATA,member_id)
        if not member:return jsonify(ok=False,error="Membre introuvable."),404
        token=secrets.token_urlsafe(18); code=secrets.token_hex(3).upper()
        TEAM_DATA.setdefault("invites",{})[token]={"token":token,"code":code,"team_id":team.get("id"),"team_name":team.get("name"),"member_id":member.get("id"),"member_name":member.get("name"),"roles":deepcopy(member.get("roles") or []),"workspace_id":invitation_workspace_id,"created_at_ms":int(time.time()*1000),"revoked":False}
        _save_team_data(TEAM_DATA)
    return jsonify(ok=True,link=f"{request.host_url.rstrip('/')}/invite/{token}",code=code)


@app.get("/api/invite/<token>")
def get_invite(token):
    if not _velocity_is_authorized() and not _velocity_paired_device():
        if str(session.get("velocity_invite_token") or "") != str(token):
            return jsonify(ok=False,error="Invitation non autorisée."),403
    with TEAM_DATA_LOCK: invite=deepcopy(TEAM_DATA.get("invites",{}).get(str(token)))
    if not invite or invite.get("revoked"): return jsonify(ok=False,error="Invitation invalide."),410
    return jsonify(ok=True,invite=invite)


@app.get("/api/invite/<token>/qr")
def invite_qr(token):
    if not _velocity_is_authorized() and not _velocity_paired_device():
        if str(session.get("velocity_invite_token") or "") != str(token):
            return jsonify(ok=False,error="Invitation non autorisée."),403
    with TEAM_DATA_LOCK:
        invite=deepcopy(TEAM_DATA.get("invites",{}).get(str(token)))
    if not invite or invite.get("revoked"):
        return jsonify(ok=False,error="Invitation invalide."),410
    if qrcode is None:
        return jsonify(ok=False,error="QR Code indisponible."),503
    link=f"{request.host_url.rstrip('/')}/invite/{token}"
    img=qrcode.make(link); buf=io.BytesIO(); img.save(buf,format="PNG"); buf.seek(0)
    return send_file(buf,mimetype="image/png",max_age=0)


@app.post("/api/invite/<token>/claim")
def claim_invite(token):
    if not _velocity_is_authorized() and not _velocity_paired_device():
        if str(session.get("velocity_invite_token") or "") != str(token):
            return jsonify(ok=False,error="Invitation non autorisée."),403
    body=request.get_json(force=True,silent=True) or {}; device_id=str(body.get("device_id") or _device_id_from_request() or secrets.token_urlsafe(18)).strip()
    device_name=str(body.get("device_name") or request.user_agent.platform or "Appareil Velocity")[:80]
    with TEAM_DATA_LOCK:
        invite=TEAM_DATA.get("invites",{}).get(str(token))
        if not invite or invite.get("revoked"): return jsonify(ok=False,error="Invitation invalide."),410
        team,member=_member_by_id(TEAM_DATA,invite.get("member_id"))
        if not member:return jsonify(ok=False,error="Membre introuvable."),404
        if device_id not in member.setdefault("device_ids",[]): member["device_ids"].append(device_id)
        TEAM_DATA.setdefault("devices",{})[device_id]={"id":device_id,"member_id":member.get("id"),"member_name":member.get("name"),"team_id":team.get("id"),"team_name":team.get("name"),"name":device_name,"workspace_id":str(invite.get("workspace_id") or ""),"last_seen_ms":int(time.time()*1000),"version":APP_VERSION}
        invite["claimed_device_id"]=device_id; invite["claimed_at_ms"]=int(time.time()*1000)
        session.pop("velocity_invite_token", None)
        _save_team_data(TEAM_DATA, force_db=True)
    resp=jsonify(ok=True,device_id=device_id,member={"id":member.get("id"),"name":member.get("name"),"team_name":team.get("name"),"roles":member.get("roles",[])})
    resp.set_cookie("velocity_device_id",device_id,max_age=60*60*24*365*3,samesite="Lax",secure=request.is_secure)
    return resp



@app.post("/api/device/workspace")
def assign_existing_device_workspace():
    """Admin associates devices of a known Team member to selected workspace."""
    if not _velocity_is_authorized():
        return jsonify(ok=False,error="Compte administrateur requis"),403
    workspace_id = _current_workspace_id()
    body = request.get_json(silent=True) or {}
    member_id = str(body.get("member_id") or "").strip()
    if not member_id:
        return jsonify(ok=False,error="Membre non renseigné"),400
    _refresh_team_data()
    with TEAM_DATA_LOCK:
        _team, member = _member_by_id(TEAM_DATA,member_id)
        if not member:
            return jsonify(ok=False,error="Membre introuvable"),404
        count = 0
        for device_id in member.get("device_ids") or []:
            device = TEAM_DATA.get("devices",{}).get(str(device_id))
            if not device or str(device.get("member_id") or "") != member_id:
                continue
            device["workspace_id"] = workspace_id
            count += 1
        if count:
            _save_team_data(TEAM_DATA,force_db=True)
    return jsonify(ok=True,workspace_id=workspace_id,updated=count)

@app.get("/api/device/me")
def device_me():
    device_id=_device_id_from_request()
    with TEAM_DATA_LOCK:
        dev=TEAM_DATA.get("devices",{}).get(device_id); data=deepcopy(dev) if dev else None
        if dev:
            dev["last_seen_ms"]=int(time.time()*1000); dev["version"]=APP_VERSION; _save_team_data(TEAM_DATA)
    return jsonify(ok=True,device=data)


@app.get("/api/device/session")
def device_session():
    device_id=_device_id_from_request()
    with TEAM_DATA_LOCK:
        dev=TEAM_DATA.get("devices",{}).get(device_id)
        if not dev:return jsonify(ok=True,paired=False,session=None,role=None)
        dev["last_seen_ms"]=int(time.time()*1000); dev["version"]=APP_VERSION
        _team,_member=_member_by_id(TEAM_DATA,dev.get("member_id"))
        authorized_roles=deepcopy((_member or {}).get("roles") or [])
        session=None
        role=None
        member_id=str(dev.get("member_id"))
        candidates=[s for s in TEAM_DATA.get("sessions",[]) if s.get("status")=="active"]
        candidates.sort(key=lambda s:int(s.get("created_at_ms") or 0),reverse=True)
        for candidate in candidates:
            assignments=candidate.get("assignments") or {}
            found_role=None
            for r in ("team_manager","spotter","pilot"):
                mids=assignments.get(r) or []
                if not isinstance(mids,list): mids=[mids] if mids else []
                if any(str(mid)==member_id for mid in mids): found_role=r; break
            if found_role:
                session=candidate;role=found_role;break
        _save_team_data(TEAM_DATA)
        public=_race_session_public(session) if session and role else None
    return jsonify(ok=True,paired=True,device=deepcopy(dev),authorized_roles=authorized_roles,session=public,role=role)


@app.get("/api/race-session")
def get_race_session():
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        session=_active_session_for_workspace(TEAM_DATA,workspace_id)
        teams=deepcopy(TEAM_DATA.get("teams",[]))
    return jsonify(ok=True,session=_race_session_public(session) if session else None,teams=teams)


_RELAY_REPAIR_CHECKED_AT = {}
_RELAY_REPAIR_LOCK = threading.Lock()

@app.get("/api/race-session/score-snapshot")
def race_session_score_snapshot():
    # Read-only: does not connect to Apex or start a score job.
    workspace_id = _current_workspace_id()
    requested_session = str(request.args.get("session_id") or "").strip()
    with TEAM_DATA_LOCK:
        active = _active_session_for_workspace(TEAM_DATA, workspace_id)
        chosen = active
        if requested_session:
            chosen = next((item for item in TEAM_DATA.get("sessions", [])
                           if str(item.get("id")) == requested_session
                           and str(item.get("workspace_id")) == str(workspace_id)), None)
        rid = str((chosen or {}).get("recorder_id") or "")
    if not rid:
        return jsonify(ok=True, active=False, result={"maxRelay": 0, "teams": []})
    try:
        manager = _get_recorder_manager()
        recording = manager.store.get_recording(rid)
        if not recording:
            return jsonify(ok=False, error="Enregistrement introuvable"), 404
        # Rattrapage local limité à une fois par minute et par session.
        # Aucun appel STATS/Apex supplémentaire, aucun calcul sans session.
        # Ne jamais bloquer le flux live : le traitement s'exécute hors du thread Apex.
        with _RELAY_REPAIR_LOCK:
            due = time.monotonic() - _RELAY_REPAIR_CHECKED_AT.get(rid, -1e12) >= 60
            if due:
                _RELAY_REPAIR_CHECKED_AT[rid] = time.monotonic()
        if due:
            def _repair_saved_relays():
                try:
                    manager.store.repair_session_relay_matrix(rid)
                except Exception:
                    app.logger.exception("Relay matrix repair failed for %s", rid)
            threading.Thread(target=_repair_saved_relays, daemon=True,
                             name="relay-repair-" + rid[:8]).start()
        # Si rien n'a changé, économiser les données mobiles : réponse 304.
        updated, count = manager.store.session_relay_matrix_version(rid)
        etag = f'"velocity-relays-{rid}-{updated}-{count}"' if count else None
        if etag and request.headers.get("If-None-Match") == etag:
            response = app.response_class(status=304)
            response.headers["ETag"] = etag
            response.headers["Cache-Control"] = "private, no-cache"
            return response
        result = manager.store.score_matrix_snapshot(rid)
        response = jsonify(ok=True, active=(chosen or {}).get("status") == "active",
                           recording_status=recording.get("status"),
                           updated_at_ms=result.get("updated_at_ms"), result=result)
        response.headers["Cache-Control"] = "private, no-cache"
        if etag:
            response.headers["ETag"] = etag
        return response
    except Exception as exc:
        return jsonify(ok=False, error=f"Scores enregistrés indisponibles : {exc}"), 503


@app.post("/api/race-session/create")
def create_race_session():
    global RACE_SESSION
    body=request.get_json(force=True,silent=True) or {}; circuit_id=str(STATE.get("circuit_id") or "").strip()
    if not circuit_id:return jsonify(ok=False,error="Sélectionnez d'abord un circuit."),400
    circuits={str(c.get("id") or ""):c for c in load_circuits()}; circuit=circuits.get(circuit_id)
    if not circuit:return jsonify(ok=False,error="Circuit actif introuvable."),400
    team_id=str(body.get("team_id") or "").strip(); assignments=body.get("assignments") or {}
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        current=_active_session_for_workspace(TEAM_DATA,workspace_id)
        if current and current.get("status")=="active":return jsonify(ok=False,error="Une session de course est déjà active dans cette Session Velocity.",session=_race_session_public(current)),409
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==team_id),None)
        if not team:return jsonify(ok=False,error="Sélectionnez une Team."),400
        member_map={str(m.get("id")):m for m in team.get("members",[])}; clean={}
        for role in ("team_manager","spotter","pilot"):
            raw=assignments.get(role) or []
            mids=raw if isinstance(raw,list) else ([raw] if raw else [])
            valid=[]
            for mid in mids:
                mid=str(mid or "").strip()
                if not mid or mid in valid: continue
                m=member_map.get(mid)
                if not m or role not in (m.get("roles") or []):return jsonify(ok=False,error=f"Rôle {role} non autorisé pour ce membre."),400
                valid.append(mid)
            clean[role]=valid
        now_ms=int(time.time()*1000); sid=secrets.token_hex(4).upper()
        initial_focus_driver=str(STATE.get("followed_driver") or "").strip()
        initial_focus_entry=driver_by_name(initial_focus_driver) if initial_focus_driver else None
        session={"id":sid,"workspace_id":workspace_id,"name":str(body.get("name") or STATE.get("session_name") or "SESSION DE COURSE").strip()[:80] or "SESSION DE COURSE","status":"active","circuit_id":circuit_id,"circuit_name":str(circuit.get("name") or circuit_id),"followed_driver":initial_focus_driver,"pilot_focus_driver":initial_focus_driver,"pilot_focus_apex_row":(initial_focus_entry or {}).get("apex_row"),"team_id":team.get("id"),"team_name":str(body.get("team_name") or team.get("name") or "").strip()[:80] or team.get("name"),"assignments":clean,"created_at_ms":now_ms,"ended_at_ms":None}
        # Explicit creation is the only automatic entry point for Apex Recorder.
        try:
            manager = _get_recorder_manager()
            if os.environ.get("RENDER") == "true" and not manager.store.persistent:
                return jsonify(ok=False, error="DATABASE_URL PostgreSQL obligatoire sur Render pour conserver tous les scores après une fermeture ou un redémarrage."), 503
            recording = manager.create(f"{VELOCITY_SESSION_RECORDER_PREFIX}{sid}", circuit_id, origin="session_manual")
        except Exception as exc:
            return jsonify(ok=False, error=f"Session non démarrée : Recorder indisponible ({exc}). Aucun calcul de fond lancé."), 503
        session["recorder_id"] = recording["id"]
        session["recorder_status"] = "recording"
        TEAM_DATA.setdefault("sessions",[]).append(session); _set_active_session_for_workspace(TEAM_DATA,workspace_id,sid); _save_team_data(TEAM_DATA, force_db=True)
    # V1813: explicit Session creation is a real course boundary.  Never
    # infer it during passive registry GETs from worker-local TEAM_DATA.
    try:
        session_context={"circuit_id":circuit_id,"session_id":sid,
                         "session_title":str(session.get("name") or "")}
        service=KartScoringScope(_spotter_persistent_store())
        kv_workspace=kv_migrate_legacy_scope(_spotter_persistent_store(),workspace_id,circuit_id)
        current=service.read(kv_workspace,session_context)
        service.rotate(kv_workspace,session_context,expected_run_id=current['run_id'])
    except Exception:
        app.logger.exception("Registre KV : nouvelle Session non initialisée")
        # The recorded race must not be discarded after a successful start.
    # Miroir de compatibilité avec le verrouillage déjà présent côté V7.2.87.
    with RACE_SESSION_LOCK: RACE_SESSION=deepcopy(session)
    return jsonify(ok=True,session=_race_session_public(session))


@app.patch("/api/race-session/assignments")
def update_race_assignments():
    body=request.get_json(force=True,silent=True) or {}; assignments=body.get("assignments") or {}
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        session=_active_session_for_workspace(TEAM_DATA,workspace_id)
        if not session or session.get("status")!="active":return jsonify(ok=False,error="Aucune session active."),400
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==str(session.get("team_id"))),None); member_map={str(m.get("id")):m for m in (team or {}).get("members",[])}
        clean={}
        for role in ("team_manager","spotter","pilot"):
            raw=assignments.get(role) or []
            mids=raw if isinstance(raw,list) else ([raw] if raw else [])
            valid=[]
            for mid in mids:
                mid=str(mid or "").strip()
                if not mid or mid in valid: continue
                m=member_map.get(mid)
                if not m or role not in (m.get("roles") or []):return jsonify(ok=False,error=f"Rôle {role} non autorisé."),400
                valid.append(mid)
            clean[role]=valid
        session["assignments"]=clean; _save_team_data(TEAM_DATA)
    return jsonify(ok=True,session=_race_session_public(session))


@app.patch("/api/race-session/update")
def update_race_session():
    body=request.get_json(force=True,silent=True) or {}
    assignments=body.get("assignments")
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        session=_active_session_for_workspace(TEAM_DATA,workspace_id)
        if not session or session.get("status")!="active": return jsonify(ok=False,error="Aucune session active."),400
        team=next((t for t in TEAM_DATA.get("teams",[]) if str(t.get("id"))==str(session.get("team_id"))),None)
        if not team:return jsonify(ok=False,error="Team introuvable."),404
        if assignments is not None:
            member_map={str(m.get("id")):m for m in team.get("members",[])};clean={}
            for role in ("team_manager","spotter","pilot"):
                raw=assignments.get(role) or [];mids=raw if isinstance(raw,list) else ([raw] if raw else []);valid=[]
                for mid in mids:
                    mid=str(mid or "").strip()
                    if not mid or mid in valid:continue
                    m=member_map.get(mid)
                    if not m or role not in (m.get("roles") or []):return jsonify(ok=False,error=f"Rôle {role} non autorisé."),400
                    valid.append(mid)
                clean[role]=valid
            session["assignments"]=clean
        if "session_name" in body:
            value=str(body.get("session_name") or "").strip()[:80]
            if value:session["name"]=value
        if "team_name" in body:
            value=str(body.get("team_name") or "").strip()[:80]
            if value:
                session["team_name"]=value;team["name"]=value
                for dev in TEAM_DATA.get("devices",{}).values():
                    if str(dev.get("team_id"))==str(team.get("id")):dev["team_name"]=value
        _save_team_data(TEAM_DATA);public=_race_session_public(session)
    with RACE_SESSION_LOCK:
        global RACE_SESSION
        RACE_SESSION=deepcopy(session)
    return jsonify(ok=True,session=public)


@app.patch("/api/race-session/pilot-focus")
def update_race_pilot_focus():
    """Cible indépendante affichée sur le Focus Endurance des appareils Pilote."""
    body=request.get_json(force=True,silent=True) or {}
    requested_row=body.get("apex_row")
    requested_driver=str(body.get("driver") or "").strip()
    target=None
    if requested_row not in (None,""):
        try:
            row_num=int(requested_row)
            target=next((d for d in STATE.get("drivers",[]) if int(d.get("apex_row") or -1)==row_num),None)
        except (TypeError,ValueError):
            target=None
    if target is None and requested_driver:
        target=driver_by_name(requested_driver)
    if not target:
        return jsonify(ok=False,error="Équipe/pilote introuvable dans le live."),400
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        session=_active_session_for_workspace(TEAM_DATA,workspace_id)
        if not session or session.get("status")!="active":
            return jsonify(ok=False,error="Aucune session active."),400
        session["pilot_focus_driver"]=str(target.get("driver") or requested_driver).strip()
        session["pilot_focus_apex_row"]=target.get("apex_row")
        _save_team_data(TEAM_DATA)
        public=_race_session_public(session)
    with RACE_SESSION_LOCK:
        global RACE_SESSION
        RACE_SESSION=deepcopy(session)
    return jsonify(ok=True,session=public)


@app.post("/api/race-session/end")
def end_race_session():
    global RACE_SESSION
    workspace_id=_current_workspace_id()
    with TEAM_DATA_LOCK:
        session=_active_session_for_workspace(TEAM_DATA,workspace_id)
        if not session or session.get("status")!="active":return jsonify(ok=False,error="Aucune session active."),400
        session["status"]="ended"; session["ended_at_ms"]=int(time.time()*1000); _set_active_session_for_workspace(TEAM_DATA,workspace_id,None); _save_team_data(TEAM_DATA, force_db=True)
        recorder_id = str(session.get("recorder_id") or "")
    # STOP is durable and immediate; socket/join cleanup does not block UI.
    if recorder_id:
        try:
            manager = _get_recorder_manager()
            manager.store.request_stop(recorder_id)
            threading.Thread(target=manager.stop, args=(recorder_id,), daemon=True,
                             name=f"velocity-stop-session-{recorder_id[:6]}").start()
        except Exception:
            app.logger.exception("Recorder session : arrêt demandé, finalisation en échec")
    with RACE_SESSION_LOCK: RACE_SESSION=deepcopy(session)
    return jsonify(ok=True,session=_race_session_public(session))


# V7.2.1773 — longues endurances : reconstruction SCORE RELAIS côté serveur.
# Le navigateur ne transporte/calcul plus des dizaines de milliers de tours.
RELAY_SCORE_JOB_LOCK = threading.RLock()
RELAY_SCORE_JOBS = {}
RELAY_SCORE_JOB_TTL_S = 1800

RELAY_SCORE_CACHE_LOCK = threading.RLock()
RELAY_SCORE_CACHE_PATH = APP_DIR / "relay_score_cache.json"
RELAY_SCORE_CACHE_VERSION = 1
RELAY_SCORE_CACHE_MAX_ENTRIES = 12


def _relay_score_cache_default():
    return {"version": RELAY_SCORE_CACHE_VERSION, "entries": {}}


def _relay_score_cache_load():
    try:
        if RELAY_SCORE_CACHE_PATH.exists():
            data = json.loads(RELAY_SCORE_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data
    except Exception:
        pass
    return _relay_score_cache_default()


def _relay_score_cache_save(data):
    try:
        entries = data.get("entries") if isinstance(data, dict) else {}
        if isinstance(entries, dict) and len(entries) > RELAY_SCORE_CACHE_MAX_ENTRIES:
            ordered = sorted(
                entries.items(),
                key=lambda pair: float((pair[1] or {}).get("updated_at") or 0),
                reverse=True,
            )[:RELAY_SCORE_CACHE_MAX_ENTRIES]
            data["entries"] = dict(ordered)
        tmp = RELAY_SCORE_CACHE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(RELAY_SCORE_CACHE_PATH)
    except Exception as exc:
        write_live_log(f"SCORE RELAIS CACHE SAVE ERREUR {exc}")


def _relay_score_cache_key(circuit_id, context_key, drivers):
    rows = ",".join(str(int(d.get("apex_row") or 0)) for d in sorted(drivers, key=lambda x: int(x.get("apex_row") or 0)))
    raw = f"{circuit_id}|{context_key}|{rows}".encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:32]


def _relay_score_stop_signature(drivers):
    parts = []
    for d in sorted(drivers, key=lambda x: int(x.get("apex_row") or 0)):
        row = int(d.get("apex_row") or 0)
        try:
            stops = int(float(d.get("pit_stops") or 0))
        except Exception:
            stops = 0
        try:
            laps = int(float(d.get("laps") or 0))
        except Exception:
            laps = 0
        # Le cache résultat doit aussi refléter l'avancement du relais. Sinon
        # un refresh navigateur peut récupérer des meilleurs secteurs STATS
        # anciens tant que le nombre d'arrêts n'a pas changé.
        parts.append(f"{row}:{stops}:{laps}")
    return "|".join(parts)


def _relay_score_cache_get(cache_key):
    """V7.2.1791 : Postgres/RecorderStore d'abord, JSON seulement en secours local."""
    with RELAY_SCORE_CACHE_LOCK:
        try:
            manager = _get_recorder_manager()
            cached = manager.store.get_analyzer_relay_cache(cache_key)
            if cached:
                return deepcopy(cached)
        except Exception as exc:
            write_live_log(f"SCORE RELAIS CACHE DB READ FALLBACK {exc}")
        data = _relay_score_cache_load()
        return deepcopy((data.get("entries") or {}).get(cache_key) or {})


def _relay_score_cache_put(cache_key, entry):
    """Persiste les relais/scorings Analyzer en base ; miroir JSON pour le dev local."""
    with RELAY_SCORE_CACHE_LOCK:
        saved_db = False
        try:
            manager = _get_recorder_manager()
            manager.store.put_analyzer_relay_cache(cache_key, deepcopy(entry))
            manager.store.prune_analyzer_relay_cache(24)
            saved_db = True
        except Exception as exc:
            write_live_log(f"SCORE RELAIS CACHE DB WRITE FALLBACK {exc}")
        # Le miroir JSON reste utile en développement SQLite et pour compatibilité.
        if not saved_db or not getattr(getattr(_get_recorder_manager(), 'store', None), 'persistent', False):
            data = _relay_score_cache_load()
            data.setdefault("entries", {})[cache_key] = deepcopy(entry)
            _relay_score_cache_save(data)


def _relay_score_job_cleanup():
    now = time.time()
    with RELAY_SCORE_JOB_LOCK:
        expired = [
            job_id for job_id, item in RELAY_SCORE_JOBS.items()
            if now - float(item.get("updated_at") or item.get("created_at") or now) > RELAY_SCORE_JOB_TTL_S
        ]
        for job_id in expired:
            RELAY_SCORE_JOBS.pop(job_id, None)


def _relay_score_job_public(item):
    return {
        "id": item.get("id"),
        "status": item.get("status"),
        "circuit_id": item.get("circuit_id"),
        "progress": deepcopy(item.get("progress") or {}),
        "error": item.get("error"),
        "result": deepcopy(item.get("result")) if item.get("status") == "done" else None,
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "cache": deepcopy(item.get("cache") or {}),
    }


def _relay_score_run_job(job_id):
    with RELAY_SCORE_JOB_LOCK:
        item = RELAY_SCORE_JOBS.get(job_id)
        if not item:
            return
        circuit_id = item["circuit_id"]
        drivers = deepcopy(item["drivers"])
        cache_key = str(item.get("cache_key") or "")
        stop_signature = str(item.get("stop_signature") or "")
        force = bool(item.get("force"))
        item["status"] = "running"
        item["updated_at"] = time.time()

    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit:
        with RELAY_SCORE_JOB_LOCK:
            item = RELAY_SCORE_JOBS.get(job_id)
            if item:
                item.update(status="error", error="Circuit inconnu", updated_at=time.time())
        return

    cache_entry = _relay_score_cache_get(cache_key) if cache_key else {}
    if (not force and cache_entry and
            str(cache_entry.get("stop_signature") or "") == stop_signature and
            isinstance(cache_entry.get("result"), dict)):
        cached_result = deepcopy(cache_entry["result"])
        cached_result["source"] = "server-result-cache"
        cached_result["durationMs"] = 0
        cached_result["cache"] = {
            "hit": True,
            "reusedTeams": len(drivers),
            "fetchedTeams": 0,
            "totalTeams": len(drivers),
        }
        with RELAY_SCORE_JOB_LOCK:
            current = RELAY_SCORE_JOBS.get(job_id)
            if current and not current.get("cancelled"):
                current.update(
                    status="done",
                    result=cached_result,
                    cache=deepcopy(cached_result["cache"]),
                    progress={"phase": "done", "done": len(drivers), "total": len(drivers), "team": ""},
                    updated_at=time.time(),
                )
        return

    def progress(payload):
        with RELAY_SCORE_JOB_LOCK:
            current = RELAY_SCORE_JOBS.get(job_id)
            if not current or current.get("cancelled"):
                raise RuntimeError("SCORE_RELAIS_JOB_CANCELLED")
            current["progress"] = dict(payload or {})
            current["updated_at"] = time.time()

    try:
        def cancelled():
            with RELAY_SCORE_JOB_LOCK:
                current = RELAY_SCORE_JOBS.get(job_id)
                return not current or bool(current.get("cancelled"))
        result = fetch_and_compute(
            circuit, drivers, _apex_http_request,
            progress=progress, max_workers=4, cancelled=cancelled,
            cached_teams=deepcopy(cache_entry.get("teams") or {}),
        )
        team_cache = result.pop("_team_cache", {})
        result_cache_info = deepcopy(result.get("cache") or {})
        if cache_key:
            _relay_score_cache_put(cache_key, {
                "circuit_id": circuit_id,
                "context_key": item.get("context_key"),
                "stop_signature": stop_signature,
                "teams": team_cache,
                "result": deepcopy(result),
                "updated_at": time.time(),
            })
        with RELAY_SCORE_JOB_LOCK:
            current = RELAY_SCORE_JOBS.get(job_id)
            if current:
                if current.get("cancelled"):
                    current.update(status="cancelled", result=None, updated_at=time.time())
                else:
                    current.update(
                        status="done",
                        result=result,
                        cache=result_cache_info,
                        progress={"phase": "done", "done": len(drivers), "total": len(drivers), "team": ""},
                        updated_at=time.time(),
                    )
    except Exception as exc:
        with RELAY_SCORE_JOB_LOCK:
            current = RELAY_SCORE_JOBS.get(job_id)
            if current:
                if current.get("cancelled") or str(exc) == "SCORE_RELAIS_JOB_CANCELLED":
                    current.update(status="cancelled", error=None, updated_at=time.time())
                else:
                    current.update(status="error", error=str(exc), updated_at=time.time())
                    write_live_log(f"SCORE RELAIS SERVEUR ERREUR {exc}")


@app.post("/api/apex/relay-scores")
def apex_relay_scores_start():
    """Lance une reconstruction SCORE RELAIS serveur, adaptée aux 12H/24H."""
    _relay_score_job_cleanup()
    # Never start an expensive STATS reconstruction outside an active course.
    # When a session is active, clients should read the Recorder snapshot,
    # rather than launching another worker per phone.
    with TEAM_DATA_LOCK:
        active = _active_session_for_workspace(TEAM_DATA, _current_workspace_id())
    if not active:
        return jsonify(ok=False, error="Créez une Session Course pour enregistrer les Score Relais sur Render."), 409
    if active.get("recorder_id"):
        return jsonify(ok=False, error="Recorder actif : consultez /api/race-session/score-snapshot, aucun second calcul nécessaire."), 409
    body = request.get_json(force=True, silent=True) or {}
    circuit_id = str(body.get("circuit_id") or STATE.get("circuit_id") or "")
    context_key = str(body.get("context_key") or "")[:300]
    force = bool(body.get("force"))
    drivers = body.get("drivers") or []
    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit:
        return jsonify(ok=False, error="Circuit inconnu"), 400
    if not isinstance(drivers, list) or not drivers:
        return jsonify(ok=False, error="Aucune équipe à reconstruire"), 400
    safe = []
    for driver in drivers[:100]:
        try:
            row_id = int(driver.get("apex_row") or 0)
        except Exception:
            row_id = 0
        if not row_id:
            continue
        safe.append({
            "apex_row": row_id,
            "driver": str(driver.get("driver") or "")[:160],
            "pilot": str(driver.get("pilot") or "")[:160],
            "kart": str(driver.get("kart") or driver.get("apex") or "")[:40],
            "laps": driver.get("laps"),
            "pit_stops": driver.get("pit_stops"),
        })
    if not safe:
        return jsonify(ok=False, error="Aucune ligne Apex valide"), 400
    job_id = secrets.token_urlsafe(12)
    now = time.time()
    cache_key = _relay_score_cache_key(circuit_id, context_key, safe)
    stop_signature = _relay_score_stop_signature(safe)
    item = {
        "id": job_id, "status": "queued", "circuit_id": circuit_id, "drivers": safe,
        "context_key": context_key, "cache_key": cache_key, "stop_signature": stop_signature, "force": force,
        "progress": {"phase": "queued", "done": 0, "total": len(safe), "team": ""},
        "result": None, "error": None, "cancelled": False, "cache": {},
        "created_at": now, "updated_at": now,
    }
    with RELAY_SCORE_JOB_LOCK:
        RELAY_SCORE_JOBS[job_id] = item
    threading.Thread(target=_relay_score_run_job, args=(job_id,), daemon=True, name=f"relay-score-{job_id[:6]}").start()
    return jsonify(ok=True, job=_relay_score_job_public(item))


@app.get("/api/apex/relay-scores/<job_id>")
def apex_relay_scores_status(job_id):
    _relay_score_job_cleanup()
    with RELAY_SCORE_JOB_LOCK:
        item = RELAY_SCORE_JOBS.get(str(job_id))
        if not item:
            return jsonify(ok=False, error="Job SCORE RELAIS introuvable"), 404
        return jsonify(ok=True, job=_relay_score_job_public(item))


@app.post("/api/apex/relay-scores/<job_id>/cancel")
def apex_relay_scores_cancel(job_id):
    with RELAY_SCORE_JOB_LOCK:
        item = RELAY_SCORE_JOBS.get(str(job_id))
        if not item:
            return jsonify(ok=False, error="Job SCORE RELAIS introuvable"), 404
        item["cancelled"] = True
        if item.get("status") in ("queued", "running"):
            item["status"] = "cancelled"
        item["updated_at"] = time.time()
        return jsonify(ok=True, job=_relay_score_job_public(item))


def _apex_request_port(circuit):
    """Déduit le port HTTP Apex du port WebSocket (port WS = port requête + 3)."""
    match = re.search(r":(\d+)(?:/|$)", str(circuit.get("websocket_url") or ""))
    if not match:
        return None
    port = int(match.group(1)) - 3
    return port if port > 0 else None


def _apex_http_request(circuit, command):
    port = _apex_request_port(circuit)
    if not port:
        raise ValueError("Port Apex introuvable pour ce circuit")
    encoded = urllib.parse.urlencode({"port": port, "request": command}).encode("utf-8")
    req = urllib.request.Request(
        "https://live-data.apex-timing.com/live-timing/commonv2/functions/request.php",
        data=encoded,
        headers={
            "User-Agent": "Mozilla/5.0 Velocity/7.2.135",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Origin": circuit.get("live_url") or "https://www.apex-timing.com",
            "Referer": circuit.get("live_url") or "https://www.apex-timing.com/",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read().decode("utf-8", errors="replace"), port


def _apex_session_kind(name):
    """Classe une session Apex sans dépendre de son identifiant numérique."""
    normalized = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").casefold()
    normalized = re.sub(r"[^a-z0-9]+", " ", normalized).strip()
    if re.search(r"\b(qualification|qualif|qualifying|tijdrijden|chrono|chronos|time trial|time attack)\b", normalized):
        return "qualification"
    if re.search(r"\b(endurance|resistencia|resistance|24h|12h|8h|6h|4h|2h)\b", normalized):
        return "endurance"
    if re.search(r"\b(sprint|race|course|finale|final|heat|manche)\b", normalized):
        return "race"
    if re.search(r"\b(practice|training|warm ?up|essai|essais|free practice)\b", normalized):
        return "practice"
    return "other"


def _parse_apex_sessions(raw):
    sessions = []
    for order, line in enumerate(str(raw or "").splitlines()):
        line = line.strip()
        if not line or "#" not in line:
            continue
        session_id, name = line.split("#", 1)
        session_id, name = session_id.strip(), name.strip()
        if not session_id or not name or session_id.casefold() == "error":
            continue
        sessions.append({"id": session_id, "name": name, "kind": _apex_session_kind(name), "order": order})
    return sessions


@app.get("/api/apex/sessions")
def apex_sessions():
    """Liste structurée des sessions historiques telle que fournie par Apex via S#."""
    circuit_id = str(request.args.get("circuit_id") or STATE.get("circuit_id") or "")
    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit:
        return jsonify(ok=False, error="Circuit inconnu"), 400
    try:
        raw, port = _apex_http_request(circuit, "S#")
        return jsonify(ok=True, sessions=_parse_apex_sessions(raw), raw=raw, port=port)
    except Exception as exc:
        write_live_log(f"SESSIONS APEX ERREUR {exc}")
        return jsonify(ok=False, error=str(exc)), 502


@app.post("/api/apex/history")
def apex_history():
    """Proxy limité aux commandes de consultation Apex utilisées par Analyzer."""
    body = request.get_json(force=True) or {}
    circuit_id = str(body.get("circuit_id") or STATE.get("circuit_id") or "")
    command = str(body.get("request") or "").strip()
    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit:
        return jsonify(ok=False, error="Circuit inconnu"), 400
    # Lecture seule : liste/snapshot et données L/P/B/INF uniquement.
    if not command or len(command) > 1000 or not re.fullmatch(r"[SDBINFPL#\-.0-9]+", command):
        return jsonify(ok=False, error="Commande Apex non autorisée"), 400
    try:
        raw, port = _apex_http_request(circuit, command)
        return jsonify(ok=True, raw=raw, port=port, request=command)
    except Exception as exc:
        write_live_log(f"HISTORIQUE APEX ERREUR {exc}")
        return jsonify(ok=False, error=str(exc)), 502


def _recorder_authorized():
    return _velocity_is_authorized()


def _recorder_manager_or_response():
    if not _recorder_authorized():
        return None, (jsonify(ok=False, error="Velocity Lab Recorder est réservé aux comptes Velocity autorisés."), 403)
    try:
        return _get_recorder_manager(), None
    except Exception as exc:
        return None, (jsonify(ok=False, error=f"Data Recorder indisponible : {exc}", storage={"persistent": False, "label": "Base indisponible"}), 503)


@app.get("/api/lab/recorders")
def lab_recorders():
    manager, error = _recorder_manager_or_response()
    if error:
        return error
    payload_data = manager.status()
    payload_data.update(ok=True, circuits=[{
        "id": c.get("id"), "name": c.get("name"), "country": c.get("country"),
        "websocket_ready": bool(c.get("websocket_url")),
    } for c in load_circuits()])
    return jsonify(payload_data)


@app.post("/api/lab/recorders")
def lab_recorder_create():
    manager, error = _recorder_manager_or_response()
    if error:
        return error
    body = request.get_json(force=True, silent=True) or {}
    circuit_id = str(body.get("circuit_id") or "").strip()
    name = str(body.get("name") or "").strip()
    # A passive Lab view, page reload or circuit selection cannot start an
    # autonomous server recorder; the UI has to request manual creation.
    if body.get("manual_start") is not True:
        return jsonify(ok=False, error="Démarrage manuel requis depuis Velocity Lab."), 400
    if not circuit_id:
        return jsonify(ok=False, error="Sélectionnez un circuit Apex."), 400
    # Autonomous one-shot Lab Recorder, mutually exclusive with race-session collector.
    # RecorderManager.create also rejects a concurrent collector on this circuit.
    try:
        circuit = next((c for c in load_circuits() if str(c.get("id")) == circuit_id), None)
        if not circuit:
            return jsonify(ok=False, error="Circuit Apex inconnu."), 404
        with TEAM_DATA_LOCK:
            active = _active_session_for_workspace(TEAM_DATA, _current_workspace_id())
        if active and active.get("status") == "active" and str(active.get("circuit_id") or "") == circuit_id:
            return jsonify(ok=False, error="Le Recorder de cette Session Course fonctionne déjà ; utilisez son export."), 409
        recording = manager.create(name or "Velocity Lab", circuit_id, origin="lab_manual")
        return jsonify(ok=True, recording=recording), 201
    except ValueError as exc:
        return jsonify(ok=False, error=str(exc)), 409
    except Exception as exc:
        app.logger.exception("Démarrage Recorder Velocity Lab")
        return jsonify(ok=False, error=str(exc)), 500


@app.post("/api/lab/recorders/<recording_id>/stop")
def lab_recorder_stop(recording_id):
    manager, error = _recorder_manager_or_response()
    if error:
        return error
    try:
        recording = manager.stop(recording_id)
        return jsonify(ok=True, recording=recording)
    except KeyError:
        return jsonify(ok=False, error="Enregistrement introuvable."), 404
    except Exception as exc:
        return jsonify(ok=False, error=str(exc)), 400


@app.delete("/api/lab/recorders/<recording_id>")
def lab_recorder_delete(recording_id):
    manager, error = _recorder_manager_or_response()
    if error:
        return error
    try:
        if not manager.store.delete_recording(recording_id):
            return jsonify(ok=False, error="Enregistrement introuvable."), 404
        return jsonify(ok=True)
    except ValueError as exc:
        return jsonify(ok=False, error=str(exc)), 409


@app.get("/api/lab/recorders/<recording_id>/export")
def lab_recorder_export(recording_id):
    manager, error = _recorder_manager_or_response()
    if error:
        return error
    try:
        memory, filename = manager.store.export_zip(recording_id)
    except KeyError:
        return jsonify(ok=False, error="Enregistrement introuvable."), 404
    return send_file(memory, mimetype="application/zip", as_attachment=True, download_name=filename, max_age=0)


@app.get("/api/weather")
def weather():
    circuit_id = str(request.args.get("circuit_id") or STATE.get("circuit_id") or "")
    circuit = next((c for c in load_circuits() if c["id"] == circuit_id), None)
    if not circuit:
        return jsonify(ok=False, error="Circuit inconnu"), 400
    try:
        return jsonify(ok=True, weather=_weather_for_circuit(circuit))
    except Exception as exc:
        write_live_log(f"MÉTÉO ERREUR {exc}")
        return jsonify(ok=False, error=str(exc)), 502


@app.get("/api/state")
def get_state():
    # Every request uses the latest state. ETag=exact payload bytes, so a 304
    # cannot hide a new Apex chrono. No debounce, no throttling of the live.
    data = payload()
    grant = _velocity_access_grant() if not _velocity_is_authorized() else None
    if VELOCITY_EMERGENCY_PUBLIC and not _velocity_is_authorized():
        data["driver_message"] = None
        data["analyzer_rules"] = None
        data["analyzer_strategy"] = None
        data["spotter"] = {}
        data["workspace"] = {"id": _current_workspace_id(), "owner": False, "can_manage": False}
    if grant:
        # Keep public timing grid for last-lap comparison. Never expose internal
        # admin workspace, team management, private messaging or strategy.
        allowed = set(grant.get("modes") or [])
        data["driver_message"] = None
        data["analyzer_rules"] = data.get("analyzer_rules") if "analyzer" in allowed else None
        data["analyzer_strategy"] = data.get("analyzer_strategy") if "analyzer" in allowed else None
        if "spotter" not in allowed:
            data["spotter"] = {}
        # Consistent with the isolated runtime used by this invited user.
        data["workspace"] = {"id": _velocity_guest_runtime_id(grant)}
    raw = app.json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:24]
    if request.headers.get("If-None-Match", "").strip('"') == digest:
        response = app.response_class(status=304)
    else:
        # Fast compression on 4G, without slowing polling when gzip is not useful.
        if request.headers.get("X-Velocity-Mobile") == "1" and "gzip" in request.headers.get("Accept-Encoding", "") and len(raw) > 4096:
            import gzip
            encoded = gzip.compress(raw, compresslevel=1, mtime=0)
            response = app.response_class(encoded, mimetype="application/json")
            response.headers["Content-Encoding"] = "gzip"
        else:
            response = app.response_class(raw, mimetype="application/json")
    response.headers["ETag"] = f'"{digest}"'
    response.headers["Cache-Control"] = "private, no-cache, must-revalidate"
    response.headers["Vary"] = "X-Velocity-Mobile, Accept-Encoding"
    return response


@app.post("/api/analyzer-rules")
def update_analyzer_rules():
    body = request.get_json(force=True, silent=True) or {}
    rules = body.get("rules")
    if not isinstance(rules, dict):
        return jsonify(ok=False, error="Règlement Analyzer invalide"), 400
    allowed = {"raceHours", "requiredStops", "minStintMinutes", "maxStintMinutes", "minPitSeconds", "pitCloseMinutes", "safetyMarginMinutes", "driversCount", "driverMinimumMinutes"}
    clean = {key: deepcopy(value) for key, value in rules.items() if key in allowed}
    snapshot = {"rules": clean, "updated_at_ms": int(time.time() * 1000), "circuit_id": str(STATE.get("circuit_id") or ""), "app_release": APP_VERSION}
    with ANALYZER_RULES_LOCK:
        STATE["analyzer_rules"] = snapshot
    return jsonify(ok=True, analyzer_rules=deepcopy(snapshot))


@app.get("/api/analyzer-rules")
def get_analyzer_rules():
    with ANALYZER_RULES_LOCK:
        return jsonify(ok=True, analyzer_rules=deepcopy(STATE.get("analyzer_rules")))


@app.post("/api/analyzer-strategy")
def update_analyzer_strategy():
    body = request.get_json(force=True, silent=True) or {}
    snapshot = body.get("strategy")
    if not isinstance(snapshot, dict):
        return jsonify(ok=False, error="Stratégie Analyzer invalide"), 400
    allowed = {"followed_driver", "score", "confidence", "track", "delta", "impact", "capital", "targetLong", "pitCloseRemaining", "recommendation", "windowLabel", "kind", "kartWindow"}
    clean = {key: deepcopy(value) for key, value in snapshot.items() if key in allowed}
    clean["updated_at_ms"] = int(time.time() * 1000)
    clean["circuit_id"] = str(STATE.get("circuit_id") or "")
    clean["app_release"] = APP_VERSION
    with ANALYZER_STRATEGY_LOCK:
        STATE["analyzer_strategy"] = clean
    return jsonify(ok=True, analyzer_strategy=deepcopy(clean))


@app.get("/api/analyzer-strategy")
def get_analyzer_strategy():
    with ANALYZER_STRATEGY_LOCK:
        return jsonify(ok=True, analyzer_strategy=deepcopy(STATE.get("analyzer_strategy")))


@app.post("/api/kart-setup")
def velocity_update_kart_setup():
    """Single SQL-backed mode/epoch, shared by every Render process.

    Selecting the initial mode preserves the existing KV registry. Resetting
    or changing mode rotates both the registry AND the scoring epoch together.
    """
    body = request.get_json(force=True, silent=True) or {}
    mode = body.get("mode")
    reset = body.get("reset") is True
    try:
        workspace, context = _spotter_registry_run_context()
        service = KartScoringScope(_spotter_persistent_store())
        current = service.read(workspace, context)
        with TEAM_DATA_LOCK:
            course = _active_session_for_workspace(TEAM_DATA, _current_workspace_id())
        if course and course.get('status') == 'active':
            if reset or (current['mode'] and current['mode'] != mode):
                return jsonify(ok=False,error='Terminez la Session Course avant de réinitialiser les notes ou changer le mode kart.'),409
        selected, prior = service.select(workspace,context,mode=mode,reset=reset,
                                          expected_run_id=body.get('run_id'))
        if selected is None:
            return jsonify(ok=False,error='La course a changé sur un autre appareil',
                           mode=prior['mode'],epoch=prior['epoch'],run_id=prior['run_id']),409
        # Compatibility mirror only. It is NEVER an authority for SQL scores.
        STATE['kart_setup_mode'] = selected['mode']
        STATE['kart_scoring_epoch'] = selected['epoch']
        return jsonify(ok=True,mode=selected['mode'],epoch=selected['epoch'],
                       run_id=selected['run_id'])
    except ValueError as exc:
        return jsonify(ok=False,error=str(exc)),400
    except Exception as exc:
        app.logger.exception('Configuration kart SQL indisponible')
        return jsonify(ok=False,error='Configuration kart indisponible',detail=str(exc)),503


def _spotter_persistent_store():
    """One shared source for all browsers and Render workers (Postgres on Render)."""
    _get_recorder_manager()
    if RECORDER_STORE is None:
        raise RuntimeError("Stockage partagé indisponible")
    return RECORDER_STORE


def _spotter_storage_key(workspace_id, circuit_id):
    '''Separate Quick Change snapshots per circuit without changing the KV store.'''
    wid = str(workspace_id or '').strip()
    cid = str(circuit_id or '').strip()
    if not wid or not cid:
        raise ValueError('Espace et circuit requis pour le suivi Spotter')
    # Keep the existing workspace-scoped database schema and CAS semantics.
    return f'{wid}:circuit:{cid}'


def _spotter_shared_read(workspace_id, circuit_id=None):
    '''Read only the circuit requested, with a safe one-time legacy migration.'''
    cid = str(circuit_id or STATE.get('circuit_id') or '').strip()
    if not cid:
        return {}
    store = _spotter_persistent_store()
    scoped_key = _spotter_storage_key(workspace_id, cid)
    row = store._execute(
        'SELECT revision,snapshot_json FROM velocity_spotter_shared_state WHERE workspace_id=?',
        (scoped_key,), fetchone=True)
    if not row:
        # Existing V1855 records are keyed only by workspace. Migrate them solely
        # when their recorded circuit matches, never to a different track.
        legacy = store._execute(
            'SELECT revision,snapshot_json,updated_at_ms FROM velocity_spotter_shared_state WHERE workspace_id=?',
            (workspace_id,), fetchone=True)
        if legacy:
            try:
                data = json.loads(legacy['snapshot_json'])
            except (TypeError, ValueError):
                data = {}
            if isinstance(data, dict) and str(data.get('circuit_id') or '') == cid:
                store._execute('''INSERT INTO velocity_spotter_shared_state
                    (workspace_id,revision,snapshot_json,updated_at_ms)
                    VALUES(?,?,?,?) ON CONFLICT(workspace_id) DO NOTHING''',
                    (scoped_key, int(legacy['revision']), legacy['snapshot_json'],
                     int(legacy['updated_at_ms'] or 0)))
                row = store._execute(
                    'SELECT revision,snapshot_json FROM velocity_spotter_shared_state WHERE workspace_id=?',
                    (scoped_key,), fetchone=True)
    if not row:
        return {}
    data = json.loads(row['snapshot_json'])
    if not isinstance(data, dict) or str(data.get('circuit_id') or '') != cid:
        raise ValueError('Etat Spotter lie a un autre circuit')
    data['revision'] = int(row['revision'])
    return data


def _spotter_registry_run_context():
    """Resolve KV from the requested circuit, not another tab's current course.

    Only an active Session Course FOR THE REQUESTED CIRCUIT contributes its
    session id. Browser navigation is read-only and never rotates a run.
    """
    workspace_id = _current_workspace_id()
    requested = str(request.headers.get('X-Velocity-KV-Circuit') or
                    request.args.get('circuit_id') or '').strip()[:128]
    circuit_id = requested or str(STATE.get('circuit_id') or '').strip()
    with TEAM_DATA_LOCK:
        active = deepcopy(_active_session_for_workspace(TEAM_DATA, workspace_id))
    if active and active.get('status') == 'active' and not circuit_id:
        circuit_id = str(active.get('circuit_id') or '')
    same_session = bool(active and active.get('status') == 'active' and
                        str(active.get('circuit_id') or '') == circuit_id)
    session_id = str(active.get('id') or '') if same_session else ''
    title = str(STATE.get('apex_session_title') or '') if not requested or requested == str(STATE.get('circuit_id') or '') else ''
    scoped = (kv_migrate_legacy_scope(_spotter_persistent_store(), workspace_id, circuit_id)
              if circuit_id else workspace_id)
    return scoped, {'circuit_id': circuit_id, 'session_id': session_id,
                    'session_title': title,
                    'title_observed_at_ms': int(STATE.get('apex_session_title_seen_at_ms') or 0),
                    'circuit_observed_at_ms': int(STATE.get('circuit_selected_at_ms') or 0)}


def _spotter_registry_response(run):
    return {"run_id":run["run_id"], "circuit_id":run.get("circuit_id") or "",
            "session_id":run.get("session_id") or "",
            "session_title":run.get("session_title") or "",
            "started_at_ms":run.get("started_at_ms") or 0}


# V1851: a KV tracking session is an explicit opt-in recorder, NOT a Session Course.
# It uses the existing recorder worker and the existing KV score formula unchanged.
# Names include both workspace and registry run to prevent cross-race attribution.
VELOCITY_KV_RECORDER_PREFIX = "KV_TRACK_V1851:"


def _kv_tracker_name(workspace, run_id):
    return f"{VELOCITY_KV_RECORDER_PREFIX}{workspace}:{run_id}"


def _kv_active_recorder(store, workspace, run_id):
    name = _kv_tracker_name(workspace, run_id)
    return next((r for r in store.active_recordings() if r.get("name") == name), None)


def _kv_bound_recorder(store, workspace, run_id, circuit_id):
    """A KV view can share an already running recorder without opening a new Apex socket."""
    row=store._execute("SELECT recording_id FROM velocity_kv_recorder_bindings WHERE workspace_id=? AND run_id=? AND circuit_id=?",
        (workspace,run_id,circuit_id),fetchone=True)
    if not row:return None
    active={str(r.get('id')):r for r in store.active_recordings()}
    return active.get(str(row['recording_id']))


def _kv_bind_recorder(store, workspace, run_id, circuit_id, recording_id):
    store._execute("""INSERT INTO velocity_kv_recorder_bindings
        (workspace_id,run_id,circuit_id,recording_id,updated_at_ms) VALUES(?,?,?,?,?)
        ON CONFLICT(workspace_id) DO UPDATE SET run_id=excluded.run_id,
        circuit_id=excluded.circuit_id,recording_id=excluded.recording_id,
        updated_at_ms=excluded.updated_at_ms""",
        (workspace,run_id,circuit_id,str(recording_id),int(time.time()*1000)))


def _kv_server_scored_count(store, workspace, context):
    """Read-only status; do not trigger notes or modify the KV registry."""
    try:
        scope = KartScoringScope(store).read(workspace, context)
        rows = json.loads(scope['registry'].get('registry_json') or '{}')
        return sum(1 for row in rows.values() if isinstance(row, dict)
                   and isinstance(row.get('speed'), dict)
                   and row['speed'].get('source') == 'server-recorder'
                   and row['speed'].get('epoch') == scope['epoch'])
    except Exception:
        return 0


@app.post("/api/spotter-kv-tracking")
def velocity_start_kv_tracking():
    """Activate KV collection on a deliberate Karts-tab click; reuse a live recorder."""
    try:
        workspace, context = _spotter_registry_run_context()
        circuit=context.get('circuit_id')
        if not circuit:
            return jsonify(ok=False,error="Sélectionnez d'abord un circuit Apex."),400
        manager=_get_recorder_manager()
        store=manager.store
        # A historical virtual recorder may still reserve this circuit even
        # after V1877 disabled the engine. Clean only those obsolete workers.
        _retire_obsolete_vvce_recorders(manager,circuit)
        # A binding is the single source of truth for an explicitly active KV
        # analysis. All start/stop/rotation transitions are serialized by the
        # existing RecorderStore lock, not by browser flags or Apex title.
        with store._lock:
            service=KartScoringScope(store)
            scope=service.read(workspace,context)
            run_id=scope['run_id']
            active=_kv_bound_recorder(store,workspace,run_id,circuit)
            if active:
                return jsonify(ok=True,recording_id=active['id'],status='collecting',run_id=run_id,
                               scored_count=_kv_server_scored_count(store,workspace,context))
            # Resolve the source BEFORE archiving a legacy non-empty run.
            # A user-started Lab Recorder already owns the Apex connection:
            # attaching KV scoring to it must not create another recorder or
            # stop Lab. Never attach to a foreign workspace's KV recorder.
            with TEAM_DATA_LOCK:
                course=deepcopy(_active_session_for_workspace(TEAM_DATA,_current_workspace_id()))
            active_for_circuit=[r for r in store.active_recordings()
                                if str(r.get('circuit_id') or '')==circuit]
            session_id=(str(course.get('recorder_id') or '')
                        if course and course.get('status')=='active'
                        and str(course.get('circuit_id') or '')==circuit else '')
            session_source=next((r for r in active_for_circuit
                                 if str(r.get('id'))==session_id),None)
            lab_source=next((r for r in active_for_circuit
                             if str((r.get('metadata') or {}).get('launch_origin') or '')=='lab_manual'),None)
            recording=session_source or lab_source
            if recording is None and active_for_circuit:
                # Preserve the exclusive-capture invariant for unrecognised
                # or foreign KV jobs; do not silently steal their ownership.
                return jsonify(ok=False,error=(
                    'Une collecte inconnue utilise déjà ce circuit. '
                    'Le Suivi Karts ne peut pas s’y rattacher automatiquement.')),409
            if recording is not None:
                other_binding=store._execute(
                    'SELECT workspace_id,run_id FROM velocity_kv_recorder_bindings WHERE recording_id=?',
                    (str(recording['id']),),fetchone=True)
                if other_binding and str(other_binding.get('workspace_id'))!=workspace:
                    return jsonify(ok=False,error='Ce Recorder est déjà lié au suivi KV d’un autre espace.'),409
            # V1891 legacy case: an inactive, non-empty registry is archived
            # when the user explicitly starts a fresh analysis. The source
            # choice must not affect that rotation.
            if json.loads(scope['registry'].get('registry_json') or '{}'):
                selected, previous=service.rotate(workspace,context,expected_run_id=run_id)
                if selected is None:
                    return jsonify(ok=False,error='Suivi modifié sur un autre appareil'),409
                run_id=selected['run_id']
            if recording is None:
                recording=manager.create(_kv_tracker_name(workspace,run_id),circuit,origin='kv_manual')
            _kv_bind_recorder(store,workspace,run_id,circuit,recording['id'])
            source_kind=('session_recorder' if session_source else
                         'lab_recorder' if lab_source else 'collecting')
            return jsonify(ok=True,recording_id=recording['id'],
                           status=source_kind,run_id=run_id,scored_count=0)
    except Exception as exc:
        app.logger.exception('Activation collecte KV')
        return jsonify(ok=False,error='Collecte des notes KV indisponible',detail=str(exc)),503


@app.delete("/api/spotter-kv-tracking")
def velocity_stop_kv_tracking():
    """Detach scoring; stop only the dedicated KV recorder, never a Session recorder."""
    try:
        workspace,context=_spotter_registry_run_context()
        store=_spotter_persistent_store()
        # A completed analysis is immutable. A new empty run is installed
        # immediately so Spotter and Analyzer cannot display old scores as live.
        # Session Course recorders are deliberately never stopped here.
        dedicated=None
        with store._lock:
            service=KartScoringScope(store)
            scope=service.read(workspace,context)
            run_id=scope['run_id']
            binding=store._execute(
                'SELECT recording_id FROM velocity_kv_recorder_bindings WHERE workspace_id=? AND run_id=? AND circuit_id=?',
                (workspace,run_id,context['circuit_id']),fetchone=True)
            if not binding:
                return jsonify(ok=True,stopped=False,run_id=run_id)
            bound=_kv_bound_recorder(store,workspace,run_id,context['circuit_id'])
            dedicated=(bound if bound and str(bound.get('name') or '').startswith(VELOCITY_KV_RECORDER_PREFIX) else None)
            store._execute('DELETE FROM velocity_kv_recorder_bindings WHERE workspace_id=? AND run_id=?',
                           (workspace,run_id))
            selected,_=service.rotate(workspace,context,expected_run_id=run_id)
            if selected is None:
                return jsonify(ok=False,error='Suivi modifié sur un autre appareil'),409
        if dedicated:
            try:
                _get_recorder_manager().stop(dedicated['id'])
            except Exception:
                app.logger.exception('Recorder KV : arrêt après archivage du registre')
        return jsonify(ok=True,stopped=True,archived_run_id=run_id,run_id=selected['run_id'],
                       registry={},registry_updated_at_ms=int(selected['registry'].get('updated_at_ms') or 0))
    except Exception as exc:
        app.logger.exception('Arrêt collecte KV')
        return jsonify(ok=False,error="Arrêt de la collecte KV impossible",detail=str(exc)),503


def _kv_tracking_health(recording, now_ms=None):
    """Classify live KV worker state without writing data or touching Apex.

    'active' requires a worker recording and recent frames. An old binding
    cannot turn the Analyzer button green merely because it still exists.
    """
    if not recording:
        return {'state':'inactive','message':'Aucun suivi actif', 'last_message_at_ms':0}
    now_ms=int(now_ms if now_ms is not None else time.time()*1000)
    last=int(recording.get('last_message_at_ms') or 0)
    desired=str(recording.get('desired_status') or '').lower()
    runtime=str(recording.get('runtime_status') or recording.get('status') or '').lower()
    base={'last_message_at_ms':last}
    if desired!='recording' or runtime in ('stopped','finished','error','failed'):
        return dict(base,state='interrupted',message='Recorder arrêté ou indisponible')
    if runtime in ('starting','waiting') or not last:
        return dict(base,state='starting',message='Connexion au flux Apex en cours')
    if runtime!='recording':
        return dict(base,state='interrupted',message='Recorder en reconnexion')
    if now_ms-last>20000:
        return dict(base,state='interrupted',message='Aucune donnée Apex récente (plus de 20 s)')
    return dict(base,state='active',message='Flux Apex reçu · analyse KV active')


@app.get("/api/spotter-registry")
def get_spotter_registry():
    try:
        workspace,context=_spotter_registry_run_context()
        run=RegistryRuns(_spotter_persistent_store()).current(workspace,**context)
        result=_spotter_registry_response(run)
        setup=KartScoringScope(_spotter_persistent_store()).read(workspace,context)
        registry=json.loads(run['registry_json'])
        with TEAM_DATA_LOCK:
            active_course=_active_session_for_workspace(TEAM_DATA,_current_workspace_id())
        kv_recorder=_kv_active_recorder(_spotter_persistent_store(),workspace,setup['run_id'])
        bound_recorder=_kv_bound_recorder(_spotter_persistent_store(),workspace,setup['run_id'],context['circuit_id'])
        has_source=bool(bound_recorder)
        num_server_scores=sum(1 for row in registry.values() if isinstance(row,dict)
           and (row.get('speed') or {}).get('source')=='server-recorder'
           and (row.get('speed') or {}).get('epoch')==setup['epoch'])
        scoring_status=('tracking_not_active' if not has_source else
           'waiting_for_kv' if not registry else
           'waiting_for_recorder_laps' if not num_server_scores else 'scoring')
        # Read-only health of the ACTUALLY bound recorder. A binding alone is
        # insufficient to promise a running analysis after a worker failure.
        recorder_health = _kv_tracking_health(bound_recorder)
        result.update(kart_mode=setup['mode'],kart_scoring_epoch=setup['epoch'],
                      kart_scoring_status=scoring_status,kart_scored_count=num_server_scores,
                      kart_tracking_active=has_source,
                      kart_tracking_health=recorder_health['state'],
                      kart_tracking_health_message=recorder_health['message'],
                      kart_tracking_last_message_at_ms=recorder_health['last_message_at_ms'],
                      workspace_id=_current_workspace_id(),
                      ok=True,registry=registry,
                      registry_updated_at_ms=int(run.get("updated_at_ms") or 0))
        response=jsonify(result)
        response.headers["Cache-Control"]="private, no-store"
        return response
    except Exception as exc:
        return jsonify(ok=False,error="Registre partagé indisponible",detail=str(exc)),503


@app.post("/api/spotter-registry")
def update_spotter_registry():
    body=request.get_json(force=True,silent=True) or {}
    registry=body.get("registry")
    if not isinstance(registry,dict):
        return jsonify(ok=False,error="Registre Spotter invalide"),400
    clean={}
    for kv,row in list(registry.items())[:250]:
        if not isinstance(row,dict):continue
        item=deepcopy(row)
        clean[str(kv)[:32]]=item
    try:
        base_updated_at_ms = int(body.get("base_updated_at_ms"))
    except (ValueError, TypeError):
        return jsonify(ok=False,error="Révision du registre KV absente"),400
    try:
        workspace,context=_spotter_registry_run_context()
        store=_spotter_persistent_store()
        current=KartScoringScope(store).read(workspace,context)
        if not _kv_bound_recorder(store,workspace,current['run_id'],context['circuit_id']):
            return jsonify(ok=False,error='Suivi Karts inactif : démarrez le suivi avant de modifier le registre.'),409
        runs=RegistryRuns(store)
        success,run=runs.save(workspace,str(body.get("run_id") or ""),clean,
                              base_updated_at_ms=base_updated_at_ms,**context)
        if not success:
            return jsonify(ok=False,error="Conflit de version KV : recharger le registre actuel",
                           registry_updated_at_ms=int(run.get("updated_at_ms") or 0),
                           **_spotter_registry_response(run)),409
        merged_only=bool(run.get("history_merge_only"))
        result=dict(ok=True,count=len(json.loads(run["registry_json"])),
                    registry_updated_at_ms=int(run.get("updated_at_ms") or 0),
                    history_merge_only=merged_only,
                    history_events_added=int(run.get("history_events_added") or 0),
                    **_spotter_registry_response(run))
        if merged_only:
            # Client must replace its stale snapshot with the authoritative
            # registry without silently discarding new in-flight edits.
            result["registry"]=json.loads(run["registry_json"])
        return jsonify(result)
    except Exception as exc:
        return jsonify(ok=False,error="Sauvegarde registre impossible",detail=str(exc)),503


@app.post("/api/spotter-registry/confirm-transfer")
def velocity_confirm_physical_kv_transfer():
    """An explicit human confirmation; no inferred assignment from Apex alone."""
    body=request.get_json(silent=True) or {}
    try:
        revision=int(body.get('base_updated_at_ms'))
    except (ValueError,TypeError):
        return jsonify(ok=False,error="Révision du registre manquante"),400
    try:
        workspace,context=_spotter_registry_run_context()
        if not context.get('circuit_id'):
            return jsonify(ok=False,error="Sélectionnez un circuit"),400
        store=_spotter_persistent_store()
        current=KartScoringScope(store).read(workspace,context)
        if not _kv_bound_recorder(store,workspace,current['run_id'],context['circuit_id']):
            return jsonify(ok=False,error='Suivi Karts inactif : transfert refusé.'),409
        runs=RegistryRuns(store)
        ok,run,message=runs.confirm_transfer(workspace,str(body.get('run_id') or ''),
            body.get('kv'),body.get('team'),body.get('team_label'),
            base_updated_at_ms=revision,**context)
        if not ok:
            return jsonify(ok=False,error=message,
                registry_updated_at_ms=int((run or {}).get('updated_at_ms') or 0)), (409 if run is not None else 400)
        return jsonify(ok=True,status=message,registry=json.loads(run['registry_json']),
            registry_updated_at_ms=int(run['updated_at_ms']),**_spotter_registry_response(run))
    except Exception:
        app.logger.exception('Confirmation du transfert KV')
        return jsonify(ok=False,error="Confirmation du KV indisponible"),503


@app.post("/api/spotter-registry/seed-live")
def seed_spotter_registry_live():
    """Server-authoritative initial KV labels, provisional until Spotter confirms."""
    body=request.get_json(silent=True) or {}
    try:
        workspace,context=_spotter_registry_run_context()
        store=_spotter_persistent_store()
        with store._lock:
            scope=KartScoringScope(store).read(workspace,context)
            if str(body.get('run_id') or '') != scope['run_id'] or not _kv_bound_recorder(
                    store,workspace,scope['run_id'],context['circuit_id']):
                return jsonify(ok=False,error='Démarrez le Suivi Karts avant toute attribution KV.'),409
            ok,run=RegistryRuns(store).seed_live(
                workspace,str(body.get('run_id') or ''),body.get('teams') or [],**context)
        result=dict(ok=ok,registry=json.loads(run['registry_json']),
                    registry_updated_at_ms=int(run.get('updated_at_ms') or 0),
                    **_spotter_registry_response(run))
        response=jsonify(result);response.headers['Cache-Control']='private, no-store'
        return response,200 if ok else 409
    except Exception as exc:
        return jsonify(ok=False,error='Attribution KV indisponible',detail=str(exc)),503


@app.post("/api/spotter-registry/new-course")
def new_spotter_registry_course():
    """Manual race boundary for recurring events with an identical Apex title."""
    try:
        workspace,context=_spotter_registry_run_context()
        runs=RegistryRuns(_spotter_persistent_store())
        body=request.get_json(silent=True) or {}
        current=runs.current(workspace,**context)
        if str(body.get("run_id") or "")!=str(current["run_id"]):
            return jsonify(ok=False,error="Le registre a déjà changé de course",**_spotter_registry_response(current)),409
        selected, _prior=KartScoringScope(_spotter_persistent_store()).rotate(
            workspace,context,expected_run_id=current['run_id'])
        if selected is None:
            return jsonify(ok=False,error='Course KV modifiée entre-temps'),409
        # An explicit new race invalidates the previous KV recorder. Stop it
        # before a user can start collecting evidence for the new run.
        previous_bound=_kv_bound_recorder(_spotter_persistent_store(),workspace,current['run_id'],context['circuit_id'])
        previous_kv=(previous_bound if previous_bound and str(previous_bound.get('name') or '').startswith(VELOCITY_KV_RECORDER_PREFIX) else None)
        _spotter_persistent_store()._execute(
            'DELETE FROM velocity_kv_recorder_bindings WHERE workspace_id=? AND run_id=?',
            (workspace,current['run_id']))
        if previous_kv:
            try:
                _get_recorder_manager().stop(previous_kv['id'])
            except Exception:
                app.logger.exception('Arrêt du Recorder KV de la course archivée')
        next_run=selected['registry']
        STATE['kart_setup_mode']=selected['mode']
        STATE['kart_scoring_epoch']=selected['epoch']
        return jsonify(ok=True,registry={},registry_updated_at_ms=int(next_run.get("updated_at_ms") or 0),
                       kart_mode=selected['mode'],kart_scoring_epoch=selected['epoch'],
                       **_spotter_registry_response(next_run))
    except Exception as exc:
        return jsonify(ok=False,error="Nouvelle course impossible",detail=str(exc)),503


# V7.2.1895 — Read-only KV archives for Velocity Lab. Never rotates a registry,
# creates a Recorder, or changes the circuit currently being viewed.
def _kv_lab_saved_runs():
    store = _spotter_persistent_store()
    root_workspace = str(_current_workspace_id())
    # Include legacy archives, and circuit-scoped registers introduced in V1893.
    # Prefix test uses substr rather than LIKE so wildcard characters in ids
    # cannot broaden the tenant scope.
    prefix = root_workspace + ':circuit:'
    args = (root_workspace, len(prefix), prefix)
    archived = store._execute(
        """SELECT *, 'archived' AS archive_kind FROM velocity_spotter_registry_archive
        WHERE workspace_id=? OR substr(workspace_id,1,?)=?
        ORDER BY archived_at_ms DESC""", args, fetchall=True) or []
    current = store._execute(
        """SELECT *, 'current' AS archive_kind FROM velocity_spotter_registry_runs
        WHERE workspace_id=? OR substr(workspace_id,1,?)=?
        ORDER BY started_at_ms DESC""", args, fetchall=True) or []
    return archived + [r for r in current if r.get('registry_json') and
                       r.get('registry_json') != '{}']


def _kv_lab_run_summary(row):
    try:
        registry = json.loads(row.get('registry_json') or '{}')
        if not isinstance(registry, dict): registry = {}
    except (ValueError, TypeError): registry = {}
    count = sum(1 for v in registry.values() if isinstance(v, dict))
    scored = sum(1 for v in registry.values() if isinstance(v, dict) and
                 isinstance(v.get('bestEver'), dict) and v['bestEver'].get('score') is not None)
    return {'run_id': str(row.get('run_id') or ''),
            'circuit_id': str(row.get('circuit_id') or ''),
            'session_title': str(row.get('session_title') or ''),
            'started_at_ms': int(row.get('started_at_ms') or 0),
            'archived_at_ms': int(row.get('archived_at_ms') or 0),
            'kind': row.get('archive_kind') or 'archived',
            'kart_count': count, 'scored_count': scored}


@app.get('/api/spotter-registry/archives')
def kv_lab_list_archives():
    try:
        records = [_kv_lab_run_summary(r) for r in _kv_lab_saved_runs()]
        records.sort(key=lambda r:r['archived_at_ms'] or r['started_at_ms'], reverse=True)
        response = jsonify(ok=True, runs=records)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    except Exception:
        app.logger.exception('Liste historiques KV')
        return jsonify(ok=False,error='Historiques KV indisponibles'),503


@app.get('/api/spotter-registry/archives/<run_id>')
def kv_lab_archive_detail(run_id):
    try:
        # Never accept arbitrary database identifiers or workspace ids from the URL.
        if not run_id or len(run_id)>128 or not all(c.isalnum() or c in '-_' for c in run_id):
            return jsonify(ok=False,error='Identifiant d’archive invalide'),400
        row = next((r for r in _kv_lab_saved_runs() if str(r.get('run_id')) == run_id), None)
        if row is None:
            return jsonify(ok=False,error='Analyse KV introuvable'),404
        registry = json.loads(row.get('registry_json') or '{}')
        if not isinstance(registry,dict): registry={}
        response = jsonify(ok=True,run=_kv_lab_run_summary(row),registry=registry)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    except Exception:
        app.logger.exception('Lecture historique KV')
        return jsonify(ok=False,error='Lecture de l’historique KV indisponible'),503


@app.get("/api/spotter-registry/archives/export")
def spotter_registry_archives_export():
    """Archives are downloadable, never merged into a live kart registry."""
    try:
        workspace,context=_spotter_registry_run_context()
        runs=RegistryRuns(_spotter_persistent_store())
        current=runs.current(workspace,**context)
        archives=runs.archives(workspace)
        legacy_workspace=_current_workspace_id()
        if legacy_workspace != workspace:
            archives += [a for a in runs.archives(legacy_workspace)
                         if str(a.get('circuit_id') or '')==context['circuit_id']]
        memory=io.BytesIO()
        with zipfile.ZipFile(memory,"w",zipfile.ZIP_DEFLATED) as bundle:
            index=[]
            for item in archives:
                index.append({key:item.get(key) for key in ("run_id","circuit_id","session_id","session_title","started_at_ms","archived_at_ms")})
                bundle.writestr("courses/"+str(item["run_id"])+".json",
                    json.dumps({"metadata":index[-1],"registry":json.loads(item["registry_json"])},ensure_ascii=False,indent=2))
            bundle.writestr("archives_index.json",json.dumps({"active_run":_spotter_registry_response(current),"archives":index},ensure_ascii=False,indent=2))
        memory.seek(0)
        return send_file(memory,mimetype="application/zip",as_attachment=True,
            download_name="Velocity_Archives_KV_"+datetime.now().strftime("%Y%m%d")+".zip")
    except Exception as exc:
        return jsonify(ok=False,error="Export archives KV indisponible",detail=str(exc)),503


@app.post("/api/spotter-monitor-lease")
def spotter_monitor_lease():
    """Only one Spotter browser may translate Apex transitions into events."""
    body = request.get_json(silent=True) or {}
    client_id = str(body.get("client_id") or "").strip()[:110]
    if not client_id:
        return jsonify(ok=False,error="Identifiant Spotter manquant"),400
    try:
        store = _spotter_persistent_store()
        wid = _spotter_storage_key(_current_workspace_id(), STATE.get('circuit_id'))
        now = int(time.time()*1000)
        expires = now + 5000
        row = store._execute("""INSERT INTO velocity_spotter_monitor_lease
            (workspace_id,client_id,expires_at_ms) VALUES(?,?,?)
            ON CONFLICT(workspace_id) DO UPDATE
            SET client_id=excluded.client_id,expires_at_ms=excluded.expires_at_ms
            WHERE velocity_spotter_monitor_lease.client_id=excluded.client_id
               OR velocity_spotter_monitor_lease.expires_at_ms<?
            RETURNING client_id,expires_at_ms""",
            (wid,client_id,expires,now),fetchone=True)
        return jsonify(ok=True,owner=bool(row and row['client_id']==client_id),
                       workspace_id=wid,lease_until_ms=int(row['expires_at_ms']) if row else None)
    except Exception as exc:
        return jsonify(ok=False,error="Arbitrage Apex indisponible",detail=str(exc)),503

@app.post("/api/spotter-state")
def update_spotter_state():
    body = request.get_json(force=True, silent=True) or {}
    snapshot = body.get("spotter")
    if not isinstance(snapshot, dict):
        return jsonify(ok=False, error="État Spotter invalide"), 400
    allowed = {"configured", "mode", "queue_mode", "queue", "maintenance", "incoming", "assignments", "movement_log", "incoming_queue_selections", "kart_tracking_enabled", "mutation_at_ms", "setup_karts", "setup_queue_files", "free_started_at", "pit_ins", "pit_outs", "recalibrating", "client_id", "app_release", "next_kv_number", "monitor_primed", "last_driver_status", "circuit_id"}
    if str(snapshot.get("app_release") or "") != APP_VERSION:
        return jsonify(ok=False, error="Version Spotter obsolète", expected=APP_VERSION), 409
    clean = {key: deepcopy(value) for key, value in snapshot.items() if key in allowed}
    violation=spotter_snapshot_error(clean)
    if violation:
        return jsonify(ok=False,error=violation),422
    try:
        revision = int(body.get("base_revision"))
    except (TypeError,ValueError):
        return jsonify(ok=False,error="Révision Spotter absente"),400
    try:
        store = _spotter_persistent_store()
        workspace_id = _current_workspace_id()
        current_circuit = str(STATE.get('circuit_id') or '').strip()
        submitted_circuit = str(clean.get('circuit_id') or '').strip()
        if not current_circuit or submitted_circuit != current_circuit:
            return jsonify(ok=False,error='Circuit Spotter modifie : recharger le contexte avant toute ecriture',
                           circuit_id=current_circuit),409
        scoped_key = _spotter_storage_key(workspace_id, current_circuit)
        now = int(time.time()*1000)
        if revision != 0 and not _spotter_shared_read(workspace_id, current_circuit):
            return jsonify(ok=False,error="Nouvel espace Spotter : révision 0 attendue",
                           empty_workspace=True,workspace_id=workspace_id,revision=0),409
        clean.update(revision=revision+1, updated_at_ms=now,
                     circuit_id=current_circuit)
        # Atomic compare-and-swap on Postgres/SQLite: two clients cannot overwrite
        # a more recent mutation, even when handled by different server workers.
        row = store._execute("""INSERT INTO velocity_spotter_shared_state
            (workspace_id,revision,snapshot_json,updated_at_ms)
            VALUES(?,?,?,?) ON CONFLICT(workspace_id) DO UPDATE
            SET revision=excluded.revision,snapshot_json=excluded.snapshot_json,updated_at_ms=excluded.updated_at_ms
            WHERE velocity_spotter_shared_state.revision=? RETURNING revision""",
            (scoped_key,revision+1,json.dumps(clean,ensure_ascii=False),now,revision),fetchone=True)
        if not row:
            return jsonify(ok=False,error="État Spotter modifié sur un autre appareil",
                           spotter=_spotter_shared_read(workspace_id),workspace_id=workspace_id),409
        with SPOTTER_LOCK:
            STATE["spotter"] = clean
        return jsonify(ok=True,revision=revision+1,updated_at_ms=now,workspace_id=workspace_id)
    except Exception as exc:
        return jsonify(ok=False,error="Synchronisation Spotter indisponible",detail=str(exc)),503


@app.get("/api/spotter-state")
def get_spotter_state():
    try:
        workspace_id = _current_workspace_id()
        circuit_id = str(STATE.get('circuit_id') or '')
        requested = str(request.args.get('circuit_id') or circuit_id)
        if requested != circuit_id:
            return jsonify(ok=False,error='Circuit change pendant la lecture Spotter',circuit_id=circuit_id),409
        shared = _spotter_shared_read(workspace_id, circuit_id)
        response=jsonify(ok=True, spotter=shared, workspace_id=workspace_id,circuit_id=circuit_id,server_version=APP_VERSION,storage_backend=_spotter_persistent_store().backend)
        response.headers["Cache-Control"]="private, no-store"
        return response
    except Exception as exc:
        return jsonify(ok=False,error="Lecture Spotter indisponible",detail=str(exc)),503

@app.post("/api/mode")
def set_mode():
    value = request.get_json(force=True).get("mode")
    if value not in {"qualification", "sprint", "endurance", "analyzer"}:
        return jsonify(ok=False), 400
    STATE["mode"] = "endurance" if value == "analyzer" else value
    return jsonify(ok=True)


def reset_race_state_for_new_circuit(circuit_id):
    """Vide toutes les données appartenant au circuit précédent."""
    with DRIVER_MESSAGE_LOCK:
        STATE["driver_message"] = None
    # Le Quick Change est partagé entre Analyzer et Spotter pour un circuit donné.
    # Un changement de piste ne doit jamais réutiliser les files du circuit précédent.
    with SPOTTER_LOCK:
        STATE["spotter"] = {"configured": False, "updated_at_ms": int(time.time() * 1000), "queue_mode": 1, "setup_karts": ["X"], "setup_queue_files": [1], "queue": [], "maintenance": [], "incoming": [], "assignments": {}, "mode": "live", "app_release": APP_VERSION, "client_id": "server-reset", "circuit_id": str(circuit_id or "")}
        STATE["spotter_registry"] = {}
        STATE["apex_session_title"] = ""
        STATE["apex_session_title_seen_at_ms"] = 0
        STATE["kart_setup_mode"] = None
        STATE["kart_scoring_epoch"] = secrets.token_hex(8)
    with ANALYZER_STRATEGY_LOCK:
        STATE["analyzer_strategy"] = None
    # Le live principal est ouvert dans chaque navigateur. Ne jamais arrêter ici
    # un éventuel worker serveur global : une autre Session Velocity pourrait être active.
    APEX_TABLE.reset()
    PROTOCOL_ENGINE.reset()
    EVENT_STORE.reset()
    RACE_STATE.reset_state(circuit_id)


@app.post("/api/circuit")
def set_circuit():
    body = request.get_json(force=True, silent=True) or {}
    circuit_id = str(body.get("circuit_id") or "").strip()
    circuits = {str(c.get("id") or "").strip(): c for c in load_circuits()}
    if not circuit_id or circuit_id not in circuits:
        return jsonify(ok=False, error="Circuit inconnu dans la configuration du serveur."), 400
    workspace_id = _current_workspace_id()
    with TEAM_DATA_LOCK:
        active_session = deepcopy(_active_session_for_workspace(TEAM_DATA, workspace_id))
    if active_session and str(active_session.get("circuit_id") or "") != circuit_id:
        return jsonify(ok=False, error="Circuit verrouillé par la Session Course active de cette Session Velocity. Terminez-la avant de changer de circuit."), 423
    try:
        # Plusieurs appareils (TM Analyzer + Spotter smartphone) peuvent sélectionner
        # le même circuit. Ne jamais réinitialiser l'état partagé si le circuit est
        # déjà actif : le deuxième appareil doit récupérer le Quick Change existant.
        current_circuit = str(STATE.get("circuit_id") or "").strip()
        if current_circuit != circuit_id:
            if current_circuit:
                # Best-effort legacy migration: database unavailability must not
                # prevent switching the live circuit itself.
                try:
                    _spotter_shared_read(workspace_id, current_circuit)
                except Exception:
                    app.logger.warning('Migration Spotter differee pour %s', current_circuit, exc_info=True)
            reset_race_state_for_new_circuit(circuit_id)
    except Exception as error:
        app.logger.exception("Erreur pendant la sélection du circuit %s", circuit_id)
        return jsonify(ok=False, error=f"Initialisation du circuit impossible : {error}"), 500
    STATE["circuit_selected_at_ms"] = int(time.time()*1000)
    # Never persist/rotate the shared kart or Spotter run for a guest.
    # Admin behavior is unchanged; guests only modify their private live view.
    # Merely consulting a different circuit must NEVER archive an active KV run.
    # The next circuit-scoped GET reads the existing run (or creates an empty one).
    return jsonify(ok=True, circuit_id=circuit_id, circuit_name=circuits[circuit_id].get("name"))




# V1930: les canaux sont partagés entre les appareils d'un même propriétaire,
# mais pas entre les propriétaires, circuits ou équipes. Aucun droit d'invitation
# n'est modifié et le canal n'est pas lié au runtime ACCESS-... de l'invité.
def _driver_message_channel(workspace_id, circuit_id, team_name):
    normalized = " ".join(str(team_name or "").split()).casefold()
    if not workspace_id or not circuit_id or not normalized:
        return None
    identifier = "\0".join((str(workspace_id), str(circuit_id), normalized))
    return hashlib.sha256(identifier.encode("utf-8")).hexdigest()


@app.get("/api/access/driver-message")
def guest_driver_message():
    grant = _velocity_access_grant()
    if not grant or "endurance" not in set(grant.get("modes") or []):
        return jsonify(ok=False, error="Focus Endurance non autorisé."), 403
    # Le canal est résolu via la présence Focus authentifiée en SQL (pas via
    # un champ arbitraire transmis par le navigateur). Fonctionne entre workers.
    try:
        control = _velocity_focus_store().get_access_focus_control(str(grant['id']))
        presence = _velocity_focus_presence_public(control.get('presence'), int(time.time()*1000))
        if not presence or presence.get('mode') != 'endurance':
            return jsonify(ok=True, message=None)
        team_name = str(presence.get('followed_driver') or '').strip()
        circuit_id = str(presence.get('circuit_id') or '').strip()
        if not team_name or not any(t.get('driver') == team_name for t in presence.get('teams') or []):
            return jsonify(ok=True, message=None)
        channel = _driver_message_channel(grant.get('workspace_id'), circuit_id, team_name)
        if not channel:
            return jsonify(ok=True, message=None)
        record = _get_recorder_manager().store.get_shared_driver_message(channel)
    except Exception:
        app.logger.exception("Messagerie pilote : lecture SQL impossible")
        return jsonify(ok=False, error="Messagerie temporairement indisponible."), 503
    now_ms = int(time.time() * 1000)
    if not record or now_ms > int(record.get("created_at_ms") or 0) + (15000 if record.get("urgent") else 90000):
        return jsonify(ok=True, message=None)
    # Ne retourner que les champs nécessaires à l'affichage, jamais les accès.
    return jsonify(ok=True, message={key: record.get(key) for key in (
        "id", "message", "urgent", "target_driver", "baseline_laps",
        "created_at_ms", "duration_ms", "delivered_at_ms")})


@app.post("/api/driver-message")
def send_driver_message():
    body = request.get_json(force=True) or {}
    text = str(body.get("message") or "").strip()
    urgent = bool(body.get("urgent"))
    if not text:
        return jsonify(ok=False, error="Le message est vide."), 400
    if len(text) > 25:
        return jsonify(ok=False, error="Le message dépasse 25 caractères."), 400
    target_name = str(STATE.get("followed_driver") or "").strip()
    target = driver_by_name(target_name)
    if not target_name or not target:
        return jsonify(ok=False, error="Aucune équipe suivie active."), 400
    if not _velocity_is_authorized():
        return jsonify(ok=False, error="Administrateur requis."), 403
    circuit_id = str(STATE.get("circuit_id") or "")
    channel = _driver_message_channel(_current_workspace_id(), circuit_id, target_name)
    if not channel:
        return jsonify(ok=False, error="Circuit ou équipe non sélectionné."), 400
    now_ms = int(time.time() * 1000)
    with DRIVER_MESSAGE_LOCK:
        STATE["driver_message"] = {
            "id": f"msg-{now_ms}",
            "message": text,
            "urgent": urgent,
            "target_driver": target_name,
            "baseline_laps": int(target.get("laps") or 0),
            "created_at_ms": now_ms,
            "delivered_at_ms": now_ms if urgent else None,
            "delivery_reason": "urgent" if urgent else "line_crossing",
            "duration_ms": 15000,
        }
        message_copy = deepcopy(STATE["driver_message"])
    try:
        _get_recorder_manager().store.put_shared_driver_message(channel, message_copy)
    except Exception:
        with DRIVER_MESSAGE_LOCK:
            if (STATE.get("driver_message") or {}).get("id") == message_copy["id"]:
                STATE["driver_message"] = None
        app.logger.exception("Messagerie pilote : sauvegarde SQL impossible")
        return jsonify(ok=False, error="Message non enregistré sur le serveur."), 503
    return jsonify(ok=True, message=message_copy)


@app.post("/api/follow")
def follow():
    name = request.get_json(force=True).get("driver")
    if not driver_by_name(name):
        return jsonify(ok=False), 400
    with DRIVER_MESSAGE_LOCK:
        STATE["driver_message"] = None
    STATE["followed_driver"] = name
    STATE["followed_locked"] = True
    driver = driver_by_name(name)
    STATE["followed_snapshot"] = deepcopy(driver)
    RACE_STATE.followed_crossing_marker[name] = (driver.get("laps"), driver.get("last"))
    STATE["qualif_crossing"] = None
    return jsonify(ok=True)


@app.post("/api/test-crossing")
def test_crossing():
    p = request.get_json(force=True)
    driver = driver_by_name(STATE["followed_driver"])
    if not driver:
        return jsonify(ok=False), 400
    last_lap = p.get("lap", driver["last"])
    driver["last"] = last_lap
    driver["laps"] += 1
    ranking = sorted(
        [d for d in STATE.get("drivers", []) if time_to_seconds(d.get("best")) < 9999],
        key=lambda d: time_to_seconds(d.get("best")),
    )
    leader = ranking[0] if ranking else None
    second = ranking[1] if len(ranking) > 1 else None
    last_sec = time_to_seconds(last_lap)
    leader_sec = time_to_seconds(leader.get("best")) if leader else 9999
    is_session_best = bool(
        leader
        and leader.get("driver") == driver.get("driver")
        and abs(last_sec - leader_sec) < 0.0005
    )
    if is_session_best and second:
        reference_driver = second.get("driver") or "—"
        delta = last_sec - time_to_seconds(second.get("best"))
    elif is_session_best:
        reference_driver = "—"
        delta = 0.0
    else:
        reference_driver = leader.get("driver") if leader else "—"
        delta = last_sec - leader_sec if leader else 0.0
    STATE["qualif_crossing"] = {
        "event_id": datetime.now().isoformat(timespec="milliseconds"),
        "position": driver["pos"],
        "delta": fmt_delta(delta),
        "reference_driver": reference_driver,
        "is_session_best": is_session_best,
    }
    return jsonify(ok=True)


@app.post("/api/clear-crossing")
def clear_crossing():
    STATE["qualif_crossing"] = None
    return jsonify(ok=True)


@app.post("/api/add-penalty")
def add_penalty():
    p = request.get_json(force=True)
    driver, penalty = p.get("driver", "").strip(), p.get("penalty", "").strip()
    if not driver or not penalty:
        return jsonify(ok=False), 400
    now = datetime.now().isoformat(timespec="seconds")
    STATE["penalties"].append({"driver": driver, "penalty": penalty, "at": now, "time": now[11:16]})
    STATE["penalties"].sort(key=lambda item: item.get("at", ""), reverse=True)
    return jsonify(ok=True)


@app.post("/api/move")
def move():
    p = request.get_json(force=True)
    try:
        pos = int(p.get("pos"))
    except Exception:
        return jsonify(ok=False), 400
    target = driver_by_name(p.get("driver"))
    other = next((d for d in STATE["drivers"] if d["pos"] == pos), None)
    if not target or not other:
        return jsonify(ok=False), 400
    target["pos"], other["pos"] = other["pos"], target["pos"]
    return jsonify(ok=True)


@app.post("/api/add-quick-change")
def add_quick_change():
    p = request.get_json(force=True)
    item = {
        "queue": len(STATE["quick_change"]) + 1,
        "pit_time": datetime.now().strftime("%H:%M:%S"),
        "pace_rank": p.get("pace_rank", "8/32"),
        "previous_team": p.get("previous_team", "NOUVELLE ÉQUIPE"),
        "kart": int(p.get("kart", 99)),
        "avg5": p.get("avg5", "1:06.500"),
        "kart_delta": p.get("kart_delta", "--"),
    }
    STATE["quick_change"].append(item)
    STATE["generic_alert"] = {
        "event_id": datetime.now().isoformat(timespec="milliseconds"),
        "title": "AJOUTÉ AU QUICK CHANGE",
        "line1": item["previous_team"],
        "line2": f"Kart {item['kart']} — Rang {item['pace_rank']}",
    }
    return jsonify(ok=True)


@app.post("/api/pop-quick-change")
def pop_quick_change():
    if STATE["quick_change"]:
        STATE["quick_change"].pop(0)
        for i, item in enumerate(STATE["quick_change"], 1):
            item["queue"] = i
    return jsonify(ok=True)


@app.post("/api/live/reconnect")
def reconnect_live():
    if not STATE.get("circuit_id"):
        return jsonify(ok=False, error="Sélectionnez un circuit"), 400
    circuit = next((c for c in load_circuits() if c["id"] == STATE["circuit_id"]), None)
    return jsonify(ok=True, circuit=circuit)



def extract_apex_session_title(frame):
    """Extrait title2/title1 d'Apex sans toucher au moteur de timing V172."""
    if not isinstance(frame, str):
        return ""
    patterns = (
        r"(?:^|[\r\n\s])title2\|(?:[^|\r\n]*\|)?([^|\r\n]+)",
        r"(?:^|[\r\n\s])title1\|(?:[^|\r\n]*\|)?([^|\r\n]+)",
    )
    for pattern in patterns:
        matches = re.findall(pattern, frame, re.IGNORECASE)
        if matches:
            value = re.sub(r"\s+", " ", str(matches[-1] or "")).strip()
            if value:
                return value
    return ""


@app.post("/api/apex/frame")
def apex_frame():
    payload_data = request.get_json(force=True, silent=True) or {}
    frame = payload_data.get("frame", "")
    frame_circuit_id = payload_data.get("circuit_id")
    if not isinstance(frame, str) or not frame:
        return jsonify(ok=False, error="Trame Apex vide"), 400
    # Une ancienne WebSocket peut encore livrer une dernière trame pendant le
    # changement de piste. Elle est ignorée pour empêcher tout mélange.
    if frame_circuit_id != STATE.get("circuit_id"):
        return jsonify(ok=True, ignored=True, error="Trame d'un ancien circuit ignorée")

    runtime = _runtime_for_workspace()
    if runtime.duplicate_frame(frame_circuit_id, frame):
        return jsonify(ok=True, duplicate=True, decoded_count=0, unknown_count=0, interpreted_events=[])

    # Invited browsers decode Apex only inside their private runtime.
    # No traffic capture or disk recorder is started by a shared-access link.
    guest_live = not _velocity_is_authorized()
    if not guest_live:
        write_traffic("IN", frame)
    incoming_session_title = extract_apex_session_title(frame)
    if incoming_session_title:
        STATE["apex_session_title"] = incoming_session_title
        STATE["apex_session_title_seen_at_ms"] = int(time.time()*1000)
    grid = parse_grid_frame(frame)
    initial_updates = grid.updates if grid else []
    grid_removed_rows = []
    if grid:
        # Un `grid||` Apex est un snapshot complet du classement live. Les
        # lignes absentes de ce nouveau GRID ne doivent donc plus subsister
        # dans Analyzer / Qualification / Sprint / Endurance. On purge
        # uniquement l'état live en mémoire : historiques et Recorder restent
        # intacts.
        active_grid_rows = set(grid.rows)
        table_removed = APEX_TABLE.retain_rows(active_grid_rows)
        protocol_removed = PROTOCOL_ENGINE.retain_rows(active_grid_rows)
        grid_removed_rows = sorted(set(table_removed) | set(protocol_removed.get("protocol", [])) | set(protocol_removed.get("interpreter", [])))
        PROTOCOL_ENGINE.interpreter.set_schema(grid.schema, grid.labels)
    updates, unknown = decode_frame(frame)
    PROTOCOL_ENGINE.observe_frame(frame, grid, initial_updates + updates)
    changes = []
    interpreted_events = []
    for update in initial_updates:
        change = APEX_TABLE.apply(update)
        changes.append(change.to_dict())
        PROTOCOL_ENGINE.apply(update, change.previous_value, initial=True)
    for update in updates:
        change = APEX_TABLE.apply(update)
        changes.append(change.to_dict())
        interpreted_events.extend(PROTOCOL_ENGINE.apply(update, change.previous_value))

    snapshot = PROTOCOL_ENGINE.snapshot()
    # Indique à RaceState qu'un GRID complet vient d'être reçu. Même un GRID
    # sans concurrent doit pouvoir vider le classement live précédent.
    snapshot["grid_authoritative"] = bool(grid is not None)
    snapshot["grid_rows"] = sorted(grid.rows) if grid else []
    snapshot["grid_removed_rows"] = grid_removed_rows
    sync_state_from_race(snapshot, interpreted_events)
    now = datetime.now().isoformat(timespec="seconds")
    with LIVE_LOCK:
        STATE["live"]["messages"] += 1
        STATE["live"]["parsed_updates"] += len(initial_updates) + len(updates)
        STATE["live"]["last_message_at"] = now
        STATE["live"]["last_frame_preview"] = frame[:180].replace("\n", " · ")
        STATE["live"]["status"] = "receiving"
        STATE["connection"] = "LIVE • DONNÉES RÉELLES"
    if not guest_live:
        EVENT_STORE.append({"type": "websocket_frame", "raw": frame, "updates": updates_to_dicts(initial_updates + updates), "changes": changes, "unknown": unknown, "interpreted_events": interpreted_events})
    return jsonify(ok=True, decoded_count=len(initial_updates)+len(updates), unknown_count=len(unknown), race=snapshot, interpreted_events=interpreted_events)


@app.post("/api/apex/status")
def apex_browser_status():
    data = request.get_json(force=True, silent=True) or {}
    status = str(data.get("status", "idle"))
    connection = str(data.get("connection", status.upper()))
    error = data.get("error")
    set_live_status(status, connection, error)
    return jsonify(ok=True)


@app.get("/api/live/diagnostics")
def live_diagnostics():
    return jsonify({"live": deepcopy(STATE["live"]), "log_file": str(LOG_FILE)})


@app.post("/api/developer/settings")
def developer_settings():
    data = request.get_json(force=True, silent=True) or {}
    developer_mode = bool(data.get("developer_mode", STATE.get("developer_mode", False)))
    recording = bool(data.get("traffic_recording", STATE.get("traffic_recording", False)))
    STATE["developer_mode"] = developer_mode
    if recording and not STATE.get("traffic_recording"):
        # Chaque démarrage produit une capture propre et facile à partager.
        LOG_MANAGER.reset_traffic()
        STATE["traffic_recording_started_at"] = datetime.now().isoformat(timespec="seconds")
        write_live_log("Boîte noire Apex démarrée")
    elif not recording and STATE.get("traffic_recording"):
        write_live_log("Boîte noire Apex arrêtée")
    STATE["traffic_recording"] = recording
    return jsonify(ok=True, developer_mode=developer_mode, traffic_recording=recording)


@app.post("/api/developer/outbound")
def developer_outbound():
    data = request.get_json(force=True, silent=True) or {}
    message = data.get("message", "")
    if message:
        write_traffic("OUT", message)
    return jsonify(ok=True)


@app.get("/api/developer/export-logs")
def export_logs():
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in (TRAFFIC_IN_FILE, TRAFFIC_OUT_FILE, LOG_FILE):
            if path.exists():
                archive.write(path, arcname=path.name)
        metadata = {
            "version": STATE.get("version"),
            "circuit_id": STATE.get("circuit_id"),
            "websocket_url": STATE.get("live", {}).get("websocket_url"),
            "recording_started_at": STATE.get("traffic_recording_started_at"),
            "exported_at": datetime.now().isoformat(timespec="seconds"),
        }
        archive.writestr("capture_info.json", json.dumps(metadata, ensure_ascii=False, indent=2))
    memory.seek(0)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return send_file(memory, mimetype="application/zip", as_attachment=True, download_name=f"Velocity_Apex_Logs_{stamp}.zip")


@app.post("/api/clear-alert")
def clear_alert():
    STATE["generic_alert"] = None
    return jsonify(ok=True)


threading.Timer(2.0, _resume_velocity_recorders).start()
if VELOCITY_EMERGENCY_PUBLIC:
    threading.Timer(4.0, _emergency_revoke_access_records).start()

if __name__ == "__main__":
    desktop_url = "http://127.0.0.1:8200"
    print(f"\nVelocity V{APP_VERSION} — {APP_RELEASE_NAME}")
    print(f"Application Mac : {desktop_url}")
    print(f"Application réseau : http://{local_ip()}:8200")
    print(f"Journal Apex : {LOG_FILE}")
    print("Fermer Velocity : Ctrl + C\n")
    threading.Timer(1.0, lambda: webbrowser.open(desktop_url)).start()
    app.run(host="0.0.0.0", port=8200, debug=False, threaded=True)
