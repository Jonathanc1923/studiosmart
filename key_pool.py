"""Gestor de múltiples claves API de Replicate con balanceo, cola FIFO y failover automático."""

from __future__ import annotations

import os
import re
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, TypeVar

T = TypeVar("T")

# Códigos de error públicos (amigables para el cliente, sin revelar errores técnicos)
ERROR_CODES: dict[str, str] = {
    "ERR-CRED-01": "No tienes créditos suficientes para esta calidad. Comunícate por WhatsApp para adquirir más créditos.",
    "ERR-IMG-02": "Una o más fotografías no pudieron procesarse (verifica que sean imágenes claras JPG/PNG válidas y vuelve a intentarlo).",
    "ERR-SRV-03": "El estudio se encuentra temporalmente en mantenimiento de capacidad. Inténtalo nuevamente en unos minutos.",
    "ERR-QUEUE-04": "En este momento hay alta demanda de sesiones familiares. Por favor intenta nuevamente en un par de minutos.",
    "ERR-GEN-05": "No pudimos completar tu sesión familiar en este intento. Tus créditos fueron devueltos automáticamente; intenta nuevamente.",
}


class CodedGenerationError(Exception):
    """Error controlado con código público para el cliente y detalle técnico para el administrador."""

    def __init__(
        self,
        code: str,
        technical_detail: str,
        *,
        http_status: int = 503,
        key_label: str = "",
        client_message: str | None = None,
    ) -> None:
        self.code = code
        self.technical_detail = technical_detail
        self.http_status = http_status
        self.key_label = key_label
        base_msg = client_message or ERROR_CODES.get(code, ERROR_CODES["ERR-GEN-05"])
        self.client_message = f"{base_msg} (Código: {code})"
        super().__init__(self.client_message)


@dataclass
class KeySlot:
    token: str
    label: str
    source: str
    busy: bool = False
    status: str = "idle"  # idle | busy | exhausted | invalid | cooldown
    cooldown_until: float = 0.0
    last_used_at: float = 0.0
    total_runs: int = 0
    total_errors: int = 0
    last_error: str = ""


def _mask_token(token: str, index: int) -> str:
    tail = token[-4:] if len(token) >= 4 else "****"
    return f"Clave #{index} (…{tail})"


def _split_tokens(raw: str) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[\s,;]+", raw.strip())
    return [p.strip() for p in parts if p.strip() and not p.strip().startswith("#")]


def _natural_sort_key(name: str) -> list[Any]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", name)]


def discover_keys(extra_raw: str = "") -> list[tuple[str, str]]:
    """
    Recolecta infinitas claves de Replicate desde variables de entorno y configuración admin:
    - REPLICATE_API_TOKENS (separadas por coma, punto y coma o salto de línea)
    - REPLICATE_API_TOKEN (una o varias separadas por coma/salto de línea)
    - REPLICATE_API_TOKEN_1, REPLICATE_API_TOKEN_2, ..., REPLICATE_API_TOKEN_N
    - REPLICATE_KEY_1, REPLICATE_KEY_2, ...
    - Claves adicionales guardadas en el panel de administración.
    """
    collected: list[tuple[str, str]] = []
    seen: set[str] = set()

    def _add(raw_value: str, source: str) -> None:
        for tok in _split_tokens(raw_value):
            if tok and tok not in seen:
                seen.add(tok)
                collected.append((tok, source))

    # 1. Variables principales
    _add(os.getenv("REPLICATE_API_TOKENS", ""), "env:REPLICATE_API_TOKENS")
    _add(os.getenv("REPLICATE_API_TOKEN", ""), "env:REPLICATE_API_TOKEN")

    # 2. Cualquier variable numerada o con prefijo REPLICATE_API_TOKEN_* / REPLICATE_KEY_*
    prefixed_vars = sorted(
        (
            k
            for k in os.environ.keys()
            if k.startswith("REPLICATE_API_TOKEN_")
            or k.startswith("REPLICATE_API_KEY_")
            or k.startswith("REPLICATE_KEY_")
        ),
        key=_natural_sort_key,
    )
    for var_name in prefixed_vars:
        _add(os.getenv(var_name, ""), f"env:{var_name}")

    # 3. Claves agregadas desde el panel admin
    _add(extra_raw, "admin")

    return collected


def classify_provider_error(exc: Exception) -> tuple[str, str]:
    """
    Clasifica un error de Replicate en una categoría operativa:
    - key_exhausted: falta de créditos / billing en esa clave API -> cambiar de clave
    - key_invalid: clave inválida o revocada (401) -> cambiar de clave
    - key_cooldown: límite de velocidad / concurrencia (429) -> cooldown + cambiar de clave
    - input_rejected: el modelo rechazó las imágenes de entrada (400/422/moderación)
    - provider_error: error transitorio o desconocido
    """
    status = getattr(exc, "status", None)
    if status is None and hasattr(exc, "response") and exc.response is not None:
        status = getattr(exc.response, "status_code", None)

    msg = str(exc) or exc.__class__.__name__
    low = msg.lower()

    if status == 402 or any(
        kw in low
        for kw in (
            "insufficient credit",
            "out of credit",
            "payment required",
            "billing",
            "spend limit",
            "credit limit",
            "free tier",
            "account has no credit",
            "add credits",
        )
    ):
        return "key_exhausted", msg

    if status == 401 or any(
        kw in low
        for kw in (
            "unauthenticated",
            "invalid authentication token",
            "invalid api token",
            "unauthorized",
        )
    ):
        return "key_invalid", msg

    if status == 429 or any(
        kw in low
        for kw in (
            "rate limit",
            "throttl",
            "too many requests",
            "concurrent",
            "concurrency",
        )
    ):
        return "key_cooldown", msg

    if status in (400, 422) or any(
        kw in low
        for kw in (
            "nsfw",
            "safety",
            "moderation",
            "content policy",
            "flagged",
            "rejected by safety",
            "invalid input",
            "cannot identify image",
            "unsupported image",
            "corrupt image",
            "input_images",
        )
    ):
        return "input_rejected", msg

    return "provider_error", msg


class ReplicateKeyPool:
    """
    Pool thread-safe de claves API de Replicate:
    - Garantiza máximo 1 trabajo simultáneo por cada clave API.
    - Balancea carga eligiendo siempre la clave libre menos recientemente usada (LRU).
    - Si todas las claves están ocupadas, encola la solicitud en orden FIFO hasta que se libere una.
    - Si una clave falla por falta de créditos (402) o token inválido (401), la marca y reintenta con otra clave.
    """

    def __init__(
        self,
        extra_keys_provider: Callable[[], str] | None = None,
        queue_timeout_seconds: float = 300.0,
        cooldown_seconds: float = 20.0,
    ) -> None:
        self._cond = threading.Condition(threading.Lock())
        self._slots: dict[str, KeySlot] = {}
        self._order: list[str] = []
        self._waiters: deque[int] = deque()
        self._next_ticket = 1
        self._extra_keys_provider = extra_keys_provider
        self._queue_timeout = queue_timeout_seconds
        self._cooldown_seconds = cooldown_seconds

    def sync_keys(self) -> None:
        extra_raw = ""
        if self._extra_keys_provider:
            try:
                extra_raw = self._extra_keys_provider() or ""
            except Exception:
                extra_raw = ""

        discovered = discover_keys(extra_raw)
        with self._cond:
            new_tokens = [tok for tok, _src in discovered]
            new_set = set(new_tokens)

            # Mantener estado de claves existentes; agregar nuevas; quitar eliminadas que no estén ocupadas
            for tok in list(self._slots.keys()):
                if tok not in new_set and not self._slots[tok].busy:
                    del self._slots[tok]

            for idx, (tok, src) in enumerate(discovered, start=1):
                if tok not in self._slots:
                    self._slots[tok] = KeySlot(
                        token=tok,
                        label=_mask_token(tok, idx),
                        source=src,
                    )
                else:
                    self._slots[tok].label = _mask_token(tok, idx)
                    self._slots[tok].source = src

            self._order = [tok for tok in new_tokens if tok in self._slots]
            self._cond.notify_all()

    def _refresh_cooldowns_locked(self, now: float) -> None:
        for slot in self._slots.values():
            if not slot.busy and slot.status == "cooldown" and now >= slot.cooldown_until:
                slot.status = "idle"

    def _pick_idle_slot_locked(self, exclude: set[str]) -> KeySlot | None:
        candidates = [
            self._slots[tok]
            for tok in self._order
            if tok in self._slots
            and tok not in exclude
            and not self._slots[tok].busy
            and self._slots[tok].status == "idle"
        ]
        if not candidates:
            return None
        # Balanceo LRU: elige la clave que lleva más tiempo sin usarse
        candidates.sort(key=lambda s: s.last_used_at)
        return candidates[0]

    def _has_potentially_available_locked(self, exclude: set[str]) -> tuple[bool, float | None]:
        """Indica si existe alguna clave ocupada o en cooldown que pueda liberarse."""
        soonest_cooldown: float | None = None
        has_any = False
        for tok in self._order:
            slot = self._slots.get(tok)
            if not slot or tok in exclude:
                continue
            if slot.status in ("idle", "busy"):
                has_any = True
            elif slot.status == "cooldown":
                has_any = True
                if soonest_cooldown is None or slot.cooldown_until < soonest_cooldown:
                    soonest_cooldown = slot.cooldown_until
        return has_any, soonest_cooldown

    def _acquire(self, exclude: set[str]) -> KeySlot:
        self.sync_keys()
        deadline = time.monotonic() + self._queue_timeout

        with self._cond:
            if not self._order:
                raise CodedGenerationError(
                    "ERR-SRV-03",
                    "No hay claves API de Replicate configuradas (REPLICATE_API_TOKENS / REPLICATE_API_TOKEN).",
                    http_status=503,
                )

            ticket = self._next_ticket
            self._next_ticket += 1
            self._waiters.append(ticket)
            try:
                while True:
                    now = time.monotonic()
                    self._refresh_cooldowns_locked(now)

                    # Si hay una clave libre y es nuestro turno (o somos el primer waiter compatible)
                    if self._waiters and self._waiters[0] == ticket:
                        slot = self._pick_idle_slot_locked(exclude)
                        if slot is not None:
                            slot.busy = True
                            slot.status = "busy"
                            slot.last_used_at = now
                            slot.total_runs += 1
                            return slot
                    else:
                        # Permite avanzar si el waiter al frente excluyó la clave que quedó libre
                        slot = self._pick_idle_slot_locked(exclude)
                        if slot is not None and not self._waiters:
                            slot.busy = True
                            slot.status = "busy"
                            slot.last_used_at = now
                            slot.total_runs += 1
                            return slot

                    has_potential, soonest_cd = self._has_potentially_available_locked(exclude)
                    if not has_potential:
                        raise CodedGenerationError(
                            "ERR-SRV-03",
                            "Todas las claves API configuradas están agotadas (sin créditos) o son inválidas.",
                            http_status=503,
                        )

                    remaining = deadline - now
                    if remaining <= 0:
                        raise CodedGenerationError(
                            "ERR-QUEUE-04",
                            f"Tiempo máximo de espera en cola agotado ({int(self._queue_timeout)}s) con todas las claves ocupadas.",
                            http_status=503,
                        )

                    wait_time = remaining
                    if soonest_cd is not None:
                        wait_time = min(wait_time, max(0.05, soonest_cd - now))
                    # Despertar periódicamente para evitar bloqueos si el waiter #1 salió
                    self._cond.wait(timeout=min(wait_time, 1.0))
            finally:
                try:
                    self._waiters.remove(ticket)
                except ValueError:
                    pass
                self._cond.notify_all()

    def _release(
        self,
        slot: KeySlot,
        *,
        new_status: str = "idle",
        error_msg: str = "",
    ) -> None:
        with self._cond:
            slot.busy = False
            if new_status == "cooldown":
                slot.status = "cooldown"
                slot.cooldown_until = time.monotonic() + self._cooldown_seconds
                slot.total_errors += 1
                slot.last_error = error_msg[:300]
            elif new_status in ("exhausted", "invalid"):
                slot.status = new_status
                slot.total_errors += 1
                slot.last_error = error_msg[:300]
            else:
                slot.status = "idle"
                if error_msg:
                    slot.total_errors += 1
                    slot.last_error = error_msg[:300]
            self._cond.notify_all()

    def execute_with_failover(
        self,
        fn: Callable[[str, str], T],
        *,
        on_key_incident: Callable[[str, str, str], None] | None = None,
    ) -> T:
        """
        Ejecuta `fn(api_token, key_label)` usando una clave libre exclusiva.
        Si la clave reporta falta de créditos (402), token inválido (401) o límite (429),
        cambia automáticamente a otra clave disponible hasta lograrlo o agotar todas.
        """
        tried: set[str] = set()
        last_error_detail = ""
        transient_retries = 0

        while True:
            slot = self._acquire(tried)
            tried.add(slot.token)
            try:
                result = fn(slot.token, slot.label)
            except Exception as exc:
                category, detail = classify_provider_error(exc)
                last_error_detail = f"[{slot.label}] {detail}"

                if category == "key_exhausted":
                    self._release(slot, new_status="exhausted", error_msg=detail)
                    if on_key_incident:
                        on_key_incident("ERR-SRV-03", slot.label, f"Clave sin créditos en proveedor: {detail}")
                    continue

                if category == "key_invalid":
                    self._release(slot, new_status="invalid", error_msg=detail)
                    if on_key_incident:
                        on_key_incident("ERR-SRV-03", slot.label, f"Clave API inválida o revocada: {detail}")
                    continue

                if category == "key_cooldown":
                    self._release(slot, new_status="cooldown", error_msg=detail)
                    if on_key_incident:
                        on_key_incident("ERR-QUEUE-04", slot.label, f"Límite temporal / concurrencia en clave: {detail}")
                    continue

                if category == "input_rejected":
                    self._release(slot, new_status="idle", error_msg=detail)
                    raise CodedGenerationError(
                        "ERR-IMG-02",
                        f"Entrada rechazada por el motor de imagen ({slot.label}): {detail}",
                        http_status=400,
                        key_label=slot.label,
                    ) from exc

                # Error transitorio / desconocido: libera clave y reintenta 1 vez con otra si existe
                self._release(slot, new_status="idle", error_msg=detail)
                transient_retries += 1
                with self._cond:
                    has_more, _ = self._has_potentially_available_locked(tried)
                if transient_retries <= 1 and has_more:
                    if on_key_incident:
                        on_key_incident("ERR-GEN-05", slot.label, f"Error transitorio (reintentando con otra clave): {detail}")
                    continue

                raise CodedGenerationError(
                    "ERR-GEN-05",
                    last_error_detail,
                    http_status=503,
                    key_label=slot.label,
                ) from exc
            else:
                self._release(slot, new_status="idle")
                return result

    def reset_key_states(self) -> int:
        """Reactiva todas las claves marcadas como agotadas/inválidas (útil tras recargar saldo)."""
        self.sync_keys()
        count = 0
        with self._cond:
            for slot in self._slots.values():
                if not slot.busy and slot.status in ("exhausted", "invalid", "cooldown"):
                    slot.status = "idle"
                    slot.cooldown_until = 0.0
                    slot.last_error = ""
                    count += 1
            self._cond.notify_all()
        return count

    def get_status(self) -> dict[str, Any]:
        self.sync_keys()
        now = time.monotonic()
        with self._cond:
            self._refresh_cooldowns_locked(now)
            keys_info = []
            counts = {"idle": 0, "busy": 0, "exhausted": 0, "invalid": 0, "cooldown": 0}
            for tok in self._order:
                slot = self._slots[tok]
                counts[slot.status] = counts.get(slot.status, 0) + 1
                keys_info.append(
                    {
                        "label": slot.label,
                        "source": slot.source,
                        "status": slot.status,
                        "total_runs": slot.total_runs,
                        "total_errors": slot.total_errors,
                        "last_error": slot.last_error,
                    }
                )
            return {
                "total": len(keys_info),
                "queued": len(self._waiters),
                "counts": counts,
                "keys": keys_info,
            }
