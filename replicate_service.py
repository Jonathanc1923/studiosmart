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
from PIL import Image, ImageDraw, ImageFont, ImageOps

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


def _load_watermark_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def build_watermarked_preview(source_path: Path, max_width: int = 920) -> Path:
    """
    Genera (y cachea) una vista previa con marca de agua densa que cubre toda la imagen
    (diagonales repetidas, rejilla fina y sellos sobre los 6 cuadros) para muestras gratis.
    """
    wm_path = PHOTOS_DIR / f"wm_{source_path.stem}.jpg"
    if wm_path.exists() and wm_path.stat().st_mtime >= source_path.stat().st_mtime:
        return wm_path

    with Image.open(source_path) as im:
        im = im.convert("RGBA")
        w, h = im.size
        if w > max_width:
            scale = max_width / float(w)
            im = im.resize((max_width, max(1, int(h * scale))), Image.Resampling.LANCZOS)
            w, h = im.size

        # Lienzo expandido para rotar patrón diagonal cubriendo el 100% de la fotografía
        diag = int((w * w + h * h) ** 0.5) + 120
        pattern = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pattern)

        # 1. Líneas diagonales cruzadas sutiles de esquina a esquina
        grid_step = max(70, min(w, h) // 8)
        for pos in range(-diag, diag * 2, grid_step):
            pd.line([(pos, 0), (pos, diag)], fill=(255, 255, 255, 48), width=2)
            pd.line([(0, pos), (diag, pos)], fill=(17, 34, 77, 38), width=2)

        # 2. Texto repetido densamente cubriendo todas las zonas importantes (rostros, centro y bordes)
        font_main = _load_watermark_font(max(22, int(min(w, h) * 0.042)))
        font_sub = _load_watermark_font(max(13, int(min(w, h) * 0.022)))
        label_main = "StudioSmart"
        label_sub = "MUESTRA GRATIS"

        bb_m = pd.textbbox((0, 0), label_main, font=font_main)
        tw_m = bb_m[2] - bb_m[0]
        th_m = bb_m[3] - bb_m[1]
        bb_s = pd.textbbox((0, 0), label_sub, font=font_sub)
        tw_s = bb_s[2] - bb_s[0]

        step_x = max(tw_m + 36, int(w * 0.25))
        step_y = max(th_m + 48, int(h * 0.13))

        for row_idx, y in enumerate(range(0, diag, step_y)):
            offset_x = (step_x // 2) if (row_idx % 2 == 1) else 0
            for x in range(-step_x, diag + step_x, step_x):
                px = x + offset_x
                # Sombra oscura + texto blanco semitransparente para máxima visibilidad en fondos claros y oscuros
                pd.text((px + 2, y + 2), label_main, font=font_main, fill=(17, 34, 77, 130))
                pd.text((px, y), label_main, font=font_main, fill=(255, 255, 255, 170))

                sx = px + (tw_m - tw_s) // 2
                sy = y + th_m + 5
                pd.text((sx + 1, sy + 1), label_sub, font=font_sub, fill=(17, 34, 77, 125))
                pd.text((sx, sy), label_sub, font=font_sub, fill=(245, 158, 11, 185))

        rotated = pattern.rotate(28, resample=Image.Resampling.BICUBIC, expand=False)
        cx = (rotated.width - w) // 2
        cy = (rotated.height - h) // 2
        cropped_overlay = rotated.crop((cx, cy, cx + w, cy + h))

        combined = Image.alpha_composite(im, cropped_overlay)

        # 3. Sello semitransparente centrado en cada uno de los 6 cuadros (sin cortar texto y con alpha blending real)
        stamp_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(stamp_layer)
        cols = 3 if w >= h else 2
        rows = 2 if w >= h else 3
        cell_w = w / cols
        cell_h = h / rows
        font_stamp = _load_watermark_font(max(13, int(cell_w * 0.052)))
        stamp_text = "StudioSmart · MUESTRA"
        sbb = cd.textbbox((0, 0), stamp_text, font=font_stamp)
        stw = sbb[2] - sbb[0]
        sth = sbb[3] - sbb[1]
        for r in range(rows):
            for c in range(cols):
                mx = int((c + 0.5) * cell_w - stw / 2)
                my = int((r + 0.5) * cell_h - sth / 2)
                pad_x, pad_y = 14, 7
                cd.rounded_rectangle(
                    [mx - pad_x, my - pad_y, mx + stw + pad_x, my + sth + pad_y],
                    radius=12,
                    fill=(17, 34, 77, 115),
                    outline=(255, 255, 255, 155),
                    width=2,
                )
                cd.text((mx, my - sbb[1]), stamp_text, font=font_stamp, fill=(255, 255, 255, 215))

        combined = Image.alpha_composite(combined, stamp_layer)
        combined.convert("RGB").save(wm_path, format="JPEG", quality=76, optimize=True)

    return wm_path


def delete_photo_file(filename: str) -> None:
    if not filename:
        return
    safe_name = Path(filename).name
    path = PHOTOS_DIR / safe_name
    if path.exists() and path.is_file():
        path.unlink(missing_ok=True)
    wm_path = PHOTOS_DIR / f"wm_{path.stem}.jpg"
    if wm_path.exists() and wm_path.is_file():
        wm_path.unlink(missing_ok=True)
