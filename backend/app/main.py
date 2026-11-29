import hmac
import base64
import hashlib
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, update, text
from sqlalchemy.exc import IntegrityError

from .database import AppDeviceKey, AppUser, AuditEvent, Incident, Operator, connect_database
from .protocol import Envelope, verify_envelope
from .triage import suggest


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    status: Literal["NEW", "VERIFIED", "ASSIGNED", "RESOLVED"]
    assigned_team: str | None = Field(default=None, max_length=100)


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=12, max_length=256)


class OperatorCreate(Credentials):
    role: Literal["admin", "operator"] = "operator"


class DeviceLink(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key_id: str = Field(pattern=r"^[a-f0-9]{64}$")


PASSWORD_ROUNDS = 310_000
SESSION_SECONDS = 8 * 60 * 60


def _password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ROUNDS)
    return f"pbkdf2_sha256${PASSWORD_ROUNDS}${base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(digest).decode()}"


_DUMMY_PASSWORD_HASH = _password_hash("invalid-login-placeholder", b"rescuelink-dummy!")


def _password_matches(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256" or int(rounds) < 100_000 or int(rounds) > 2_000_000:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), base64.urlsafe_b64decode(salt), int(rounds))
        return hmac.compare_digest(actual, base64.urlsafe_b64decode(expected))
    except (ValueError, TypeError):
        return False


def _issue_session(username: str, role: str, secret: str) -> tuple[str, int]:
    expires = int(time.time()) + SESSION_SECONDS
    payload = base64.urlsafe_b64encode(json.dumps({"sub": username, "role": role, "exp": expires}, separators=(",", ":")).encode()).rstrip(b"=").decode()
    signature = base64.urlsafe_b64encode(hmac.digest(secret.encode(), payload.encode(), "sha256")).rstrip(b"=").decode()
    return f"rl1.{payload}.{signature}", expires


def _session_identity(token: str, secret: str):
    try:
        prefix, payload, signature = token.split(".", 2)
        expected = base64.urlsafe_b64encode(hmac.digest(secret.encode(), payload.encode(), "sha256")).rstrip(b"=").decode()
        if prefix != "rl1" or not hmac.compare_digest(signature, expected):
            return None
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if int(claims["exp"]) <= int(time.time()):
            return None
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def create_app(database_url=None, admin_token=None, drill_key=None):
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./rescue.db")
    admin = admin_token or os.getenv("ADMIN_TOKEN", "")
    gateway_key = drill_key or os.getenv("DRILL_KEY", "")
    if len(admin) < 24 or len(gateway_key) < 24 or admin.startswith("REPLACE_") or gateway_key.startswith("REPLACE_"):
        raise RuntimeError("Run scripts/setup.py; ADMIN_TOKEN and DRILL_KEY require at least 24 characters")

    @asynccontextmanager
    async def lifespan(app):
        engine, factory = connect_database(url)
        app.state.session_factory = factory
        yield
        engine.dispose()

    app = FastAPI(title="RescueLink — DIỄN TẬP", version="0.2.0", lifespan=lifespan,
                  docs_url="/api/docs", openapi_url="/api/openapi.json")

    @app.middleware("http")
    async def bound_request_size(request, call_next):
        # Also enforced at nginx; protects direct development API access.
        if request.method in {"POST", "PUT", "PATCH"}:
            chunks = []
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > 32768:
                    return JSONResponse({"detail": "Request too large"}, status_code=413)
                chunks.append(chunk)
            request._body = b"".join(chunks)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def session():
        with app.state.session_factory() as db:
            yield db

    def require_admin(authorization: str = Header(default=""), db=Depends(session)):
        supplied = authorization[7:] if authorization.startswith("Bearer ") else ""
        if hmac.compare_digest(supplied.encode("utf-8"), admin.encode("utf-8")):
            if db.scalar(select(func.count()).select_from(Operator)) == 0:
                return {"username": "admin-token", "role": "admin"}
            raise HTTPException(401, "Đăng nhập bằng tài khoản cá nhân; ADMIN_TOKEN chỉ dùng khởi tạo một lần")
        claims = _session_identity(supplied, admin)
        operator = db.get(Operator, claims["sub"]) if claims else None
        if not operator or operator.role != claims.get("role"):
            raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")
        return {"username": operator.username, "role": operator.role}

    def require_gateway(x_drill_key: str = Header(default="")):
        if not hmac.compare_digest(x_drill_key.encode("utf-8"), gateway_key.encode("utf-8")):
            raise HTTPException(401, "Drill key không hợp lệ")

    def require_app_user(authorization: str = Header(default=""), db=Depends(session)):
        supplied = authorization[7:] if authorization.startswith("Bearer ") else ""
        claims = _session_identity(supplied, admin)
        if not claims or claims.get("role") != "app_user":
            raise HTTPException(401, "Phiên ứng dụng không hợp lệ hoặc đã hết hạn")
        user = db.get(AppUser, claims.get("sub"))
        if not user:
            raise HTTPException(401, "Tài khoản ứng dụng không còn tồn tại")
        return user

    def view(row):
        return {
            "message_id": row.message_id, "incident_id": row.incident_id,
            "body": row.body, "effective_priority": row.priority, "status": row.status, "assigned_team": row.assigned_team,
            "version": row.version, "received_at_ms": row.received_at_ms, "ai": row.ai,
        }

    def receipt(row, duplicate):
        return {"message_id": row.message_id, "status": "SERVER_RECEIVED", "duplicate": duplicate,
                "received_at_ms": row.received_at_ms, "scope": "core-text-only", "signed": False}

    @app.get("/api/health")
    def health(db=Depends(session)):
        db.execute(select(1))
        return {"status": "ok", "version": "0.2.0", "mode": "DRILL_ONLY"}

    @app.post("/api/v1/auth/bootstrap", status_code=201)
    def bootstrap_operator(data: Credentials, authorization: str = Header(default=""), db=Depends(session)):
        if not hmac.compare_digest(authorization.encode("utf-8"), ("Bearer " + admin).encode("utf-8")):
            raise HTTPException(401, "Cần ADMIN_TOKEN để khởi tạo tài khoản quản trị")
        if db.scalar(select(func.count()).select_from(Operator)):
            raise HTTPException(409, "Tài khoản đã được khởi tạo; liên hệ quản trị viên")
        username = data.username.lower()
        db.add(Operator(username=username, password_hash=_password_hash(data.password), role="admin", created_at_ms=int(time.time() * 1000)))
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Tài khoản đã được khởi tạo; liên hệ quản trị viên") from exc
        token, expires = _issue_session(username, "admin", admin)
        return {"access_token": token, "token_type": "bearer", "expires_at": expires, "username": username, "role": "admin"}

    @app.post("/api/v1/auth/login")
    def login(data: Credentials, db=Depends(session)):
        username = data.username.lower()
        operator = db.get(Operator, username)
        # Do a password derivation for unknown accounts too, reducing username timing leaks.
        encoded = operator.password_hash if operator else _DUMMY_PASSWORD_HASH
        valid = _password_matches(data.password, encoded)
        if not operator or not valid:
            raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")
        token, expires = _issue_session(username, operator.role, admin)
        return {"access_token": token, "token_type": "bearer", "expires_at": expires, "username": username, "role": operator.role}

    @app.post("/api/v1/auth/app/register", status_code=201)
    def register_app_user(data: Credentials, db=Depends(session)):
        username = data.username.lower()
        if db.scalar(select(func.count()).select_from(AppUser).where(AppUser.username == username)):
            raise HTTPException(409, "Tên đăng nhập đã được sử dụng")
        user = AppUser(user_id=str(uuid4()), username=username,
                       password_hash=_password_hash(data.password), created_at_ms=int(time.time() * 1000))
        db.add(user)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Tên đăng nhập đã được sử dụng") from exc
        token, expires = _issue_session(user.user_id, "app_user", admin)
        return {"access_token": token, "token_type": "bearer", "expires_at": expires,
                "user_id": user.user_id, "username": user.username, "role": "app_user"}

    @app.post("/api/v1/auth/app/login")
    def login_app_user(data: Credentials, db=Depends(session)):
        username = data.username.lower()
        user = db.scalar(select(AppUser).where(AppUser.username == username))
        encoded = user.password_hash if user else _DUMMY_PASSWORD_HASH
        if not user or not _password_matches(data.password, encoded):
            raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng")
        token, expires = _issue_session(user.user_id, "app_user", admin)
        return {"access_token": token, "token_type": "bearer", "expires_at": expires,
                "user_id": user.user_id, "username": user.username, "role": "app_user"}

    @app.get("/api/v1/auth/app/me")
    def app_me(user=Depends(require_app_user)):
        return {"user_id": user.user_id, "username": user.username, "created_at_ms": user.created_at_ms}

    @app.get("/api/v1/auth/app/requests")
    def app_requests(
        limit: int = Query(50, ge=1, le=100),
        offset: int = Query(0, ge=0),
        user=Depends(require_app_user),
        db=Depends(session),
    ):
        owned = Incident.body["sender_account_id"].as_string() == user.user_id
        total = db.scalar(select(func.count()).select_from(Incident).where(owned)) or 0
        rows = db.scalars(select(Incident).where(owned)
                          .order_by(Incident.received_at_ms.desc(), Incident.message_id)
                          .offset(offset).limit(limit)).all()
        return {"items": [{
            "message_id": row.message_id,
            "status": row.status,
            "assigned_team": row.assigned_team,
            "priority": row.priority,
            "location_text": row.body.get("location_text", ""),
            "text": row.body.get("text", ""),
            "created_at_ms": row.created_at_ms,
            "received_at_ms": row.received_at_ms,
        } for row in rows], "total": total}

    @app.post("/api/v1/auth/app/device", status_code=201)
    def link_app_device(data: DeviceLink, user=Depends(require_app_user), db=Depends(session)):
        key = db.get(AppDeviceKey, (user.user_id, data.key_id))
        if key:
            return {"linked": True, "duplicate": True}
        db.add(AppDeviceKey(user_id=user.user_id, key_id=data.key_id, created_at_ms=int(time.time() * 1000)))
        db.commit()
        return {"linked": True, "duplicate": False}

    @app.post("/api/v1/auth/operators", status_code=201)
    def create_operator(data: OperatorCreate, actor=Depends(require_admin), db=Depends(session)):
        if actor["role"] != "admin":
            raise HTTPException(403, "Chỉ quản trị viên được tạo tài khoản")
        username = data.username.lower()
        if db.get(Operator, username):
            raise HTTPException(409, "Tên đăng nhập đã tồn tại")
        db.add(Operator(username=username, password_hash=_password_hash(data.password), role=data.role, created_at_ms=int(time.time() * 1000)))
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Tên đăng nhập đã tồn tại") from exc
        return {"username": username, "role": data.role}

    @app.post("/api/v1/sos", dependencies=[Depends(require_gateway)])
    def ingest(envelope: Envelope, db=Depends(session)):
        try:
            body = verify_envelope(envelope, check_expiry=False)
        except Exception as exc:
            raise HTTPException(422, "Envelope/chữ ký không hợp lệ") from exc
        if body.sender_account_id and not db.get(AppDeviceKey, (body.sender_account_id, body.origin_key_id)):
            raise HTTPException(422, "Tài khoản gửi chưa liên kết với khóa thiết bị này")
        existing = db.get(Incident, envelope.message_id)
        if existing:
            return receipt(existing, True)  # retry accepted even after original expiry
        now = int(time.time() * 1000)
        if body.expires_at_ms <= now:
            raise HTTPException(410, "SOS đã hết thời hạn chuyển tiếp")
        if db.bind.dialect.name == "postgresql":
            # Serialize count+insert for one signing key across API workers.
            lock_id = int(body.origin_key_id[:15], 16)
            db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_id})
            existing = db.get(Incident, envelope.message_id)
            if existing:
                return receipt(existing, True)
        # Database-backed origin quota; signature identity is not verified human identity.
        recent = db.scalar(select(func.count()).select_from(Incident).where(
            Incident.received_at_ms >= now - 3600000,
            Incident.body["origin_key_id"].as_string() == body.origin_key_id))
        if recent >= 30:
            raise HTTPException(429, "Vượt giới hạn 30 SOS mới mỗi giờ cho một khóa thiết bị")
        row = Incident(message_id=envelope.message_id, incident_id=body.incident_id,
                       body=body.model_dump(), envelope=envelope.model_dump(), priority=body.priority,
                       created_at_ms=body.created_at_ms, received_at_ms=now, ai=suggest(body))
        db.add(row)
        db.add(AuditEvent(message_id=envelope.message_id, event="RECEIVED", details="drill gateway", at_ms=now))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = db.get(Incident, envelope.message_id)
            if existing:
                return receipt(existing, True)
            raise HTTPException(409, "Incident ID đã tồn tại; v0.2 chỉ hỗ trợ SOS_CREATED")
        return JSONResponse(receipt(row, False), status_code=201)

    @app.get("/api/v1/sos", dependencies=[Depends(require_admin)])
    def list_sos(
        limit: int = Query(200, ge=1, le=500),
        offset: int = Query(0, ge=0),
        q: str = Query("", max_length=120),
        status: Literal["NEW", "VERIFIED", "ASSIGNED", "RESOLVED"] | None = None,
        db=Depends(session),
    ):
        filters = []
        if status:
            filters.append(Incident.status == status)
        term = q.strip()
        if term:
            # Escape LIKE metacharacters so a search for '%' or '_' is literal.
            escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            filters.append(
                Incident.body["text"].as_string().ilike(pattern, escape="\\")
                | Incident.body["location_text"].as_string().ilike(pattern, escape="\\")
            )
        query = select(Incident).where(*filters)
        rows = db.scalars(query.order_by(Incident.priority, Incident.received_at_ms.desc(), Incident.message_id).offset(offset).limit(limit)).all()
        total = db.scalar(select(func.count()).select_from(Incident).where(*filters))
        return {"items": [view(row) for row in rows], "total": total}

    @app.patch("/api/v1/sos/{message_id}", dependencies=[Depends(require_admin)])
    def change_status(message_id: str, data: StatusUpdate, actor=Depends(require_admin), db=Depends(session)):
        row = db.get(Incident, message_id)
        if not row:
            raise HTTPException(404, "Không tìm thấy SOS")
        allowed = {"NEW": {"VERIFIED"}, "VERIFIED": {"ASSIGNED"}, "ASSIGNED": {"RESOLVED"}, "RESOLVED": set()}
        if row.version != data.version:
            raise HTTPException(409, "Dữ liệu đã thay đổi; tải lại trước khi sửa")
        if data.status not in allowed[row.status]:
            raise HTTPException(422, "Chuyển trạng thái không hợp lệ")
        team = (data.assigned_team or "").strip() or row.assigned_team
        if data.status == "ASSIGNED" and not team:
            raise HTTPException(422, "Cần nhập đội được phân công")
        result = db.execute(update(Incident).where(Incident.message_id == message_id, Incident.version == data.version)
                            .values(status=data.status, assigned_team=team, version=data.version + 1)
                            .execution_options(synchronize_session=False))
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(409, "Xung đột cập nhật")
        db.add(AuditEvent(message_id=message_id, event=data.status,
                         details=json.dumps({"team": team, "actor": actor["username"]}), at_ms=int(time.time() * 1000)))
        db.commit()
        db.expire_all()
        return view(db.get(Incident, message_id))

    @app.get("/api/v1/sos/{message_id}/events", dependencies=[Depends(require_admin)])
    def events(message_id: str, db=Depends(session)):
        rows = db.scalars(select(AuditEvent).where(AuditEvent.message_id == message_id).order_by(AuditEvent.id)).all()
        return [{"event": r.event, "details": r.details, "at_ms": r.at_ms} for r in rows]

    from .research_api import build_router
    app.include_router(build_router(session, require_admin, view))
    return app
