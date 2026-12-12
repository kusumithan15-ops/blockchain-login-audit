import json
from flask import Blueprint, request, session, jsonify
from webauthn import (
    generate_registration_options, verify_registration_response,
    generate_authentication_options, verify_authentication_response,
    options_to_json,
)
from webauthn.helpers import bytes_to_base64url, base64url_to_bytes
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria, AuthenticatorAttachment,
    UserVerificationRequirement, PublicKeyCredentialDescriptor,
)
from .db import get_conn
from .audit import record_event

RP_ID = "localhost"
RP_NAME = "Login Audit System"
ORIGIN = "http://localhost:5000"

pk = Blueprint("passkeys", __name__, url_prefix="/passkey")

with get_conn() as _c:
    _c.execute("""
        CREATE TABLE IF NOT EXISTS passkeys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            credential_id TEXT UNIQUE NOT NULL,
            public_key TEXT NOT NULL,
            sign_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


def _log(username, event_type, success):
    record_event(username, event_type, success,
                 ip_address=request.remote_addr,
                 user_agent=request.headers.get("User-Agent", ""))


# ---------- Enroll (must already be logged in) ----------
@pk.route("/register/options", methods=["POST"])
def register_options():
    user = session.get("user")
    if not user:
        return jsonify(error="Log in first."), 401
    with get_conn() as conn:
        uid = conn.execute("SELECT id FROM users WHERE username=?", (user,)).fetchone()["id"]
        existing = conn.execute("SELECT credential_id FROM passkeys WHERE username=?", (user,)).fetchall()
    options = generate_registration_options(
        rp_id=RP_ID, rp_name=RP_NAME,
        user_id=str(uid).encode(), user_name=user,
        exclude_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(r["credential_id"])) for r in existing],
        authenticator_selection=AuthenticatorSelectionCriteria(
            authenticator_attachment=AuthenticatorAttachment.PLATFORM,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
    )
    session["pk_challenge"] = bytes_to_base64url(options.challenge)
    return options_to_json(options), 200, {"Content-Type": "application/json"}


@pk.route("/register/verify", methods=["POST"])
def register_verify():
    user = session.get("user")
    if not user or "pk_challenge" not in session:
        return jsonify(error="Start again."), 400
    try:
        v = verify_registration_response(
            credential=request.get_data(as_text=True),
            expected_challenge=base64url_to_bytes(session.pop("pk_challenge")),
            expected_rp_id=RP_ID, expected_origin=ORIGIN,
        )
    except Exception as e:
        return jsonify(error=f"Enrollment failed: {e}"), 400
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO passkeys (username, credential_id, public_key, sign_count) VALUES (?,?,?,?)",
            (user, bytes_to_base64url(v.credential_id),
             bytes_to_base64url(v.credential_public_key), v.sign_count),
        )
    _log(user, "FINGERPRINT_ENROLLED", True)
    return jsonify(ok=True)


# ---------- Login ----------
@pk.route("/login/options", methods=["POST"])
def login_options():
    username = (request.get_json(silent=True) or {}).get("username", "").strip()
    with get_conn() as conn:
        rows = conn.execute("SELECT credential_id FROM passkeys WHERE username=?", (username,)).fetchall()
    if not rows:
        return jsonify(error="No fingerprint enrolled for that user."), 404
    options = generate_authentication_options(
        rp_id=RP_ID,
        allow_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(r["credential_id"])) for r in rows],
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    session["pk_challenge"] = bytes_to_base64url(options.challenge)
    session["pk_user"] = username
    return options_to_json(options), 200, {"Content-Type": "application/json"}


@pk.route("/login/verify", methods=["POST"])
def login_verify():
    username = session.get("pk_user")
    if not username or "pk_challenge" not in session:
        return jsonify(error="Start again."), 400
    body = request.get_data(as_text=True)
    try:
        raw_id = json.loads(body)["rawId"]
        with get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM passkeys WHERE credential_id=? AND username=?", (raw_id, username)
            ).fetchone()
        if not row:
            raise ValueError("Unknown fingerprint credential")
        v = verify_authentication_response(
            credential=body,
            expected_challenge=base64url_to_bytes(session.pop("pk_challenge")),
            expected_rp_id=RP_ID, expected_origin=ORIGIN,
            credential_public_key=base64url_to_bytes(row["public_key"]),
            credential_current_sign_count=row["sign_count"],
        )
    except Exception as e:
        _log(username, "LOGIN_FINGERPRINT_FAILED", False)
        return jsonify(error=f"Fingerprint check failed: {e}"), 401
    with get_conn() as conn:
        conn.execute("UPDATE passkeys SET sign_count=? WHERE id=?", (v.new_sign_count, row["id"]))
    session.pop("pk_user", None)
    session["user"] = username
    _log(username, "LOGIN_FINGERPRINT", True)
    return jsonify(ok=True)
