"""Servicio interno de generación de sesiones familiares con pool multi-clave de Replicate."""

from __future__ import annotations

import io
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx
import replicate
from PIL import Image, ImageOps

from database import DATA_DIR, get_setting
from key_pool import ReplicateKeyPool
from themes import build_collage_prompt

MODEL_ID = "openai/gpt-image-2.5-sunburst"
PHOTOS_DIR = DATA_DIR / "photos"
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_ASPECT_RATIOS = {"3:2", "2:3", "1:1"}
DEFAULT_MAX_INPUT_DIM = 1024


def _read_admin_extra_keys() -> str:
    multi = get_setting("provider_api_keys", "").strip()
    single = get_setting("provider_api_key", "").strip()
    return "\n".join(x for x in (multi, single) if x)


# Pool global compartido para todo el proceso web:
# - Máximo 1 trabajo simultáneo por clave API
# - Cola FIFO automática si todas están ocupadas
# - Failover inmediato a otra clave si una se queda sin créditos (402) o es inválida (401)
key_pool = ReplicateKeyPool(
    extra_keys_provider=_read_admin_extra_keys,
    queue_timeout_seconds=300.0,
    cooldown_seconds=20.0,
)


def preprocess_selfie(
    raw_bytes: bytes,
    max_dimension: int = DEFAULT_MAX_INPUT_DIM,
) -> tuple[bytes, tuple[int, int]]:
    """Valida que el archivo sea imagen real, corrige EXIF y optimiza resolución."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        img.verify()

    with Image.open(io.BytesIO(raw_bytes)) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode != "RGB":
            if img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            ):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                rgba = img.convert("RGBA")
                bg.paste(rgba, mask=rgba.split()[3])
                img = bg
            else:
                img = img.convert("RGB")

        w, h = img.size
        longest = max(w, h)
        if max_dimension > 0 and longest > max_dimension:
            scale = max_dimension / float(longest)
            img = img.resize(
                (max(1, int(w * scale)), max(1, int(h * scale))),
                Image.Resampling.LANCZOS,
            )

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90, optimize=True)
        return buf.getvalue(), img.size


def _extract_image_bytes(item: Any) -> bytes:
    if hasattr(item, "read") and callable(item.read):
        data = item.read()
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)

    url = str(item)
    with httpx.Client(timeout=120.0, follow_redirects=True) as http:
        resp = http.get(url)
        resp.raise_for_status()
        return resp.content


def generate_collage_session(
    *,
    selfies: list[tuple[str, bytes]],
    theme_id: str,
    internal_quality: str,
    aspect_ratio: str = "3:2",
    on_key_incident: Callable[[str, str, str], None] | None = None,
) -> dict[str, Any]:
    """
    Genera una sesión familiar en formato collage usando el pool multi-clave de Replicate.
    Todas las selfies se preprocesan una sola vez y si una clave falla por falta de créditos
    se reintenta automáticamente con la siguiente clave disponible.
    """
    if not selfies:
        raise ValueError("Debes subir al menos una fotografía de referencia.")

    safe_ratio = aspect_ratio if aspect_ratio in ALLOWED_ASPECT_RATIOS else "3:2"
    safe_quality = "medium" if internal_quality == "medium" else "low"

    theme, prompt = build_collage_prompt(theme_id, len(selfies))
    started = time.perf_counter()

    # Preprocesar selfies antes de entrar a la cola del pool
    processed_selfies: list[bytes] = []
    for _fname, raw_bytes in selfies:
        processed_bytes, _dims = preprocess_selfie(raw_bytes)
        processed_selfies.append(processed_bytes)

    used_key_label = ""

    def _run_with_key(api_token: str, key_label: str) -> bytes:
        nonlocal used_key_label
        used_key_label = key_label
        client = replicate.Client(api_token=api_token)

        with tempfile.TemporaryDirectory(prefix="ss_selfies_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            input_paths: list[Path] = []
            for idx, p_bytes in enumerate(processed_selfies, start=1):
                out_file = tmp_path / f"persona_{idx:02d}.jpg"
                out_file.write_bytes(p_bytes)
                input_paths.append(out_file)

            payload: dict[str, Any] = {
                "prompt": prompt,
                "input_images": input_paths,
                "quality": safe_quality,
                "aspect_ratio": safe_ratio,
                "number_of_images": 1,
                "output_format": "png",
                "background": "opaque",
                "moderation": "auto",
            }

            raw_output = client.run(MODEL_ID, input=payload)

        items = list(raw_output) if isinstance(raw_output, (list, tuple)) else [raw_output]
        if not items:
            raise RuntimeError("Respuesta vacía del motor de generación.")
        return _extract_image_bytes(items[0])

    img_bytes = key_pool.execute_with_failover(
        _run_with_key,
        on_key_incident=on_key_incident,
    )

    elapsed_seconds = round(time.perf_counter() - started, 2)
    generation_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:8]
    filename = f"studiosmart_{generation_id}.png"
    target_path = PHOTOS_DIR / filename
    target_path.write_bytes(img_bytes)

    width, height = None, None
    try:
        with Image.open(io.BytesIO(img_bytes)) as generated_img:
            width, height = generated_img.size
    except Exception:
        pass

    return {
        "generation_id": generation_id,
        "theme_id": theme["id"],
        "theme_name": theme["name"],
        "aspect_ratio": safe_ratio,
        "selfie_count": len(selfies),
        "filename": filename,
        "width": width,
        "height": height,
        "size_kb": round(len(img_bytes) / 1024, 1),
        "elapsed_seconds": elapsed_seconds,
        "key_label": used_key_label,
    }


def delete_photo_file(filename: str) -> None:
    if not filename:
        return
    safe_name = Path(filename).name
    path = PHOTOS_DIR / safe_name
    if path.exists() and path.is_file():
        path.unlink(missing_ok=True)
