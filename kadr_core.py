"""Deterministic scene calculation and export for KADR.

This module deliberately has no Tk, ComfyUI, or network dependency. It is
used by the editor and can be called from a command-line render job.
"""
from __future__ import annotations
import csv, json, random, subprocess
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

FPS = 24
SCHEMA_VERSION = 1

def normalize_shot(raw: dict) -> dict:
    s = dict(raw)
    s.setdefault("schema_version", SCHEMA_VERSION)
    s.setdefault("id", s.get("name", "shot-01").lower().replace(" ", "-"))
    s.setdefault("keyframes", [])
    s.setdefault("exposure", [])
    s.setdefault("layers", [])
    s.setdefault("seconds", 4)
    s.setdefault("zoom", 0)
    s.setdefault("rain", False)
    return s

def duration_frames(shot: dict) -> int:
    return max(1, int(shot["seconds"] * FPS))

def exposure_at(shot: dict, frame_no: int) -> str | None:
    """Return the explicitly exposed image for a frame, if one exists."""
    for row in shot.get("exposure", []):
        if int(row.get("start", 0)) <= frame_no < int(row.get("end", 0)):
            return row.get("image")
    bg = shot.get("bg", "")
    if isinstance(bg, list) and bg:
        return bg[min(len(bg) - 1, frame_no * len(bg) // duration_frames(shot))]
    return bg or None

def track_exposure(track: dict, frame_no: int, total: int) -> str | None:
    """Resolve one independent visual track without touching other tracks."""
    if not track.get("visible", True):
        return None
    rows = track.get("exposure", [])
    for row in rows:
        if int(row.get("start", 0)) <= frame_no < int(row.get("end", 0)):
            return row.get("image")
    for action in track.get("keyframes", []):
        start = int(action.get("start", 0))
        end = int(action.get("end", start + 1))
        if start <= frame_no < end:
            if action.get("image"):
                return action["image"]
            poses = action.get("poses", [])
            if poses:
                pos = min(len(poses) - 1, (frame_no - start) * len(poses) // max(1, end - start))
                return poses[pos].get("image") if isinstance(poses[pos], dict) else poses[pos]
    images = track.get("images", [])
    if images:
        return images[min(len(images) - 1, frame_no * len(images) // max(1, total))]
    return track.get("image")

def shift_action(shot: dict, action_id: str, offset: int) -> dict:
    """Shift one action and its track exposure while preserving every other action."""
    changed = False
    for track in shot.get("tracks", []):
        for action in track.get("keyframes", []):
            if action.get("id") == action_id:
                start = int(action.get("start", 0)) + int(offset)
                end = int(action.get("end", start + 1)) + int(offset)
                if start < 0 or end > duration_frames(shot) or end <= start:
                    raise ValueError(f"action {action_id} does not fit in the shot")
                action["start"], action["end"] = start, end
                changed = True
    if not changed:
        raise KeyError(f"unknown action: {action_id}")
    return shot

def _paste_track(image: Image.Image, track: dict, source: str) -> None:
    path = Path(source)
    if not path.exists():
        return
    with Image.open(path) as src:
        layer = src.convert("RGBA")
        scale = float(track.get("scale", 1.0))
        layer.thumbnail((int(image.width * scale), int(image.height * scale)))
        x = int(track.get("x", (image.width - layer.width) / 2))
        y = int(track.get("y", image.height - layer.height))
        image.paste(layer, (x, y), layer)

def render_frame(shot: dict, frame_no: int, width: int = 960) -> Image.Image:
    total = duration_frames(shot)
    t = max(0, min(frame_no, total - 1)) / max(1, total)
    height = width * 9 // 16
    zoom = 1 + t * float(shot.get("zoom", 0)) / 100
    bg = exposure_at(shot, frame_no)
    if bg and Path(bg).exists():
        with Image.open(bg) as src:
            image = ImageOps.fit(src.convert("RGB"), (width, height), bleed=(1 - 1 / zoom) / 2)
    else:
        image = Image.new("RGB", (width, height), "#192038")
        draw = ImageDraw.Draw(image)
        rng = random.Random(22)
        draw.rectangle((0, height // 2, width, height), fill="#323352")
        draw.ellipse((width * .60, height * .08, width * .76, height * .38), fill="#ffe3bd")
        for x in range(0, width, 60):
            y = rng.randrange(height // 3, height * 2 // 3)
            draw.rectangle((x, y, x + 48, height), fill="#14192d")
    # Tracks are composited in declared order. The legacy actor field is kept
    # as a compatibility track for existing projects.
    tracks = list(shot.get("tracks", []))
    if shot.get("actor") and not any(t.get("id") == "actor" for t in tracks):
        tracks.append({"id": "actor", "kind": "character", "image": shot["actor"]})
    for track in tracks:
        source = track_exposure(track, frame_no, total)
        if source:
            _paste_track(image, track, source)
    if shot.get("rain"):
        draw = ImageDraw.Draw(image, "RGBA")
        rng = random.Random(7)
        for _ in range(230):
            y = (rng.random() + frame_no * .045) % 1 * height
            x = (rng.random() - y / height * .12) % 1 * width
            draw.line((x, y, x - width * .003, y + height * .04), fill=(180, 210, 255, 90))
    return image

def export_video(path: str | Path, shots: list[dict], ffmpeg: str = "ffmpeg") -> Path:
    path = Path(path)
    process = subprocess.Popen([ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", "1280x720", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                                "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE,
                               creationflags=0x08000000)
    try:
        for shot in shots:
            for frame_no in range(duration_frames(shot)):
                process.stdin.write(render_frame(shot, frame_no, 1280).tobytes())
    finally:
        process.stdin.close()
        process.wait()
    if process.returncode:
        raise RuntimeError("FFmpeg export failed")
    return path

def write_exposure_csv(path: str | Path, shots: list[dict]) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["shot_id", "frame", "track", "image", "visible", "rain", "zoom"])
        for shot in shots:
            for frame_no in range(duration_frames(shot)):
                shot_id = shot.get("id", shot.get("name", "shot"))
                writer.writerow([shot_id, frame_no, "background", exposure_at(shot, frame_no) or "procedural", True,
                                 bool(shot.get("rain")), shot.get("zoom", 0)])
                for track in shot.get("tracks", []):
                    writer.writerow([shot_id, frame_no, track.get("id", "track"),
                                     track_exposure(track, frame_no, duration_frames(shot)) or "empty",
                                     track.get("visible", True), bool(shot.get("rain")), shot.get("zoom", 0)])
    return path

def save_project(path: str | Path, shots: list[dict]) -> None:
    path = Path(path)
    path.write_text(json.dumps([normalize_shot(s) for s in shots], ensure_ascii=False, indent=2), encoding="utf-8")
