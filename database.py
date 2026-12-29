"""Base de datos SQLite persistente, autenticación segura y motor anti-hack de créditos."""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

import bcrypt

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "studiosmart.db"

MAX_CREDITS = 100
SESSION_TTL_HOURS = 24 * 7  # 7 días
ADMIN_DEFAULT_PASSWORD = os.getenv("ADMIN_PASSWORD", "Dosmil123#")

# Única fuente de verdad del servidor para costos y mapeo interno
QUALITY_TIERS: dict[str, dict[str, Any]] = {
    "normal": {
        "label": "Calidad Normal",
        "cost": 1,
        "internal_quality": "low",
        "description": "Ideal para sesiones rápidas y compartir en redes",
    },
    "alta": {
        "label": "Calidad Alta",
        "cost": 5,
        "internal_quality": "medium",
        "description": "Mayor nitidez, detalle facial y acabado superior",
    },
}

DEFAULT_SETTINGS = {
    "whatsapp_number": os.getenv("WHATSAPP_NUMBER", ""),
    "whatsapp_message": "Hola StudioSmart, me quedé sin créditos y quiero adquirir más para seguir creando mis sesiones fotográficas.",
}


class CreditError(Exception):
    """Error base de créditos o acceso."""


class InsufficientCreditsError(CreditError):
    """El usuario no tiene suficientes créditos."""


class AccountDisabledError(CreditError):
    """El usuario tiene el acceso deshabilitado."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_iso(dt: datetime | None = None) -> str:
    return (dt or _utc_now()).isoformat()


def hash_password(plain: str) -> str:
    if not plain or len(plain) < 4:
        raise ValueError("La contraseña debe tener al menos 4 caracteres.")
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    if not plain or not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def normalize_username(username: str) -> str:
    return (username or "").strip().lower()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(
        str(DB_PATH),
        timeout=15.0,
        isolation_level=None,  # Control manual explícito de transacciones
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=10000;")
    return conn


@contextmanager
def db_connection() -> Iterator[sqlite3.Connection]:
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def atomic_write(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Transacción exclusiva BEGIN IMMEDIATE para evitar condiciones de carrera."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        if conn.in_transaction:
            conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


def init_db() -> None:
    """Inicializa tablas persistentes y configuración por defecto."""
    with db_connection() as conn:
        conn.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                credits INTEGER NOT NULL DEFAULT 0 CHECK (credits >= 0 AND credits <= {MAX_CREDITS}),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                is_trial INTEGER NOT NULL DEFAULT 0 CHECK (is_trial IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                role TEXT NOT NULL CHECK (role IN ('user', 'admin')),
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
            CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);

            CREATE TABLE IF NOT EXISTS generations (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                theme_id TEXT NOT NULL,
                theme_name TEXT NOT NULL,
                quality_tier TEXT NOT NULL CHECK (quality_tier IN ('normal', 'alta')),
                credits_spent INTEGER NOT NULL CHECK (credits_spent > 0),
                aspect_ratio TEXT NOT NULL,
                selfie_count INTEGER NOT NULL CHECK (selfie_count >= 1),
                filename TEXT NOT NULL,
                width INTEGER,
                height INTEGER,
                size_kb REAL,
                elapsed_seconds REAL,
                is_watermarked INTEGER NOT NULL DEFAULT 0 CHECK (is_watermarked IN (0, 1)),
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_generations_user_created
                ON generations(user_id, created_at DESC);

            CREATE TABLE IF NOT EXISTS credit_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                delta INTEGER NOT NULL,
                balance_after INTEGER NOT NULL,
                reason TEXT NOT NULL,
                generation_id TEXT,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_ledger_user_created
                ON credit_ledger(user_id, created_at DESC);

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS error_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                username TEXT NOT NULL DEFAULT '',
                theme_id TEXT NOT NULL DEFAULT '',
                quality_tier TEXT NOT NULL DEFAULT '',
                key_label TEXT NOT NULL DEFAULT '',
                client_message TEXT NOT NULL,
                technical_detail TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0 CHECK (resolved IN (0, 1)),
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_error_reports_created
                ON error_reports(resolved ASC, id DESC);
            """
        )

        with atomic_write(conn):
            # Migraciones seguras no destructivas para bases de datos existentes en Render
            user_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "is_trial" not in user_cols:
                conn.execute("ALTER TABLE users ADD COLUMN is_trial INTEGER NOT NULL DEFAULT 0")

            gen_cols = {r["name"] for r in conn.execute("PRAGMA table_info(generations)").fetchall()}
            if "is_watermarked" not in gen_cols:
                conn.execute("ALTER TABLE generations ADD COLUMN is_watermarked INTEGER NOT NULL DEFAULT 0")

            # Guardar hash de contraseña de administrador si aún no existe
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = 'admin_password_hash'"
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO app_settings (key, value) VALUES ('admin_password_hash', ?)",
                    (hash_password(ADMIN_DEFAULT_PASSWORD),),
                )

            for k, v in DEFAULT_SETTINGS.items():
                conn.execute(
                    "INSERT OR IGNORE INTO app_settings (key, value) VALUES (?, ?)",
                    (k, v),
                )


# ---------------------------------------------------------------------------
# Configuración de la aplicación (WhatsApp, contraseña admin)
# ---------------------------------------------------------------------------

def get_setting(key: str, default: str = "") -> str:
    with db_connection() as conn:
        row = conn.execute(
            "SELECT value FROM app_settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with db_connection() as conn:
        with atomic_write(conn):
            conn.execute(
                "INSERT INTO app_settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )


def get_public_contact_settings() -> dict[str, str]:
    raw_num = get_setting("whatsapp_number", "").strip()
    digits = "".join(c for c in raw_num if c.isdigit())
    message = get_setting("whatsapp_message", DEFAULT_SETTINGS["whatsapp_message"]).strip()
    return {
        "whatsapp_number": raw_num,
        "whatsapp_digits": digits,
        "whatsapp_message": message,
    }


def verify_admin_password(password: str) -> bool:
    stored_hash = get_setting("admin_password_hash", "")
    return verify_password(password, stored_hash)


# ---------------------------------------------------------------------------
# Sesiones seguras (tokens aleatorios con hash SHA-256 en SQLite)
# ---------------------------------------------------------------------------

def create_session(role: str, user_id: int | None = None) -> str:
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    now = _utc_now()
    expires = now + timedelta(hours=SESSION_TTL_HOURS)

    with db_connection() as conn:
        with atomic_write(conn):
            # Limpieza oportunista de sesiones expiradas
            conn.execute("DELETE FROM sessions WHERE expires_at < ?", (_utc_iso(now),))
            conn.execute(
                "INSERT INTO sessions (token_hash, role, user_id, created_at, expires_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (token_hash, role, user_id, _utc_iso(now), _utc_iso(expires)),
            )
    return raw_token


def delete_session(raw_token: str | None) -> None:
    if not raw_token:
        return
    token_hash = _hash_token(raw_token)
    with db_connection() as conn:
        with atomic_write(conn):
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def get_session_user(raw_token: str | None) -> dict[str, Any] | None:
    """Devuelve el usuario activo asociado al token, o None si expiró o fue revocado."""
    if not raw_token:
        return None
    token_hash = _hash_token(raw_token)
    now_iso = _utc_iso()
    with db_connection() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.username, u.full_name, u.credits, u.is_active, u.is_trial, u.created_at, u.last_login_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ? AND s.role = 'user' AND s.expires_at > ?
            """,
            (token_hash, now_iso),
        ).fetchone()
        if not row or not row["is_active"]:
            return None
        d = dict(row)
        d["is_active"] = bool(d["is_active"])
        d["is_trial"] = bool(d["is_trial"])
        return d


def is_valid_admin_session(raw_token: str | None) -> bool:
    if not raw_token:
        return False
    token_hash = _hash_token(raw_token)
    now_iso = _utc_iso()
    with db_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM sessions WHERE token_hash = ? AND role = 'admin' AND expires_at > ?",
            (token_hash, now_iso),
        ).fetchone()
        return row is not None


# ---------------------------------------------------------------------------
# Usuarios y administración
# ---------------------------------------------------------------------------

def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    norm = normalize_username(username)
    if not norm or not password:
        return None
    with db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (norm,)
        ).fetchone()
        if not row:
            return None
        if not verify_password(password, row["password_hash"]):
            return None
        if not row["is_active"]:
            raise AccountDisabledError("Tu cuenta está desactivada. Comunícate con soporte para activar tu acceso.")
        now_iso = _utc_iso()
        with atomic_write(conn):
            conn.execute(
                "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
                (now_iso, now_iso, row["id"]),
            )
        return {
            "id": row["id"],
            "username": row["username"],
            "full_name": row["full_name"],
            "credits": row["credits"],
            "is_active": bool(row["is_active"]),
            "is_trial": bool(row["is_trial"]),
            "created_at": row["created_at"],
            "last_login_at": now_iso,
        }


def create_user(
    username: str,
    password: str,
    full_name: str = "",
    initial_credits: int = 10,
    is_active: bool = True,
    is_trial: bool = False,
    ledger_reason: str = "Créditos iniciales asignados por administrador",
) -> dict[str, Any]:
    norm = normalize_username(username)
    if not norm or len(norm) < 3 or not all(c.isalnum() or c in "._-@" for c in norm):
        raise ValueError("El usuario debe tener al menos 3 caracteres válidos (letras, números, . _ - @).")
    if not (0 <= int(initial_credits) <= MAX_CREDITS):
        raise ValueError(f"Los créditos deben estar entre 0 y {MAX_CREDITS}.")

    display_name = (full_name or "").strip() or norm
    pw_hash = hash_password(password)
    now_iso = _utc_iso()
    credits_int = int(initial_credits)
    active_int = 1 if is_active else 0
    trial_int = 1 if is_trial else 0

    with db_connection() as conn:
        try:
            with atomic_write(conn):
                cur = conn.execute(
                    """
                    INSERT INTO users (username, full_name, password_hash, credits, is_active, is_trial, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (norm, display_name, pw_hash, credits_int, active_int, trial_int, now_iso, now_iso),
                )
                user_id = cur.lastrowid
                if credits_int > 0:
                    conn.execute(
                        """
                        INSERT INTO credit_ledger (user_id, delta, balance_after, reason, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (user_id, credits_int, credits_int, ledger_reason, now_iso),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"El usuario '{norm}' ya existe.") from exc

    return get_user_by_id(int(user_id))  # type: ignore[return-value]


def _clean_easy_prefix(raw_name: str) -> str:
    if not raw_name:
        return "muestra"
    normalized = unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode("ascii")
    first_word = (normalized.strip().split() or [""])[0]
    letters = "".join(c.lower() for c in first_word if c.isalpha())
    if len(letters) >= 3:
        return letters[:8]
    return "muestra"


def create_trial_user(full_name: str = "") -> tuple[dict[str, Any], str]:
    """
    Crea una cuenta de Muestra Gratis con usuario y código de 4 dígitos fáciles de escribir,
    1 solo crédito y bloqueada únicamente a Calidad Normal.
    """
    prefix = _clean_easy_prefix(full_name)
    display_name = (full_name or "").strip() or "Muestra Gratis"
    easy_code = str(secrets.randbelow(9000) + 1000)  # 1000 - 9999 (fácil de escribir en celular)

    for _ in range(30):
        suffix = secrets.randbelow(900) + 100  # 3 dígitos simples (100 - 999)
        candidate = f"{prefix}{suffix}"
        try:
            user = create_user(
                username=candidate,
                password=easy_code,
                full_name=display_name,
                initial_credits=1,
                is_active=True,
                is_trial=True,
                ledger_reason="Muestra gratis (1 fotografía en Calidad Normal)",
            )
            return user, easy_code
        except ValueError:
            continue

    raise RuntimeError("No se pudo generar un usuario de muestra disponible. Inténtalo nuevamente.")


def admin_set_user_trial(user_id: int, is_trial: bool) -> dict[str, Any]:
    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                "UPDATE users SET is_trial = ?, updated_at = ? WHERE id = ?",
                (1 if is_trial else 0, now_iso, user_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Usuario no encontrado.")
    return get_user_by_id(user_id)  # type: ignore[return-value]


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    with db_connection() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.username, u.full_name, u.credits, u.is_active, u.is_trial, u.created_at, u.updated_at, u.last_login_at,
                   (SELECT COUNT(*) FROM generations g WHERE g.user_id = u.id) AS photo_count
            FROM users u
            WHERE u.id = ?
            """,
            (user_id,),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["is_active"] = bool(d["is_active"])
        d["is_trial"] = bool(d["is_trial"])
        return d


def list_all_users() -> list[dict[str, Any]]:
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.full_name, u.credits, u.is_active, u.is_trial, u.created_at, u.updated_at, u.last_login_at,
                   (SELECT COUNT(*) FROM generations g WHERE g.user_id = u.id) AS photo_count
            FROM users u
            ORDER BY u.created_at DESC
            """
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["is_active"] = bool(d["is_active"])
            d["is_trial"] = bool(d["is_trial"])
            result.append(d)
        return result


def admin_set_user_active(user_id: int, is_active: bool) -> dict[str, Any]:
    now_iso = _utc_iso()
    active_int = 1 if is_active else 0
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?",
                (active_int, now_iso, user_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Usuario no encontrado.")
            if not is_active:
                # Revoca inmediatamente cualquier sesión activa del usuario
                conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
    return get_user_by_id(user_id)  # type: ignore[return-value]


def admin_update_user_password(user_id: int, new_password: str) -> None:
    pw_hash = hash_password(new_password)
    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (pw_hash, now_iso, user_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Usuario no encontrado.")
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))


def admin_adjust_credits(
    user_id: int,
    *,
    delta: int | None = None,
    set_to: int | None = None,
    reason: str = "Ajuste de administrador",
) -> dict[str, Any]:
    if delta is None and set_to is None:
        raise ValueError("Debes indicar delta o set_to.")

    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            row = conn.execute(
                "SELECT credits FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if not row:
                raise ValueError("Usuario no encontrado.")

            current = int(row["credits"])
            if set_to is not None:
                target = int(set_to)
            else:
                target = current + int(delta or 0)

            if target < 0 or target > MAX_CREDITS:
                raise ValueError(
                    f"El saldo de créditos debe mantenerse entre 0 y {MAX_CREDITS} (intentado: {target})."
                )

            actual_delta = target - current
            conn.execute(
                "UPDATE users SET credits = ?, updated_at = ? WHERE id = ?",
                (target, now_iso, user_id),
            )
            if actual_delta != 0:
                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, delta, balance_after, reason, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, actual_delta, target, reason, now_iso),
                )

    return get_user_by_id(user_id)  # type: ignore[return-value]


def admin_delete_user(user_id: int) -> list[str]:
    """Elimina un usuario y devuelve los nombres de archivo de sus fotos para borrar del disco."""
    with db_connection() as conn:
        with atomic_write(conn):
            rows = conn.execute(
                "SELECT filename FROM generations WHERE user_id = ?", (user_id,)
            ).fetchall()
            filenames = [r["filename"] for r in rows]
            cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            if cur.rowcount == 0:
                raise ValueError("Usuario no encontrado.")
    return filenames


# ---------------------------------------------------------------------------
# Motor atómico anti-hack de reserva / reembolso de créditos
# ---------------------------------------------------------------------------

def reserve_credits_atomic(user_id: int, cost: int, reason: str) -> int:
    """
    Descuenta créditos de forma atómica ANTES de iniciar la generación.
    Bloquea doble gasto en peticiones paralelas mediante BEGIN IMMEDIATE + CHECK constraint.
    """
    if cost <= 0:
        raise ValueError("Costo inválido.")

    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                """
                UPDATE users
                SET credits = credits - ?, updated_at = ?
                WHERE id = ? AND is_active = 1 AND credits >= ?
                """,
                (cost, now_iso, user_id, cost),
            )
            if cur.rowcount != 1:
                row = conn.execute(
                    "SELECT credits, is_active FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                if not row or not row["is_active"]:
                    raise AccountDisabledError("Tu acceso ha sido desactivado.")
                raise InsufficientCreditsError(
                    f"No tienes créditos suficientes (disponibles: {row['credits']}, necesarios: {cost})."
                )

            new_balance = int(
                conn.execute("SELECT credits FROM users WHERE id = ?", (user_id,)).fetchone()["credits"]
            )
            conn.execute(
                """
                INSERT INTO credit_ledger (user_id, delta, balance_after, reason, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, -cost, new_balance, reason, now_iso),
            )
            return new_balance


def refund_credits_atomic(
    user_id: int,
    amount: int,
    reason: str = "Reembolso automático por error en generación",
) -> int:
    if amount <= 0:
        return 0
    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            row = conn.execute(
                "SELECT credits FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if not row:
                return 0
            new_balance = min(MAX_CREDITS, int(row["credits"]) + amount)
            actual_delta = new_balance - int(row["credits"])
            conn.execute(
                "UPDATE users SET credits = ?, updated_at = ? WHERE id = ?",
                (new_balance, now_iso, user_id),
            )
            if actual_delta > 0:
                conn.execute(
                    """
                    INSERT INTO credit_ledger (user_id, delta, balance_after, reason, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, actual_delta, new_balance, reason, now_iso),
                )
            return new_balance


# ---------------------------------------------------------------------------
# Fotos generadas e historial de créditos
# ---------------------------------------------------------------------------

def record_generation(
    *,
    generation_id: str,
    user_id: int,
    theme_id: str,
    theme_name: str,
    quality_tier: str,
    credits_spent: int,
    aspect_ratio: str,
    selfie_count: int,
    filename: str,
    width: int | None,
    height: int | None,
    size_kb: float,
    elapsed_seconds: float,
    is_watermarked: bool = False,
) -> dict[str, Any]:
    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            conn.execute(
                """
                INSERT INTO generations (
                    id, user_id, theme_id, theme_name, quality_tier, credits_spent,
                    aspect_ratio, selfie_count, filename, width, height, size_kb,
                    elapsed_seconds, is_watermarked, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    generation_id,
                    user_id,
                    theme_id,
                    theme_name,
                    quality_tier,
                    credits_spent,
                    aspect_ratio,
                    selfie_count,
                    filename,
                    width,
                    height,
                    size_kb,
                    elapsed_seconds,
                    1 if is_watermarked else 0,
                    now_iso,
                ),
            )
    return get_generation_by_id(generation_id)  # type: ignore[return-value]


def get_generation_by_id(generation_id: str) -> dict[str, Any] | None:
    with db_connection() as conn:
        row = conn.execute(
            "SELECT * FROM generations WHERE id = ?", (generation_id,)
        ).fetchone()
        return dict(row) if row else None


def list_user_generations(user_id: int) -> list[dict[str, Any]]:
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM generations
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_generation_record(generation_id: str, user_id: int | None = None) -> str | None:
    """Borra un registro de foto (si user_id se pasa, exige que sea propietario)."""
    with db_connection() as conn:
        with atomic_write(conn):
            if user_id is not None:
                row = conn.execute(
                    "SELECT filename FROM generations WHERE id = ? AND user_id = ?",
                    (generation_id, user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT filename FROM generations WHERE id = ?", (generation_id,)
                ).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM generations WHERE id = ?", (generation_id,))
            return str(row["filename"])


def list_user_ledger(user_id: int, limit: int = 50) -> list[dict[str, Any]]:
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, delta, balance_after, reason, generation_id, created_at
            FROM credit_ledger
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def get_admin_stats() -> dict[str, int]:
    with db_connection() as conn:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS total_users,
                (SELECT COUNT(*) FROM users WHERE is_active = 1) AS active_users,
                (SELECT COALESCE(SUM(credits), 0) FROM users) AS total_credits,
                (SELECT COUNT(*) FROM generations) AS total_photos,
                (SELECT COALESCE(SUM(credits_spent), 0) FROM generations) AS total_credits_spent,
                (SELECT COUNT(*) FROM error_reports WHERE resolved = 0) AS unresolved_errors
            """
        ).fetchone()
        return dict(row) if row else {}


# ---------------------------------------------------------------------------
# Reportes de errores para el Administrador
# ---------------------------------------------------------------------------

def log_error_report(
    *,
    code: str,
    technical_detail: str,
    client_message: str,
    user_id: int | None = None,
    username: str = "",
    theme_id: str = "",
    quality_tier: str = "",
    key_label: str = "",
) -> int:
    now_iso = _utc_iso()
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                """
                INSERT INTO error_reports (
                    code, user_id, username, theme_id, quality_tier, key_label,
                    client_message, technical_detail, resolved, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    code,
                    user_id,
                    username,
                    theme_id,
                    quality_tier,
                    key_label,
                    client_message,
                    technical_detail[:2000],
                    now_iso,
                ),
            )
            return int(cur.lastrowid)


def list_error_reports(limit: int = 100) -> list[dict[str, Any]]:
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, code, user_id, username, theme_id, quality_tier, key_label,
                   client_message, technical_detail, resolved, created_at
            FROM error_reports
            ORDER BY resolved ASC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["resolved"] = bool(d["resolved"])
            result.append(d)
        return result


def resolve_error_report(report_id: int, resolved: bool = True) -> bool:
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute(
                "UPDATE error_reports SET resolved = ? WHERE id = ?",
                (1 if resolved else 0, report_id),
            )
            return cur.rowcount == 1


def clear_resolved_error_reports() -> int:
    with db_connection() as conn:
        with atomic_write(conn):
            cur = conn.execute("DELETE FROM error_reports WHERE resolved = 1")
            return int(cur.rowcount)
