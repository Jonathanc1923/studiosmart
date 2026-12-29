"""Servidor web FastAPI de StudioSmart (Clientes + Administración + Pool Multi-Clave)."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Annotated, Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from database import (
    AccountDisabledError,
    InsufficientCreditsError,
    MAX_CREDITS,
    QUALITY_TIERS,
    SESSION_TTL_HOURS,
    admin_adjust_credits,
    admin_delete_user,
    admin_set_user_active,
    admin_set_user_trial,
    admin_update_user_password,
    authenticate_user,
    clear_resolved_error_reports,
    create_session,
    create_trial_user,
    create_user,
    delete_generation_record,
    delete_session,
    get_admin_stats,
    get_generation_by_id,
    get_public_contact_settings,
    get_session_user,
    get_user_by_id,
    init_db,
    is_valid_admin_session,
    list_all_users,
    list_error_reports,
    list_user_generations,
    list_user_ledger,
    log_error_report,
    record_generation,
    refund_credits_atomic,
    reserve_credits_atomic,
    resolve_error_report,
    set_setting,
    verify_admin_password,
)
from key_pool import CodedGenerationError, ERROR_CODES
from replicate_service import (
    ALLOWED_ASPECT_RATIOS,
    PHOTOS_DIR,
    build_watermarked_preview,
    delete_photo_file,
    generate_collage_session,
    key_pool,
    preprocess_selfie,
)
from themes import CATEGORIES, DEFAULT_THEME_ID, THEMES_BY_ID, get_public_themes

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

load_dotenv(BASE_DIR / ".env")
init_db()
key_pool.sync_keys()

logger = logging.getLogger("studiosmart")

USER_COOKIE_NAME = "ss_user_session"
ADMIN_COOKIE_NAME = "ss_admin_session"
COOKIE_MAX_AGE = SESSION_TTL_HOURS * 3600

MAX_SELFIE_FILES = 7
MAX_SELFIE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# Protección contra fuerza bruta en login (máx. 10 intentos fallidos cada 5 min por IP)
_FAILED_LOGINS: dict[str, deque[float]] = defaultdict(deque)
RATE_WINDOW_SECS = 300
RATE_MAX_ATTEMPTS = 10

app = FastAPI(
    title="StudioSmart",
    description="Estudio fotográfico digital de sesiones familiares.",
    version="2.2.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

# Solo recursos públicos estáticos (CSS, JS, logo, miniaturas de estilos).
# Las fotos privadas de los clientes NUNCA se montan públicamente.
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.middleware("http")
async def cache_control_middleware(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ("/", "/admin") or path.endswith((".js", ".css")):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"


def _is_https_request(request: Request) -> bool:
    if os.getenv("COOKIE_SECURE", "").strip().lower() in ("1", "true", "yes"):
        return True
    proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return proto == "https" or request.url.scheme == "https"


def _check_rate_limit(scope: str, ip: str) -> None:
    key = f"{scope}:{ip}"
    now = time.monotonic()
    q = _FAILED_LOGINS[key]
    while q and now - q[0] > RATE_WINDOW_SECS:
        q.popleft()
    if len(q) >= RATE_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos fallidos. Espera unos minutos antes de intentar nuevamente.",
        )


def _record_failed_login(scope: str, ip: str) -> None:
    _FAILED_LOGINS[f"{scope}:{ip}"].append(time.monotonic())


def _clear_failed_logins(scope: str, ip: str) -> None:
    _FAILED_LOGINS.pop(f"{scope}:{ip}", None)


def _set_auth_cookie(request: Request, response: Response, name: str, token: str) -> None:
    response.set_cookie(
        key=name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=_is_https_request(request),
        max_age=COOKIE_MAX_AGE,
        path="/",
    )


def _clear_auth_cookie(response: Response, name: str) -> None:
    response.delete_cookie(key=name, path="/")


def _coded_error_response(
    *,
    code: str,
    http_status: int,
    technical_detail: str,
    user: dict[str, Any] | None = None,
    theme_id: str = "",
    quality_tier: str = "",
    key_label: str = "",
    custom_client_msg: str | None = None,
) -> JSONResponse:
    """Registra el detalle técnico para el administrador y devuelve SOLO mensaje con código al cliente."""
    base_msg = custom_client_msg or ERROR_CODES.get(code, ERROR_CODES["ERR-GEN-05"])
    client_msg = base_msg if code in base_msg else f"{base_msg} (Código: {code})"
    try:
        log_error_report(
            code=code,
            technical_detail=technical_detail,
            client_message=client_msg,
            user_id=user["id"] if user else None,
            username=user["username"] if user else "",
            theme_id=theme_id,
            quality_tier=quality_tier,
            key_label=key_label,
        )
    except Exception:
        logger.exception("No se pudo guardar el reporte de error %s", code)

    return JSONResponse(
        status_code=http_status,
        content={"detail": client_msg, "error_code": code},
    )


def _serialize_photo(record: dict[str, Any], *, is_admin: bool = False) -> dict[str, Any]:
    tier_info = QUALITY_TIERS.get(record["quality_tier"], QUALITY_TIERS["normal"])
    watermarked = bool(record.get("is_watermarked", 0))
    allow_download = is_admin or not watermarked
    return {
        "id": record["id"],
        "theme_id": record["theme_id"],
        "theme_name": record["theme_name"],
        "quality_tier": record["quality_tier"],
        "quality_label": tier_info["label"],
        "credits_spent": record["credits_spent"],
        "aspect_ratio": record["aspect_ratio"],
        "selfie_count": record["selfie_count"],
        "width": record["width"],
        "height": record["height"],
        "size_kb": record["size_kb"],
        "is_watermarked": watermarked,
        "downloadable": allow_download,
        "created_at": record["created_at"],
        "image_url": f"/api/photos/{record['id']}/file",
        "download_url": f"/api/photos/{record['id']}/download" if allow_download else None,
    }


# ---------------------------------------------------------------------------
# Dependencias de autenticación (estrictamente del lado del servidor)
# ---------------------------------------------------------------------------

def require_user(request: Request) -> dict[str, Any]:
    token = request.cookies.get(USER_COOKIE_NAME)
    user = get_session_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Debes iniciar sesión para continuar.")
    return user


def require_admin(request: Request) -> bool:
    token = request.cookies.get(ADMIN_COOKIE_NAME)
    if not is_valid_admin_session(token):
        raise HTTPException(status_code=401, detail="Acceso restringido a administradores.")
    return True


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------

class UserLoginBody(BaseModel):
    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1, max_length=128)


class AdminLoginBody(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


class AdminCreateUserBody(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    full_name: str = Field("", max_length=120)
    password: str = Field(..., min_length=4, max_length=128)
    credits: int = Field(10, ge=0, le=MAX_CREDITS)
    is_active: bool = True


class AdminCreateTrialBody(BaseModel):
    full_name: str = Field("", max_length=120)


class AdminTrialStatusBody(BaseModel):
    is_trial: bool


class AdminAccessBody(BaseModel):
    is_active: bool


class AdminCreditsBody(BaseModel):
    delta: int | None = Field(None, ge=-MAX_CREDITS, le=MAX_CREDITS)
    set_to: int | None = Field(None, ge=0, le=MAX_CREDITS)
    reason: str = Field("Ajuste manual de administrador", max_length=200)


class AdminPasswordBody(BaseModel):
    password: str = Field(..., min_length=4, max_length=128)


class AdminSettingsBody(BaseModel):
    whatsapp_number: str = Field("", max_length=40)
    whatsapp_message: str = Field("", max_length=400)
    provider_api_keys: str | None = Field(None, max_length=20000)


class AdminErrorResolveBody(BaseModel):
    resolved: bool = True


# ---------------------------------------------------------------------------
# Páginas HTML y Health Check para Render
# ---------------------------------------------------------------------------

@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/favicon.ico")
async def favicon() -> FileResponse:
    return FileResponse(STATIC_DIR / "assets" / "favicon.ico", media_type="image/x-icon")


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/admin")
async def serve_admin() -> FileResponse:
    return FileResponse(STATIC_DIR / "admin.html")


# ---------------------------------------------------------------------------
# Información pública (sin ningún dato técnico)
# ---------------------------------------------------------------------------

@app.get("/api/public/info")
async def get_public_info() -> dict[str, Any]:
    return {
        "brand": "StudioSmart",
        "max_credits": MAX_CREDITS,
        "max_selfies": MAX_SELFIE_FILES,
        "default_theme_id": DEFAULT_THEME_ID,
        "categories": CATEGORIES,
        "themes": get_public_themes(),
        "quality_tiers": [
            {
                "id": k,
                "label": v["label"],
                "cost": v["cost"],
                "description": v["description"],
            }
            for k, v in QUALITY_TIERS.items()
        ],
        "aspect_ratios": [
            {"id": "3:2", "label": "Horizontal"},
            {"id": "2:3", "label": "Vertical"},
            {"id": "1:1", "label": "Cuadrada"},
        ],
        "contact": get_public_contact_settings(),
    }


# ---------------------------------------------------------------------------
# Autenticación de Clientes
# ---------------------------------------------------------------------------

@app.post("/api/auth/login")
async def user_login(body: UserLoginBody, request: Request, response: Response) -> dict[str, Any]:
    ip = _client_ip(request)
    _check_rate_limit("user", ip)

    try:
        user = authenticate_user(body.username, body.password)
    except AccountDisabledError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    if not user:
        _record_failed_login("user", ip)
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos.")

    _clear_failed_logins("user", ip)
    token = create_session("user", user_id=user["id"])
    _set_auth_cookie(request, response, USER_COOKIE_NAME, token)
    return {
        "authenticated": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "credits": user["credits"],
            "max_credits": MAX_CREDITS,
            "is_trial": bool(user.get("is_trial", False)),
        },
    }


@app.post("/api/auth/logout")
async def user_logout(request: Request, response: Response) -> dict[str, bool]:
    delete_session(request.cookies.get(USER_COOKIE_NAME))
    _clear_auth_cookie(response, USER_COOKIE_NAME)
    return {"ok": True}


@app.get("/api/auth/me")
async def user_me(request: Request) -> dict[str, Any]:
    user = get_session_user(request.cookies.get(USER_COOKIE_NAME))
    if not user:
        return {"authenticated": False, "user": None}
    return {
        "authenticated": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "credits": user["credits"],
            "max_credits": MAX_CREDITS,
            "is_trial": bool(user.get("is_trial", False)),
        },
    }


# ---------------------------------------------------------------------------
# Estudio del Cliente: Generación y Mis Fotos
# ---------------------------------------------------------------------------

@app.get("/api/my/photos")
async def get_my_photos(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    rows = list_user_generations(user["id"])
    return {
        "credits": user["credits"],
        "max_credits": MAX_CREDITS,
        "photos": [_serialize_photo(r) for r in rows],
    }


@app.post("/api/generate")
async def create_session_portrait(
    files: Annotated[list[UploadFile], File(description="Selfies de los integrantes")],
    theme_id: Annotated[str, Form()] = DEFAULT_THEME_ID,
    quality_tier: Annotated[str, Form()] = "normal",
    aspect_ratio: Annotated[str, Form()] = "3:2",
    user: dict[str, Any] = Depends(require_user),
):
    # 1. Validar calidad exclusivamente contra la tabla del servidor (anti-manipulación)
    tier_key = (quality_tier or "").strip().lower()
    if tier_key not in QUALITY_TIERS:
        return _coded_error_response(
            code="ERR-IMG-02",
            http_status=400,
            technical_detail=f"Nivel de calidad manipulado o inválido: '{quality_tier}'",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
            custom_client_msg="Selección de calidad no válida.",
        )
    tier = QUALITY_TIERS[tier_key]
    cost = int(tier["cost"])
    internal_quality = str(tier["internal_quality"])

    # 1b. Bloqueo estricto del servidor para Muestra Gratis: SOLO Calidad Normal
    if user.get("is_trial") and tier_key != "normal":
        return _coded_error_response(
            code="ERR-CRED-01",
            http_status=403,
            technical_detail=f"Intento de usar calidad '{tier_key}' en cuenta de muestra gratis (@{user['username']}).",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
            custom_client_msg="Tu muestra gratis incluye 1 sesión familiar en Calidad Normal.",
        )

    # 2. Validar temática
    if theme_id not in THEMES_BY_ID:
        return _coded_error_response(
            code="ERR-IMG-02",
            http_status=400,
            technical_detail=f"Temática inválida recibida: '{theme_id}'",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
            custom_client_msg="La temática seleccionada no es válida.",
        )

    # 3. Validar proporción
    if aspect_ratio not in ALLOWED_ASPECT_RATIOS:
        aspect_ratio = "3:2"

    # 4. Validar fotografías subidas
    if not files:
        return _coded_error_response(
            code="ERR-IMG-02",
            http_status=400,
            technical_detail="Solicitud sin archivos de entrada.",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
        )
    if len(files) > MAX_SELFIE_FILES:
        return _coded_error_response(
            code="ERR-IMG-02",
            http_status=400,
            technical_detail=f"Exceso de archivos subidos ({len(files)} > {MAX_SELFIE_FILES}).",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
            custom_client_msg=f"Puedes subir hasta {MAX_SELFIE_FILES} fotografías por sesión.",
        )

    loaded_selfies: list[tuple[str, bytes]] = []
    for upload in files:
        fname = upload.filename or "foto.jpg"
        ext = Path(fname).suffix.lower()
        ctype = (upload.content_type or "").lower()
        if not ctype.startswith("image/") and ext not in ALLOWED_IMAGE_EXTS:
            return _coded_error_response(
                code="ERR-IMG-02",
                http_status=400,
                technical_detail=f"Archivo no válido: '{fname}' (content_type={ctype}).",
                user=user,
                theme_id=theme_id,
                quality_tier=tier_key,
            )
        raw = await upload.read()
        if not raw:
            continue
        if len(raw) > MAX_SELFIE_SIZE_BYTES:
            return _coded_error_response(
                code="ERR-IMG-02",
                http_status=400,
                technical_detail=f"Archivo excede 15 MB: '{fname}' ({len(raw)} bytes).",
                user=user,
                theme_id=theme_id,
                quality_tier=tier_key,
                custom_client_msg="Una de las fotografías supera el límite de 15 MB.",
            )
        try:
            await asyncio.to_thread(preprocess_selfie, raw)
        except Exception as exc:
            return _coded_error_response(
                code="ERR-IMG-02",
                http_status=400,
                technical_detail=f"Imagen corrupta o ilegible '{fname}': {exc}",
                user=user,
                theme_id=theme_id,
                quality_tier=tier_key,
            )
        loaded_selfies.append((fname, raw))

    if not loaded_selfies:
        return _coded_error_response(
            code="ERR-IMG-02",
            http_status=400,
            technical_detail="Todas las imágenes subidas estaban vacías.",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
        )

    theme_name = THEMES_BY_ID[theme_id]["name"]

    # 5. Descuento ATÓMICO de créditos ANTES de generar (previene doble gasto concurrente)
    try:
        remaining_credits = reserve_credits_atomic(
            user["id"],
            cost,
            f"Sesión '{theme_name}' ({tier['label']}, {len(loaded_selfies)} integrantes)",
        )
    except AccountDisabledError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except InsufficientCreditsError as exc:
        return _coded_error_response(
            code="ERR-CRED-01",
            http_status=402,
            technical_detail=str(exc),
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
        )

    # Callback para registrar en el panel de admin incidentes intermedios de claves (ej. failover por falta de créditos)
    def _on_key_incident(code: str, key_label: str, detail: str) -> None:
        try:
            log_error_report(
                code=code,
                technical_detail=detail,
                client_message=f"Failover automático activado ({code})",
                user_id=user["id"],
                username=user["username"],
                theme_id=theme_id,
                quality_tier=tier_key,
                key_label=key_label,
            )
        except Exception:
            logger.exception("Error registrando incidente de clave")

    # 6. Ejecutar creación usando el pool multi-clave; si falla, reembolsar automáticamente
    try:
        gen = await asyncio.to_thread(
            generate_collage_session,
            selfies=loaded_selfies,
            theme_id=theme_id,
            internal_quality=internal_quality,
            aspect_ratio=aspect_ratio,
            on_key_incident=_on_key_incident,
        )
    except CodedGenerationError as cge:
        logger.warning("CodedGenerationError %s para user_id=%s: %s", cge.code, user["id"], cge.technical_detail)
        refund_credits_atomic(
            user["id"],
            cost,
            f"Reembolso automático ({cge.code}) en sesión '{theme_name}'",
        )
        return _coded_error_response(
            code=cge.code,
            http_status=cge.http_status,
            technical_detail=cge.technical_detail,
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
            key_label=cge.key_label,
        )
    except Exception as exc:
        logger.exception("Error inesperado generando sesión para user_id=%s: %s", user["id"], exc)
        refund_credits_atomic(
            user["id"],
            cost,
            f"Reembolso automático (ERR-GEN-05) en sesión '{theme_name}'",
        )
        return _coded_error_response(
            code="ERR-GEN-05",
            http_status=503,
            technical_detail=f"{exc.__class__.__name__}: {exc}",
            user=user,
            theme_id=theme_id,
            quality_tier=tier_key,
        )

    # 7. Registrar en base de datos persistente (si es cuenta de muestra gratis, queda marcada con marca de agua y no descargable)
    is_trial_photo = bool(user.get("is_trial", False))
    if is_trial_photo:
        await asyncio.to_thread(
            build_watermarked_preview,
            PHOTOS_DIR / Path(gen["filename"]).name,
        )

    saved = record_generation(
        generation_id=gen["generation_id"],
        user_id=user["id"],
        theme_id=gen["theme_id"],
        theme_name=gen["theme_name"],
        quality_tier=tier_key,
        credits_spent=cost,
        aspect_ratio=gen["aspect_ratio"],
        selfie_count=gen["selfie_count"],
        filename=gen["filename"],
        width=gen["width"],
        height=gen["height"],
        size_kb=gen["size_kb"],
        elapsed_seconds=gen["elapsed_seconds"],
        is_watermarked=is_trial_photo,
    )

    return {
        "photo": _serialize_photo(saved),
        "credits": remaining_credits,
        "max_credits": MAX_CREDITS,
    }


# ---------------------------------------------------------------------------
# Acceso privado y autenticado a las fotografías creadas
# ---------------------------------------------------------------------------

def _authorize_photo_access(photo_id: str, request: Request) -> tuple[dict[str, Any], bool]:
    record = get_generation_by_id(photo_id)
    if not record:
        raise HTTPException(status_code=404, detail="Fotografía no encontrada.")

    if is_valid_admin_session(request.cookies.get(ADMIN_COOKIE_NAME)):
        return record, True

    user = get_session_user(request.cookies.get(USER_COOKIE_NAME))
    if not user:
        raise HTTPException(status_code=401, detail="Inicia sesión para ver esta fotografía.")
    if int(record["user_id"]) != int(user["id"]):
        raise HTTPException(status_code=403, detail="No tienes permiso para ver esta fotografía.")
    return record, False


@app.get("/api/photos/{photo_id}/file")
async def get_photo_file(photo_id: str, request: Request) -> FileResponse:
    record, is_admin = _authorize_photo_access(photo_id, request)
    file_path = PHOTOS_DIR / Path(record["filename"]).name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Archivo de fotografía no disponible.")

    if not is_admin and bool(record.get("is_watermarked", 0)):
        wm_path = await asyncio.to_thread(build_watermarked_preview, file_path)
        return FileResponse(
            wm_path,
            media_type="image/jpeg",
            headers={
                "Content-Disposition": "inline",
                "Cache-Control": "private, no-store",
            },
        )

    return FileResponse(file_path, media_type="image/png")


@app.get("/api/photos/{photo_id}/download")
async def download_photo_file(photo_id: str, request: Request) -> FileResponse:
    record, is_admin = _authorize_photo_access(photo_id, request)
    if not is_admin and bool(record.get("is_watermarked", 0)):
        raise HTTPException(
            status_code=403,
            detail="Las fotografías de muestra gratis no son descargables. Escríbenos por WhatsApp para adquirir el paquete completo.",
        )

    file_path = PHOTOS_DIR / Path(record["filename"]).name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Archivo de fotografía no disponible.")
    clean_theme = "".join(c if c.isalnum() else "_" for c in record["theme_id"]).strip("_")
    download_name = f"StudioSmart_{clean_theme}_{record['id']}.png"
    return FileResponse(
        file_path,
        media_type="image/png",
        filename=download_name,
    )


# ---------------------------------------------------------------------------
# Panel de Administración (/admin — acceso exclusivo por barra de URL)
# ---------------------------------------------------------------------------

@app.post("/api/admin/login")
async def admin_login(body: AdminLoginBody, request: Request, response: Response) -> dict[str, bool]:
    ip = _client_ip(request)
    _check_rate_limit("admin", ip)

    if not verify_admin_password(body.password):
        _record_failed_login("admin", ip)
        raise HTTPException(status_code=401, detail="Contraseña de administrador incorrecta.")

    _clear_failed_logins("admin", ip)
    token = create_session("admin", user_id=None)
    _set_auth_cookie(request, response, ADMIN_COOKIE_NAME, token)
    return {"authenticated": True}


@app.post("/api/admin/logout")
async def admin_logout(request: Request, response: Response) -> dict[str, bool]:
    delete_session(request.cookies.get(ADMIN_COOKIE_NAME))
    _clear_auth_cookie(response, ADMIN_COOKIE_NAME)
    return {"ok": True}


@app.get("/api/admin/me")
async def admin_me(request: Request) -> dict[str, bool]:
    return {"authenticated": is_valid_admin_session(request.cookies.get(ADMIN_COOKIE_NAME))}


@app.get("/api/admin/dashboard")
async def admin_dashboard(_: bool = Depends(require_admin)) -> dict[str, Any]:
    pool_status = key_pool.get_status()
    return {
        "stats": get_admin_stats(),
        "max_credits": MAX_CREDITS,
        "users": list_all_users(),
        "contact": get_public_contact_settings(),
        "key_pool": pool_status,
        "error_reports": list_error_reports(limit=100),
    }


@app.post("/api/admin/keys/reset")
async def admin_reset_keys(_: bool = Depends(require_admin)) -> dict[str, Any]:
    reactivated = key_pool.reset_key_states()
    return {"reactivated": reactivated, "key_pool": key_pool.get_status()}


@app.patch("/api/admin/errors/{report_id}")
async def admin_resolve_error(
    report_id: int,
    body: AdminErrorResolveBody,
    _: bool = Depends(require_admin),
) -> dict[str, bool]:
    ok = resolve_error_report(report_id, resolved=body.resolved)
    if not ok:
        raise HTTPException(status_code=404, detail="Reporte no encontrado.")
    return {"ok": True}


@app.delete("/api/admin/errors/resolved")
async def admin_clear_resolved_errors(_: bool = Depends(require_admin)) -> dict[str, int]:
    deleted = clear_resolved_error_reports()
    return {"deleted": deleted}


@app.post("/api/admin/users")
async def admin_create_user_route(
    body: AdminCreateUserBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    try:
        created = create_user(
            username=body.username,
            password=body.password,
            full_name=body.full_name,
            initial_credits=body.credits,
            is_active=body.is_active,
        )
        return {"user": created}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/admin/users/trial")
async def admin_create_trial_route(
    body: AdminCreateTrialBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    try:
        created, easy_code = create_trial_user(full_name=body.full_name)
        return {
            "user": created,
            "username": created["username"],
            "code": easy_code,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/api/admin/users/{user_id}/trial")
async def admin_toggle_trial(
    user_id: int,
    body: AdminTrialStatusBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    try:
        updated = admin_set_user_trial(user_id, body.is_trial)
        return {"user": updated}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.patch("/api/admin/users/{user_id}/access")
async def admin_toggle_access(
    user_id: int,
    body: AdminAccessBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    try:
        updated = admin_set_user_active(user_id, body.is_active)
        return {"user": updated}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.patch("/api/admin/users/{user_id}/credits")
async def admin_update_credits(
    user_id: int,
    body: AdminCreditsBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    try:
        updated = admin_adjust_credits(
            user_id,
            delta=body.delta,
            set_to=body.set_to,
            reason=body.reason or "Ajuste de administrador",
        )
        return {"user": updated}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.patch("/api/admin/users/{user_id}/password")
async def admin_reset_password(
    user_id: int,
    body: AdminPasswordBody,
    _: bool = Depends(require_admin),
) -> dict[str, bool]:
    try:
        admin_update_user_password(user_id, body.password)
        return {"ok": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/admin/users/{user_id}")
async def admin_remove_user(
    user_id: int,
    _: bool = Depends(require_admin),
) -> dict[str, bool]:
    try:
        filenames = admin_delete_user(user_id)
        for fname in filenames:
            delete_photo_file(fname)
        return {"deleted": True}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/admin/users/{user_id}/photos")
async def admin_get_user_photos(
    user_id: int,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    rows = list_user_generations(user_id)
    return {
        "user": user,
        "photos": [_serialize_photo(r, is_admin=True) for r in rows],
    }


@app.get("/api/admin/users/{user_id}/ledger")
async def admin_get_user_ledger(
    user_id: int,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    return {
        "user": user,
        "ledger": list_user_ledger(user_id),
    }


@app.delete("/api/admin/photos/{photo_id}")
async def admin_delete_photo(
    photo_id: str,
    _: bool = Depends(require_admin),
) -> dict[str, bool]:
    filename = delete_generation_record(photo_id)
    if not filename:
        raise HTTPException(status_code=404, detail="Fotografía no encontrada.")
    delete_photo_file(filename)
    return {"deleted": True}


@app.put("/api/admin/settings")
async def admin_save_settings(
    body: AdminSettingsBody,
    _: bool = Depends(require_admin),
) -> dict[str, Any]:
    set_setting("whatsapp_number", body.whatsapp_number.strip())
    if body.whatsapp_message.strip():
        set_setting("whatsapp_message", body.whatsapp_message.strip())
    if body.provider_api_keys is not None and body.provider_api_keys.strip():
        set_setting("provider_api_keys", body.provider_api_keys.strip())
        key_pool.sync_keys()
    return {
        "ok": True,
        "contact": get_public_contact_settings(),
        "key_pool": key_pool.get_status(),
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port)
