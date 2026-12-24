"""
100% Deterministic In-Memory Binary Image & Video Provenance, C2PA & AI-Generation Forensics (`v3.2.0`):
- Pure Python 3.10+ standard library, 100% Read-Only (zero disk writes of target media, bounded HTTP Range reads).
- Separates strictly verified binary provenance (`CONFIRMED_AI`) from indirect heuristic signals (`INDIRECT_AI_SIGNAL`)
  and treats CDN-stripped metadata (`NO_META`) as a completely neutral informational state (zero false positives).

Inspected Surfaces:
1. Images (C08 — JPEG, PNG, WebP, AVIF, GIF + inline <svg>):
   - Binary magic bytes & true pixel dimensions (PNG IHDR, JPEG SOF, WebP VP8/VP8L/VP8X, AVIF ispe, GIF).
   - PNG text chunks (tEXt, zTXt zlib-decompressed, iTXt) for ComfyUI node graphs (`workflow`/`prompt`)
     and Stable Diffusion / Automatic1111 (`parameters`, `Negative prompt:`, `Steps: ..., Sampler:`).
   - C2PA / JUMBF Content Credentials (`urn:c2pa`, `jumb`, `c2pa.assertions`), explicitly distinguishing
     AI digitalSourceType (`TrainedAlgorithmicMedia`, `compositeWithTrainedAlgorithmicMedia`, `c2pa.ai_generated`)
     from authentic camera/editor C2PA signatures.
   - XMP / IPTC / EXIF generator signatures (Google Imagen / SynthID / Made with Google AI, OpenAI DALL-E / ChatGPT,
     Midjourney, Adobe Firefly / Generative Fill, Black Forest Labs FLUX, Ideogram, Leonardo.Ai, Recraft).
   - TIFF/EXIF IFD0 + ExifIFD + GPS tag (0x8825) privacy & encoding hygiene (flags leaked GPS coordinates
     and corrupted `???` 7-bit ASCII tags).
   - Indirect unedited AI signals: native raw generator canvas sizes (`1024x1024`, `1792x1024`, `1024x1792`,
     `1344x768`, `1536x1024`, `1152x896`, `1216x832`) lacking camera EXIF, UUIDv4/generator filenames,
     hotlinked stock/avatar placeholder APIs, and code-drawn primitive inline `<svg>` illustrations.
2. Videos (C09 — MP4, MOV, M4V, WebM via bounded 256 KB HTTP Range + synthetic avatar iframe detection):
   - ISOBMFF / MP4 / MOV container header & tail-moov Range inspection (`ftyp`, `uuid` C2PA JUMBF box,
     `mvhd` duration, `hdlr` `vide`/`soun` audio-track presence, `udta`/`meta`/`XMP_` generator atoms).
   - WebM / Matroska EBML header inspection (`MuxingApp`, `WritingApp`, segment tags, audio track entries).
   - Confirmed AI video provenance: C2PA `TrainedAlgorithmicMedia`, OpenAI Sora, Google Veo / SynthID,
     Runway (Gen-2/Gen-3/Gen-4), Kling AI, Pika, Luma Dream Machine, Hailuo / MiniMax, HeyGen, Synthesia, D-ID, Colossyan.
   - Indirect synthetic video signals: short (`<=10.5s`) silent (`no soun track`) video loops without `.vtt` captions
     or generator/UUID video filenames.
"""

from __future__ import annotations

import re
import struct
import urllib.parse
import zlib
from typing import Any

from .http_probe import fetch_binary_range

# C2PA JUMBF UUID in ISOBMFF / MP4 / AVIF containers: d8fec3d6-1b0e-483c-9297-5828877ec481
C2PA_JUMBF_UUID = bytes.fromhex("d8fec3d61b0e483c92975828877ec481")

AI_DIGITAL_SOURCE_RE = re.compile(
    r"trainedAlgorithmicMedia|compositeWithTrainedAlgorithmicMedia|"
    r"c2pa\.ai_generated|c2pa\.ai_generative|algorithmicallyEnhanced",
    re.I,
)

CONFIRMED_AI_IMAGE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("C2PA TrainedAlgorithmicMedia", AI_DIGITAL_SOURCE_RE),
    ("Google AI / Imagen / SynthID", re.compile(r"Made with Google AI|Google Imagen|Imagen\s*[234]|SynthID", re.I)),
    ("OpenAI DALL-E / ChatGPT Image", re.compile(r"DALL[·\-_\s]?E|ChatGPT\s+Image|OpenAI\s+Image", re.I)),
    ("Midjourney", re.compile(r"\bMidjourney\b", re.I)),
    ("Stable Diffusion / Automatic1111", re.compile(r"Stable\s+Diffusion|Automatic1111|Negative\s+prompt:\s*\S|Steps:\s*\d+,\s*Sampler:", re.I)),
    ("ComfyUI Node Workflow", re.compile(r"\bComfyUI\b|\"class_type\"\s*:\s*\"(?:KSampler|CLIPTextEncode|CheckpointLoader)", re.I)),
    ("Black Forest Labs FLUX", re.compile(r"Black\s+Forest\s+Labs|\bFLUX\.1\b", re.I)),
    ("Adobe Firefly / Generative Fill", re.compile(r"Adobe\s+Firefly|Generative\s+Fill|Generative\s+Expand", re.I)),
    ("Ideogram / Leonardo / Recraft", re.compile(r"\bIdeogram\b|Leonardo\.Ai|\bRecraft\b|\bInvokeAI\b|\bFooocus\b", re.I)),
]

CONFIRMED_AI_VIDEO_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("C2PA TrainedAlgorithmicMedia", AI_DIGITAL_SOURCE_RE),
    ("OpenAI Sora", re.compile(r"OpenAI\s+Sora|\bSora\s+(?:Video|v?\d)|c2pa\.openai.*sora", re.I)),
    ("Google Veo / SynthID", re.compile(r"Google\s+Veo|\bVeo\s*[23]\b|Made with Google AI|SynthID", re.I)),
    ("Runway Gen", re.compile(r"Runway\s*ML|Runway\s+Gen[-\s]?[1234]|Gen-3\s+Alpha", re.I)),
    ("Kling AI", re.compile(r"\bKling\s*AI\b|Kuaishou\s+Kling", re.I)),
    ("Pika Labs", re.compile(r"\bPika\.art\b|\bPika\s+Labs\b|\bPika\s*1\.\d|\bPika\s*2\.\d", re.I)),
    ("Luma Dream Machine", re.compile(r"Luma\s+Dream\s+Machine|Luma\s*AI", re.I)),
    ("Hailuo / MiniMax", re.compile(r"\bHailuo\b|\bMiniMax\s+Video\b", re.I)),
    ("Synthetic Avatar (HeyGen / Synthesia / D-ID)", re.compile(r"\bHeyGen\b|\bSynthesia\b|\bD-ID\s+Studio\b|\bColossyan\b", re.I)),
]

SYNTHETIC_VIDEO_EMBED_HOSTS = (
    "app.heygen.com",
    "share.synthesia.io",
    "studio.d-id.com",
    "app.colossyan.com",
)

PLACEHOLDER_IMAGE_HOSTS = (
    "i.pravatar.cc",
    "pravatar.cc",
    "randomuser.me",
    "picsum.photos",
    "placehold.co",
    "via.placeholder.com",
    "dummyimage.com",
    "thispersondoesnotexist.com",
)

AI_IMAGE_FILENAME_RE = re.compile(
    r"(?:ChatGPT[\s_-]*Image|DALL[·_\-\s]*E|ComfyUI_|Midjourney|Leonardo_|flux[_-]|ideogram|firefly[_-]|"
    r"(?:^|/)[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.(?:webp|png|jpe?g|avif))",
    re.I,
)

AI_VIDEO_FILENAME_RE = re.compile(
    r"(?:(?:^|/|[/_-])(?:sora|veo2|veo3|runway|gen3|kling|pika|luma|hailuo|heygen|synthesia)[_-]|"
    r"(?:^|/)[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.(?:mp4|webm|mov))",
    re.I,
)

AI_RAW_GEN_DIMENSIONS: set[tuple[int, int]] = {
    (1024, 1024),
    (1792, 1024),
    (1024, 1792),
    (1344, 768),
    (768, 1344),
    (1536, 1024),
    (1024, 1536),
    (1152, 896),
    (896, 1152),
    (1216, 832),
    (832, 1216),
}

SKIP_UI_IMAGE_RE = re.compile(
    r"(?:favicon|apple-touch-icon|sprite|logo[-_.]|icon[-_.]|/icons?/|/flags?/|1x1|pixel\.gif|\.svg(?:\?|$)|\.ico(?:\?|$))",
    re.I,
)


def parse_image_format_and_dimensions(raw: bytes) -> tuple[str, int, int]:
    """Extract container format and exact (width, height) from binary image headers."""
    if len(raw) < 12:
        return "unknown", 0, 0
    try:
        # PNG
        if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 24 and raw[12:16] == b"IHDR":
            w, h = struct.unpack_from(">II", raw, 16)
            return "png", int(w), int(h)
        # GIF
        if raw[:6] in (b"GIF87a", b"GIF89a") and len(raw) >= 10:
            w, h = struct.unpack_from("<HH", raw, 6)
            return "gif", int(w), int(h)
        # WebP
        if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and len(raw) >= 30:
            chunk = raw[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(raw[24:27], "little")
                h = 1 + int.from_bytes(raw[27:30], "little")
                return "webp", w, h
            if chunk == b"VP8 ":
                w, h = struct.unpack_from("<HH", raw, 26)
                return "webp", int(w & 0x3FFF), int(h & 0x3FFF)
            if chunk == b"VP8L" and raw[20] == 0x2F:
                bits = struct.unpack_from("<I", raw, 21)[0]
                return "webp", int((bits & 0x3FFF) + 1), int(((bits >> 14) & 0x3FFF) + 1)
            return "webp", 0, 0
        # JPEG
        if raw[:2] == b"\xff\xd8":
            pos = 2
            sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
            while pos + 9 < len(raw):
                if raw[pos] != 0xFF:
                    pos += 1
                    continue
                while pos < len(raw) and raw[pos] == 0xFF:
                    pos += 1
                if pos >= len(raw):
                    break
                marker = raw[pos]
                pos += 1
                if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                    continue
                if pos + 2 > len(raw):
                    break
                seg_len = struct.unpack_from(">H", raw, pos)[0]
                if seg_len < 2:
                    break
                if marker in sof_markers and pos + 7 <= len(raw):
                    h, w = struct.unpack_from(">HH", raw, pos + 3)
                    return "jpeg", int(w), int(h)
                pos += seg_len
            return "jpeg", 0, 0
        # AVIF / HEIF (ISOBMFF ftyp + ispe box search)
        if raw[4:8] == b"ftyp" and raw[8:12] in (b"avif", b"avis", b"mif1", b"heic", b"heix"):
            idx = raw.find(b"ispe")
            if idx != -1 and idx + 16 <= len(raw):
                w, h = struct.unpack_from(">II", raw, idx + 8)
                if 0 < w <= 32768 and 0 < h <= 32768:
                    return "avif", int(w), int(h)
            return "avif", 0, 0
    except Exception:
        pass
    return "unknown", 0, 0


def _extract_png_text_chunks(raw: bytes) -> list[tuple[str, str]]:
    """Extract and decompress tEXt, zTXt, and iTXt metadata chunks from PNG bytes."""
    out: list[tuple[str, str]] = []
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return out
    pos = 8
    while pos + 12 <= len(raw):
        try:
            length = struct.unpack_from(">I", raw, pos)[0]
            ctype = raw[pos + 4 : pos + 8]
            cdata = raw[pos + 8 : min(len(raw), pos + 8 + length)]
            if ctype == b"tEXt" and b"\x00" in cdata:
                k, v = cdata.split(b"\x00", 1)
                out.append((k.decode("latin1", errors="ignore"), v.decode("utf-8", errors="ignore")[:2000]))
            elif ctype == b"zTXt" and b"\x00" in cdata:
                k, rest = cdata.split(b"\x00", 1)
                if len(rest) > 1 and rest[0] == 0:
                    dec = zlib.decompress(rest[1:])[:4000]
                    out.append((k.decode("latin1", errors="ignore"), dec.decode("utf-8", errors="ignore")[:2000]))
            elif ctype == b"iTXt" and b"\x00" in cdata:
                k, rest = cdata.split(b"\x00", 1)
                if len(rest) >= 2:
                    comp_flag = rest[0]
                    # Skip compression method + language tag + translated keyword (2 null terminators)
                    parts = rest[2:].split(b"\x00", 2)
                    payload = parts[-1]
                    if comp_flag == 1:
                        payload = zlib.decompress(payload)[:4000]
                    out.append((k.decode("latin1", errors="ignore"), payload.decode("utf-8", errors="ignore")[:2000]))
            elif ctype == b"IEND":
                break
            pos += 12 + length
        except Exception:
            break
    return out


def _parse_tiff_exif(raw: bytes) -> dict[str, Any]:
    """Locate TIFF header inside JPEG APP1, WebP EXIF, or PNG eXIf and extract camera/software/GPS tags."""
    tiff_start = -1
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        pos = 12
        while pos + 8 <= len(raw):
            fcc = raw[pos : pos + 4]
            sz = struct.unpack_from("<I", raw, pos + 4)[0]
            if fcc == b"EXIF":
                tiff_start = pos + 14 if raw[pos + 8 : pos + 14] == b"Exif\x00\x00" else pos + 8
                break
            pos += 8 + sz + (sz % 2)
    elif raw[:2] == b"\xff\xd8":
        pos = 2
        while pos + 4 < len(raw) and raw[pos] == 0xFF:
            marker = raw[pos + 1]
            if marker in (0xDA, 0xD9):
                break
            length = struct.unpack_from(">H", raw, pos + 2)[0]
            if length < 2:
                break
            if marker == 0xE1 and raw[pos + 4 : pos + 10] == b"Exif\x00\x00":
                tiff_start = pos + 10
                break
            pos += 2 + length
    elif raw[:8] == b"\x89PNG\r\n\x1a\n":
        pos = 8
        while pos + 12 <= len(raw):
            length = struct.unpack_from(">I", raw, pos)[0]
            ctype = raw[pos + 4 : pos + 8]
            if ctype == b"eXIf":
                tiff_start = pos + 8
                break
            pos += 12 + length

    tags: dict[Any, Any] = {}
    if 0 <= tiff_start <= len(raw) - 8:
        bo = raw[tiff_start : tiff_start + 2]
        if bo in (b"II", b"MM"):
            endian = "<" if bo == b"II" else ">"

            def _read_ifd(rel_off: int, depth: int = 0) -> None:
                if depth > 2:
                    return
                dp = tiff_start + rel_off
                if dp + 2 > len(raw):
                    return
                cnt = struct.unpack_from(endian + "H", raw, dp)[0]
                for i in range(min(cnt, 64)):
                    ep = dp + 2 + i * 12
                    if ep + 12 > len(raw):
                        break
                    tag, tp, num = struct.unpack_from(endian + "HHI", raw, ep)
                    unit = 2 if tp == 3 else (4 if tp == 4 else 1)
                    byte_len = num * unit
                    vo = ep + 8 if byte_len <= 4 else tiff_start + struct.unpack_from(endian + "I", raw, ep + 8)[0]
                    if vo < 0 or vo >= len(raw):
                        continue
                    if tp == 2 and vo + num <= len(raw):
                        tags[tag] = raw[vo : vo + num].decode("utf-8", errors="replace").rstrip("\x00").strip()
                    elif tag in (0x9C9B, 0x9C9E):
                        chunk = raw[vo : min(len(raw), vo + num)]
                        tags[tag] = chunk.decode("utf-16le", errors="ignore").rstrip("\x00").strip()
                    elif tag == 0x8769:
                        sub_off = struct.unpack_from(endian + "I", raw, ep + 8)[0]
                        _read_ifd(sub_off, depth + 1)
                    elif tag == 0x8825:
                        tags["has_gps"] = True

            try:
                first_ifd = struct.unpack_from(endian + "I", raw, tiff_start + 4)[0]
                _read_ifd(first_ifd)
            except Exception:
                pass
    return tags


def inspect_image_bytes(raw: bytes, image_url: str = "") -> dict[str, Any]:
    """Deterministic binary forensics on a single raster image byte buffer."""
    if not raw:
        return {"url": image_url, "empty": True, "provenance_state": "BROKEN", "confirmed_ai_markers": [], "indirect_signals": []}

    head_low = raw[:120].lstrip().lower()
    is_html = head_low.startswith((b"<!doctype html", b"<html", b"<head"))
    is_mp4_disguised = len(raw) > 12 and raw[4:8] == b"ftyp" and raw[8:12] in (b"isom", b"mp42", b"mp41", b"MSNV", b"qt  ")

    fmt, w, h = parse_image_format_and_dimensions(raw)
    png_texts = _extract_png_text_chunks(raw) if fmt == "png" else []
    exif_tags = _parse_tiff_exif(raw)

    latin_haystack = raw.decode("latin1", errors="ignore")
    png_text_joined = "\n".join(f"{k}: {v}" for k, v in png_texts)
    combined_meta_text = latin_haystack + "\n" + png_text_joined

    has_c2pa = bool(C2PA_JUMBF_UUID in raw or re.search(r"urn:c2pa|c2pa\.actions|c2pa\.assertions", combined_meta_text, re.I))
    c2pa_ai_source = bool(AI_DIGITAL_SOURCE_RE.search(combined_meta_text))
    has_xmp = ("<x:xmpmeta" in latin_haystack) or ("ns.adobe.com/xap/1.0/" in latin_haystack)

    confirmed_ai: list[str] = []
    for label, rx in CONFIRMED_AI_IMAGE_PATTERNS:
        if rx.search(combined_meta_text):
            confirmed_ai.append(label)

    # Explicit PNG prompt/workflow keys from ComfyUI / Automatic1111
    for k, v in png_texts:
        kl = k.strip().lower()
        if kl in ("parameters", "sd-metadata") and ("steps:" in v.lower() or "negative prompt:" in v.lower()):
            if "Stable Diffusion / Automatic1111" not in confirmed_ai:
                confirmed_ai.append("Stable Diffusion / Automatic1111 (PNG tEXt)")
        elif kl in ("workflow", "prompt") and ('"class_type"' in v or '"nodes"' in v):
            if "ComfyUI Node Workflow" not in confirmed_ai:
                confirmed_ai.append("ComfyUI Node Workflow (PNG chunk)")

    camera = " ".join(x for x in (str(exif_tags.get(0x010F, "")), str(exif_tags.get(0x0110, ""))) if x).strip()
    software = str(exif_tags.get(0x0131, ""))
    artist = str(exif_tags.get(0x013B, ""))
    copyright_str = str(exif_tags.get(0x8298, ""))
    desc = str(exif_tags.get(0x010E, "") or exif_tags.get(0x9C9B, ""))
    has_gps = bool(exif_tags.get("has_gps"))
    broken_ascii = "???" in f"{desc} {artist} {copyright_str} {software}"

    indirect_signals: list[str] = []
    parsed_u = urllib.parse.urlparse(image_url)
    host_low = (parsed_u.hostname or "").lower()
    if any(host_low == ph or host_low.endswith("." + ph) for ph in PLACEHOLDER_IMAGE_HOSTS):
        indirect_signals.append(f"placeholder_avatar_host:{host_low}")
    if AI_IMAGE_FILENAME_RE.search(urllib.parse.unquote(parsed_u.path or "")):
        indirect_signals.append("generator_or_uuid_filename")
    if (w, h) in AI_RAW_GEN_DIMENSIONS and not camera:
        indirect_signals.append(f"raw_ai_canvas_dimensions:{w}x{h}")

    has_any_meta = bool(exif_tags or has_xmp or has_c2pa or png_texts)
    if is_html or is_mp4_disguised:
        prov_state = "DISGUISED_OR_BROKEN"
    elif confirmed_ai:
        prov_state = "CONFIRMED_AI"
    elif has_c2pa and not c2pa_ai_source:
        prov_state = "C2PA_AUTHENTIC_OR_EDITED"
    elif has_any_meta:
        prov_state = "HAS_META"
    else:
        prov_state = "NO_META"

    return {
        "url": image_url,
        "empty": False,
        "format": fmt,
        "width": w,
        "height": h,
        "sampled_bytes": len(raw),
        "is_html_soft200": is_html,
        "is_mp4_disguised": is_mp4_disguised,
        "provenance_state": prov_state,
        "has_c2pa": has_c2pa,
        "c2pa_ai_digital_source": c2pa_ai_source,
        "has_xmp": has_xmp,
        "camera": camera,
        "software": software[:80],
        "has_gps_leak": has_gps,
        "broken_exif_ascii": broken_ascii,
        "confirmed_ai_markers": confirmed_ai,
        "indirect_signals": indirect_signals,
    }


def _parse_mp4_boxes(buf: bytes) -> dict[str, Any]:
    """Lightweight ISOBMFF / MP4 / MOV box scanner for ftyp, C2PA uuid, mvhd duration, and hdlr tracks."""
    info: dict[str, Any] = {
        "is_isobmff": False,
        "major_brand": "",
        "has_moov": False,
        "has_c2pa_uuid": False,
        "duration_s": None,
        "has_video_track": False,
        "has_audio_track": False,
    }
    if len(buf) >= 12 and buf[4:8] == b"ftyp":
        info["is_isobmff"] = True
        info["major_brand"] = buf[8:12].decode("latin1", errors="ignore").strip()

    if C2PA_JUMBF_UUID in buf:
        info["has_c2pa_uuid"] = True
    if b"moov" in buf:
        info["has_moov"] = True

    # Extract duration from mvhd box if present in buffer
    mvhd_idx = buf.find(b"mvhd")
    if mvhd_idx >= 4 and mvhd_idx + 28 <= len(buf):
        ver = buf[mvhd_idx + 4]
        try:
            if ver == 0 and mvhd_idx + 24 <= len(buf):
                timescale, duration = struct.unpack_from(">II", buf, mvhd_idx + 16)
                if timescale > 0 and duration < 0xFFFFFFFF:
                    info["duration_s"] = round(duration / timescale, 2)
            elif ver == 1 and mvhd_idx + 36 <= len(buf):
                timescale, duration = struct.unpack_from(">IQ", buf, mvhd_idx + 24)
                if timescale > 0:
                    info["duration_s"] = round(duration / timescale, 2)
        except Exception:
            pass

    # Detect handler types ('vide' and 'soun') inside hdlr boxes
    start = 0
    while True:
        h_idx = buf.find(b"hdlr", start)
        if h_idx == -1 or h_idx + 16 > len(buf):
            break
        handler_type = buf[h_idx + 12 : h_idx + 16]
        if handler_type == b"vide":
            info["has_video_track"] = True
        elif handler_type == b"soun":
            info["has_audio_track"] = True
        start = h_idx + 4

    return info


def inspect_video_bytes(head_raw: bytes, tail_raw: bytes = b"", video_url: str = "", total_bytes: int | None = None) -> dict[str, Any]:
    """Deterministic binary container forensics on bounded head (+ optional tail) HTTP Range bytes of MP4/MOV/WebM."""
    if not head_raw:
        return {"url": video_url, "empty": True, "provenance_state": "BROKEN", "confirmed_ai_markers": [], "indirect_signals": []}

    head_low = head_raw[:120].lstrip().lower()
    is_html = head_low.startswith((b"<!doctype html", b"<html", b"<head"))
    combined = head_raw + (b"\n" + tail_raw if tail_raw else b"")
    latin = combined.decode("latin1", errors="ignore")

    is_webm = head_raw[:4] == b"\x1a\x45\xdf\xa3"
    mp4_info = _parse_mp4_boxes(combined)
    fmt = "webm" if is_webm else ("mp4/isobmff" if mp4_info["is_isobmff"] else "unknown")

    has_c2pa = bool(mp4_info["has_c2pa_uuid"] or re.search(r"urn:c2pa|c2pa\.actions|c2pa\.assertions", latin, re.I))
    c2pa_ai_source = bool(AI_DIGITAL_SOURCE_RE.search(latin))

    confirmed_ai: list[str] = []
    for label, rx in CONFIRMED_AI_VIDEO_PATTERNS:
        if rx.search(latin):
            confirmed_ai.append(label)

    # WebM audio track check (TrackType 0x83 == 2 means audio in Matroska/WebM)
    has_audio = mp4_info["has_audio_track"]
    if is_webm and b"\x83\x81\x02" in combined:
        has_audio = True

    indirect_signals: list[str] = []
    parsed_u = urllib.parse.urlparse(video_url)
    if AI_VIDEO_FILENAME_RE.search(urllib.parse.unquote(parsed_u.path or "")):
        indirect_signals.append("ai_generator_or_uuid_video_filename")

    dur = mp4_info["duration_s"]
    if dur is not None and 0 < dur <= 10.5 and mp4_info["has_moov"] and not has_audio:
        indirect_signals.append(f"short_silent_clip:{dur}s_no_audio_track")

    if is_html:
        prov_state = "DISGUISED_HTML_ERROR"
    elif confirmed_ai:
        prov_state = "CONFIRMED_AI"
    elif has_c2pa and not c2pa_ai_source:
        prov_state = "C2PA_AUTHENTIC_OR_EDITED"
    elif fmt != "unknown":
        prov_state = "CLEAN_CONTAINER"
    else:
        prov_state = "UNKNOWN_BINARY"

    return {
        "url": video_url,
        "empty": False,
        "format": fmt,
        "major_brand": mp4_info["major_brand"],
        "total_bytes": total_bytes,
        "sampled_bytes": len(head_raw) + len(tail_raw),
        "duration_s": dur,
        "has_audio_track": has_audio if (mp4_info["has_moov"] or is_webm) else None,
        "is_html_soft200": is_html,
        "provenance_state": prov_state,
        "has_c2pa": has_c2pa,
        "c2pa_ai_digital_source": c2pa_ai_source,
        "confirmed_ai_markers": confirmed_ai,
        "indirect_signals": indirect_signals,
    }


def _detect_primitive_llm_svgs(html: str) -> int:
    """Count large inline <svg> diagrams inside <main>/<article> composed almost purely of primitive boxes/lines/text."""
    m_main = re.search(r"<(?:main|article)\b[^>]*>(.*?)</(?:main|article)>", html, re.I | re.S)
    scope = m_main.group(1) if m_main else html
    count = 0
    for m in re.finditer(r"<svg\b([^>]*)>(.*?)</svg>", scope, re.I | re.S):
        attrs, body = m.group(1), m.group(2)
        if len(body) < 350:
            continue
        # Check viewBox or width >= 220 so small UI icons are never flagged
        vb = re.search(r'viewBox\s*=\s*["\']\s*[\d.-]+\s+[\d.-]+\s+([\d.]+)\s+([\d.]+)', attrs, re.I)
        if not vb:
            continue
        try:
            vw, vh = float(vb.group(1)), float(vb.group(2))
        except ValueError:
            continue
        if vw < 240 or vh < 120:
            continue
        primitives = len(re.findall(r"<(?:rect|circle|ellipse|line|polygon|polyline)\b", body, re.I))
        texts = len(re.findall(r"<text\b", body, re.I))
        paths = len(re.findall(r"<path\b", body, re.I))
        if primitives >= 6 and texts >= 3 and paths <= 2:
            count += 1
    return count


def audit_site_media_provenance(
    raw_pages: list[tuple[str, str]],
    *,
    mode: str = "fast",
    allow_private: bool = False,
) -> dict[str, Any]:
    """Extract and binary-probe representative content images and videos across sampled pages."""
    max_images = 14 if mode == "full" else 8
    max_videos = 4 if mode == "full" else 3

    image_urls: list[str] = []
    video_urls: list[str] = []
    synthetic_avatar_embeds: list[str] = []
    primitive_llm_svgs = 0

    for page_url, html in raw_pages:
        if not html:
            continue
        primitive_llm_svgs += _detect_primitive_llm_svgs(html)

        # 1. og:image (attribute-order independent)
        for m_meta in re.finditer(r"<meta\b([^>]+)>", html, re.I):
            ma = m_meta.group(1)
            if re.search(r'\b(?:property|name)\s*=\s*["\'](?:og:image|twitter:image)["\']', ma, re.I):
                mc = re.search(r'\bcontent\s*=\s*["\']([^"\']+)["\']', ma, re.I)
                if mc:
                    u = urllib.parse.urljoin(page_url, mc.group(1).strip())
                    if u.startswith(("http://", "https://")) and not SKIP_UI_IMAGE_RE.search(u) and u not in image_urls:
                        image_urls.append(u)

        # 2. Content <img> src / data-src / srcset
        for m_img in re.finditer(r"<img\b([^>]+)>", html, re.I):
            tag_attrs = m_img.group(1)
            m_src = re.search(r'\b(?:data-src|src)\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|([^\s>"\']+))', tag_attrs, re.I)
            raw_s = (m_src.group(1) or m_src.group(2) or m_src.group(3) or "").strip() if m_src else ""
            if not raw_s:
                m_ss = re.search(r'\bsrcset\s*=\s*["\']([^"\']+)["\']', tag_attrs, re.I)
                if m_ss:
                    raw_s = m_ss.group(1).split(",")[0].strip().split()[0]
            if not raw_s or raw_s.startswith("data:"):
                continue
            # Skip tiny explicit 16x16 / 24x24 / 32x32 icons
            m_w = re.search(r'\bwidth\s*=\s*["\']?(\d+)', tag_attrs, re.I)
            if m_w and int(m_w.group(1)) < 64:
                continue
            full_img = urllib.parse.urljoin(page_url, raw_s)
            if full_img.startswith(("http://", "https://")) and not SKIP_UI_IMAGE_RE.search(full_img) and full_img not in image_urls:
                image_urls.append(full_img)

        # 3. <video src>, <video><source src>, and JSON-LD contentUrl (.mp4/.webm/.mov)
        for m_vid in re.finditer(r'<(?:video|source)\b[^>]*\bsrc\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|([^\s>"\']+))', html, re.I):
            vs = (m_vid.group(1) or m_vid.group(2) or m_vid.group(3) or "").strip()
            if not vs or vs.startswith(("data:", "blob:")):
                continue
            full_v = urllib.parse.urljoin(page_url, vs)
            v_path = urllib.parse.urlparse(full_v).path.lower()
            if v_path.endswith((".mp4", ".webm", ".mov", ".m4v")) and full_v not in video_urls:
                video_urls.append(full_v)

        for m_jvid in re.finditer(r'"contentUrl"\s*:\s*"(https?://[^"]+\.(?:mp4|webm|mov|m4v)(?:\?[^"]*)?)"', html, re.I):
            jv = m_jvid.group(1).strip()
            if jv not in video_urls:
                video_urls.append(jv)

        # 4. Synthetic AI avatar iframe embeds (HeyGen / Synthesia / D-ID / Colossyan)
        for m_if in re.finditer(r'<iframe\b[^>]*\bsrc\s*=\s*["\']([^"\']+)["\']', html, re.I):
            if_u = urllib.parse.urljoin(page_url, m_if.group(1).strip())
            if_host = (urllib.parse.urlparse(if_u).hostname or "").lower()
            if any(if_host == sh or if_host.endswith("." + sh) for sh in SYNTHETIC_VIDEO_EMBED_HOSTS):
                if if_u not in synthetic_avatar_embeds:
                    synthetic_avatar_embeds.append(if_u)

    sampled_images: list[dict[str, Any]] = []
    for img_u in image_urls[:max_images]:
        res = fetch_binary_range(img_u, start_byte=0, max_bytes=524_288, timeout=6.5, allow_private=allow_private)
        if res["status"] not in (200, 206) or not res["data"]:
            sampled_images.append({
                "url": img_u,
                "status": res["status"],
                "empty": True,
                "provenance_state": "HTTP_ERROR",
                "confirmed_ai_markers": [],
                "indirect_signals": [],
                "has_gps_leak": False,
                "broken_exif_ascii": False,
            })
            continue
        info = inspect_image_bytes(res["data"], image_url=img_u)
        info["status"] = res["status"]
        info["total_bytes"] = res["total_bytes"]
        sampled_images.append(info)

    sampled_videos: list[dict[str, Any]] = []
    for vid_u in video_urls[:max_videos]:
        head_res = fetch_binary_range(vid_u, start_byte=0, max_bytes=262_144, timeout=7.5, allow_private=allow_private)
        if head_res["status"] not in (200, 206) or not head_res["data"]:
            sampled_videos.append({
                "url": vid_u,
                "status": head_res["status"],
                "empty": True,
                "provenance_state": "HTTP_ERROR",
                "confirmed_ai_markers": [],
                "indirect_signals": [],
            })
            continue

        tail_bytes = b""
        tot_b = head_res["total_bytes"]
        # If MP4 moov atom wasn't in the first 256 KB and server supports Range, fetch the final 256 KB
        if (
            head_res["status"] == 206
            and tot_b
            and tot_b > 262_144
            and len(head_res["data"]) >= 12
            and head_res["data"][4:8] == b"ftyp"
            and b"moov" not in head_res["data"]
        ):
            tail_start = max(262_144, tot_b - 262_144)
            tail_res = fetch_binary_range(vid_u, start_byte=tail_start, max_bytes=262_144, timeout=6.5, allow_private=allow_private)
            if tail_res["status"] == 206 and tail_res["data"]:
                tail_bytes = tail_res["data"]

        v_info = inspect_video_bytes(head_res["data"], tail_raw=tail_bytes, video_url=vid_u, total_bytes=tot_b)
        v_info["status"] = head_res["status"]
        sampled_videos.append(v_info)

    confirmed_ai_imgs = [x for x in sampled_images if x.get("provenance_state") == "CONFIRMED_AI"]
    indirect_ai_imgs = [x for x in sampled_images if x.get("indirect_signals") and x.get("provenance_state") != "CONFIRMED_AI"]
    disguised_or_broken_imgs = [x for x in sampled_images if x.get("provenance_state") in ("DISGUISED_OR_BROKEN", "HTTP_ERROR")]
    gps_leak_imgs = [x for x in sampled_images if x.get("has_gps_leak")]
    broken_ascii_imgs = [x for x in sampled_images if x.get("broken_exif_ascii")]
    placeholder_host_imgs = [x for x in sampled_images if any(s.startswith("placeholder_avatar_host:") for s in x.get("indirect_signals", []))]

    confirmed_ai_vids = [x for x in sampled_videos if x.get("provenance_state") == "CONFIRMED_AI"]
    indirect_ai_vids = [x for x in sampled_videos if x.get("indirect_signals") and x.get("provenance_state") != "CONFIRMED_AI"]
    broken_vids = [x for x in sampled_videos if x.get("provenance_state") in ("DISGUISED_HTML_ERROR", "HTTP_ERROR")]

    return {
        "images": {
            "discovered_total": len(image_urls),
            "sampled_count": len(sampled_images),
            "confirmed_ai_count": len(confirmed_ai_imgs),
            "indirect_ai_signal_count": len(indirect_ai_imgs),
            "placeholder_host_count": len(placeholder_host_imgs),
            "disguised_or_broken_count": len(disguised_or_broken_imgs),
            "gps_leak_count": len(gps_leak_imgs),
            "broken_exif_ascii_count": len(broken_ascii_imgs),
            "primitive_llm_svg_count": primitive_llm_svgs,
            "no_meta_neutral_count": sum(1 for x in sampled_images if x.get("provenance_state") == "NO_META"),
            "c2pa_authentic_count": sum(1 for x in sampled_images if x.get("provenance_state") == "C2PA_AUTHENTIC_OR_EDITED"),
            "items": sampled_images,
        },
        "videos": {
            "discovered_total": len(video_urls),
            "sampled_count": len(sampled_videos),
            "synthetic_avatar_embeds": synthetic_avatar_embeds,
            "confirmed_ai_count": len(confirmed_ai_vids),
            "indirect_ai_signal_count": len(indirect_ai_vids),
            "broken_count": len(broken_vids),
            "c2pa_authentic_count": sum(1 for x in sampled_videos if x.get("provenance_state") == "C2PA_AUTHENTIC_OR_EDITED"),
            "items": sampled_videos,
        },
    }
