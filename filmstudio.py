"""Local-first short-film projects and a procedural, silent MP4 animatic renderer."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from .brain import Brain, _extract_json
from .project import HOME, load_settings, save_settings, slugify

STUDIO_HOME = HOME / "film-studio"
_lock = threading.RLock()
_SCENE_LIMIT = 12
_FILM_LIMIT_SECONDS = 120
_VISUAL_STYLES = frozenset({"papercraft", "noir", "neon", "storybook", "clay"})

_SYSTEM = """You are an original short-film screenwriter and visual director. Create a compact,
original screenplay and a practical shot list for a short film. Return JSON only. Avoid copying
existing films, named characters, or copyrighted dialogue. Keep every scene visually filmable.
Use concise actions, dialogue, camera moves, locations, and lighting."""

_TASK = """Create a short film from this premise:
{premise}

Requested notes: {notes}
Return JSON with this shape:
{{
  "title": "short title",
  "logline": "one sentence",
  "screenplay": "original screenplay with scene headings, action and dialogue",
  "characters": [{{"name":"...","description":"visual description"}}],
  "scenes": [
    {{"title":"...", "duration":8, "location":"...", "action":"visible action",
     "dialogue":"spoken dialogue or empty string", "camera":"camera movement",
     "lighting":"lighting and mood", "characters":["character name"]}}
  ]
}}
Create 3-8 scenes, each 3-20 seconds, with a combined runtime no longer than 120 seconds.
The screenplay should be a complete miniature story with a beginning, turning point, and ending.
Keep dialogue short enough to speak in the scene duration."""


def _scene(
    title: str,
    action: str,
    location: str,
    duration: int,
    dialogue: str = "",
    camera: str = "Slow push-in",
    lighting: str = "Warm key light with cool shadows",
    characters: list[str] | None = None,
) -> dict:
    return {
        "title": title,
        "duration": duration,
        "location": location,
        "action": action,
        "dialogue": dialogue,
        "camera": camera,
        "lighting": lighting,
        "characters": characters or [],
    }


def _starter_scenes(premise: str) -> list[dict]:
    subject = premise.strip().rstrip(".!?") or "A stranger arrives in the city"
    return [
        _scene("The arrival", f"Establish the world of {subject}. A lone figure enters the scene.",
               "Rainy city street at dusk", 6, camera="Wide establishing shot"),
        _scene("The discovery", "The protagonist notices a small detail that changes what they believe.",
               "Narrow room lit by a window", 6, dialogue="What is this doing here?",
               lighting="A narrow beam of amber light"),
        _scene("A new beginning", "The protagonist makes a choice and walks toward the light.",
               "Rooftop overlooking the waking city", 6, dialogue="Then let's begin.",
               camera="Gentle crane up", lighting="Soft sunrise rim light"),
    ]


def _validate_scene(raw: dict, index: int, names: set[str]) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"Scene {index} must be an object.")
    try:
        duration = int(raw.get("duration", 6))
    except (TypeError, ValueError):
        raise ValueError(f"Scene {index} duration must be a whole number.") from None
    if duration < 2 or duration > 30:
        raise ValueError(f"Scene {index} duration must be between 2 and 30 seconds.")

    def text(key: str, default: str = "", limit: int = 1000) -> str:
        value = raw.get(key, default)
        if not isinstance(value, str):
            raise ValueError(f"Scene {index} {key} must be text.")
        return value.strip()[:limit]

    chars = raw.get("characters", [])
    if not isinstance(chars, list):
        raise ValueError(f"Scene {index} characters must be a list.")
    return {
        "title": text("title", f"Scene {index}", 100) or f"Scene {index}",
        "duration": duration,
        "location": text("location", "Unspecified location", 200) or "Unspecified location",
        "action": text("action", "", 1200),
        "dialogue": text("dialogue", "", 600),
        "camera": text("camera", "Slow push-in", 120),
        "lighting": text("lighting", "Soft cinematic light", 200),
        "characters": [n for n in chars if isinstance(n, str) and n in names][:8],
    }


def _normalise_generated(data: dict, premise: str) -> dict:
    if not isinstance(data, dict):
        raise ValueError("The AI reply must be a JSON object.")
    characters = data.get("characters", [])
    if not isinstance(characters, list):
        raise ValueError("The AI reply's characters field must be a list.")
    cleaned_characters = []
    for item in characters[:12]:
        if not isinstance(item, dict):
            continue
        name, description = item.get("name", ""), item.get("description", "")
        if isinstance(name, str) and name.strip():
            cleaned_characters.append({
                "name": name.strip()[:80],
                "description": description.strip()[:300] if isinstance(description, str) else "",
            })
    raw_scenes = data.get("scenes", [])
    if not isinstance(raw_scenes, list) or not raw_scenes:
        raise ValueError("The AI reply did not include any scenes.")
    if len(raw_scenes) > _SCENE_LIMIT:
        raise ValueError(f"The AI returned more than {_SCENE_LIMIT} scenes.")
    names = {c["name"] for c in cleaned_characters}
    scenes = [_validate_scene(scene, i + 1, names) for i, scene in enumerate(raw_scenes)]
    if sum(s["duration"] for s in scenes) > _FILM_LIMIT_SECONDS:
        raise ValueError(f"The AI-generated film exceeds {_FILM_LIMIT_SECONDS} seconds.")
    title = data.get("title", "Untitled short film")
    screenplay = data.get("screenplay", "")
    logline = data.get("logline", "")
    if not isinstance(title, str) or not isinstance(screenplay, str) or not isinstance(logline, str):
        raise ValueError("The AI reply must include text for title, logline, and screenplay.")
    return {
        "title": title.strip()[:100] or "Untitled short film",
        "logline": logline.strip()[:500],
        "screenplay": screenplay.strip()[:30000],
        "characters": cleaned_characters,
        "scenes": scenes,
    }


def _project_dir(slug: str) -> Path:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise FileNotFoundError("Film project not found.")
    directory = STUDIO_HOME / slug
    if not (directory / "project.json").is_file():
        raise FileNotFoundError("Film project not found.")
    return directory


def create_project(title: str, premise: str) -> dict:
    title = str(title or "").strip()[:100]
    premise = str(premise or "").strip()[:2000]
    if not premise:
        raise ValueError("Add a short film premise before creating a project.")
    title = title or premise[:72]
    with _lock:
        STUDIO_HOME.mkdir(parents=True, exist_ok=True)
        base = slugify(title)
        slug, suffix = base, 2
        while (STUDIO_HOME / slug).exists():
            slug = f"{base}-{suffix}"
            suffix += 1
        directory = STUDIO_HOME / slug
        directory.mkdir()
        state = {
            "slug": slug,
            "title": title,
            "premise": premise,
            "logline": "",
            "screenplay": "",
            "visual_style": "papercraft",
            "characters": [],
            "scenes": _starter_scenes(premise),
            "created": time.time(),
            "updated": time.time(),
            "render": None,
        }
        _write(directory, state)
        return state


def _write(directory: Path, state: dict) -> None:
    temp = directory / "project.tmp"
    temp.write_text(json.dumps(state, indent=2, ensure_ascii=False), "utf-8")
    os.replace(temp, directory / "project.json")


def get_project(slug: str) -> dict:
    with _lock:
        return json.loads((_project_dir(slug) / "project.json").read_text("utf-8"))


def list_projects() -> list[dict]:
    STUDIO_HOME.mkdir(parents=True, exist_ok=True)
    items = []
    for directory in STUDIO_HOME.iterdir():
        path = directory / "project.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text("utf-8"))
            items.append({
                "slug": directory.name,
                "title": data.get("title", directory.name),
                "updated": data.get("updated", 0),
                "scenes": len(data.get("scenes", [])),
                "render": data.get("render"),
            })
        except (OSError, json.JSONDecodeError):
            continue
    return sorted(items, key=lambda x: x["updated"], reverse=True)


def update_project(slug: str, data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("Project changes must be an object.")
    with _lock:
        directory = _project_dir(slug)
        state = json.loads((directory / "project.json").read_text("utf-8"))
        invalidate_render = False
        limits = {"title": 100, "premise": 2000, "logline": 500, "screenplay": 30000}
        for field in limits:
            if field in data:
                if not isinstance(data[field], str):
                    raise ValueError(f"{field} must be text.")
                state[field] = data[field].strip()[:limits[field]]
        if "visual_style" in data:
            visual_style = data["visual_style"]
            if not isinstance(visual_style, str) or visual_style not in _VISUAL_STYLES:
                raise ValueError(f"visual_style must be one of: {', '.join(sorted(_VISUAL_STYLES))}.")
            state["visual_style"] = visual_style
        if "characters" in data:
            chars = data["characters"]
            if not isinstance(chars, list) or len(chars) > 12:
                raise ValueError("Characters must be a list with no more than 12 entries.")
            cleaned = []
            for item in chars:
                if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                    raise ValueError("Each character needs a name.")
                name = item["name"].strip()[:80]
                description = item.get("description", "")
                if not isinstance(description, str):
                    raise ValueError("Character descriptions must be text.")
                if name:
                    cleaned.append({"name": name, "description": description.strip()[:300]})
            invalidate_render = cleaned != state.get("characters", [])
            state["characters"] = cleaned
        if "scenes" in data:
            raw_scenes = data["scenes"]
            if not isinstance(raw_scenes, list) or not 1 <= len(raw_scenes) <= _SCENE_LIMIT:
                raise ValueError(f"A film must have 1-{_SCENE_LIMIT} scenes.")
            names = {c["name"] for c in state.get("characters", [])}
            scenes = [_validate_scene(scene, i + 1, names) for i, scene in enumerate(raw_scenes)]
            if sum(s["duration"] for s in scenes) > _FILM_LIMIT_SECONDS:
                raise ValueError(f"Film runtime cannot exceed {_FILM_LIMIT_SECONDS} seconds.")
            invalidate_render = invalidate_render or scenes != state.get("scenes", [])
            state["scenes"] = scenes
        state["updated"] = time.time()
        if invalidate_render:
            (directory / "film.mp4").unlink(missing_ok=True)
            state["render"] = None
        _write(directory, state)
        return state


def generate_project(slug: str, notes: str = "") -> dict:
    state = get_project(slug)
    settings = load_settings()
    if settings.get("provider") in ("manual", "offline"):
        raise ValueError("AI screenplay generation needs Groq, Gemini, or Claude selected in Settings.")
    brain = Brain(settings, on_settings=save_settings)
    prompt = _TASK.format(premise=state["premise"], notes=str(notes or "")[:2000] or "None")
    raw = _extract_json(brain.ask(_SYSTEM, prompt, max_tokens=7000))
    result = _normalise_generated(raw, state["premise"])
    return update_project(slug, result)


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


def _draw_frame(scene: dict, scene_index: int, frame_in_scene: int, frames_in_scene: int, size: tuple[int, int]):
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("The local MP4 renderer needs Pillow installed in this Python environment.") from exc

    width, height = size
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    digest = hashlib.sha256((scene.get("location", "") + scene.get("title", "")).encode()).digest()
    sky = (25 + digest[0] % 35, 29 + digest[1] % 32, 54 + digest[2] % 42)
    horizon = (183 + digest[3] % 55, 107 + digest[4] % 55, 72 + digest[5] % 50)
    progress = frame_in_scene / max(1, frames_in_scene - 1)
    for y in range(height):
        color = _mix(sky, horizon, min(1.0, y / (height * 0.94)))
        draw.line((0, y, width, y), fill=color)

    # Layered geometric cityscape gives the animatic a consistent paper-cutout look.
    horizon_y = int(height * 0.72)
    for i in range(13):
        x = i * width // 10 - (scene_index * 17 % 80) - 40
        building_w = width // 9
        building_h = height * (30 + digest[i % len(digest)] % 24) // 100
        base = (24 + i * 7 % 25, 30 + i * 5 % 26, 48 + i * 3 % 30)
        points = [(x, horizon_y), (x, horizon_y - building_h),
                  (x + building_w // 5, horizon_y - building_h - 12),
                  (x + building_w // 2, horizon_y - building_h),
                  (x + building_w, horizon_y - building_h + 5), (x + building_w, horizon_y)]
        draw.polygon(points, fill=base)
        for wx in range(x + 13, x + building_w - 8, 24):
            for wy in range(horizon_y - building_h + 20, horizon_y - 10, 28):
                if (wx + wy + i) % 3:
                    draw.rectangle((wx, wy, wx + 6, wy + 10), fill=(201, 143, 92))

    glow_x = int(width * (0.72 - 0.12 * progress))
    glow_y = int(height * 0.44)
    for radius, color in ((90, (137, 83, 68)), (56, (216, 145, 88)), (25, (250, 208, 142))):
        draw.ellipse((glow_x - radius, glow_y - radius, glow_x + radius, glow_y + radius), fill=color)
    draw.polygon([(0, horizon_y), (width, horizon_y - 8), (width, height), (0, height)],
                 fill=(32, 30, 39))
    for i in range(10):
        x = (i * 149 + scene_index * 37 + int(progress * 18)) % width
        draw.line((x, horizon_y + 12, x - 36, height), fill=(54, 46, 49), width=2)

    characters = scene.get("characters") or ["Protagonist"]
    count = min(3, max(1, len(characters)))
    for i in range(count):
        cx = int(width * (0.42 + i * 0.12 + (progress - 0.5) * 0.045))
        cy = int(height * 0.78)
        scale = 1 - i * 0.1
        head_r = int(23 * scale)
        coat = (28 + (i * 31 + digest[7]) % 45, 37 + (i * 17 + digest[8]) % 42,
                58 + (i * 23 + digest[9]) % 48)
        draw.ellipse((cx - head_r, cy - 118 * scale, cx + head_r, cy - 72 * scale), fill=(190, 143, 115))
        draw.polygon([(cx - 38 * scale, cy - 70 * scale), (cx + 38 * scale, cy - 70 * scale),
                      (cx + 56 * scale, cy + 10 * scale), (cx - 52 * scale, cy + 10 * scale)], fill=coat)
        draw.polygon([(cx - 31 * scale, cy + 5 * scale), (cx - 4 * scale, cy + 5 * scale),
                      (cx - 8 * scale, cy + 92 * scale), (cx - 35 * scale, cy + 92 * scale)], fill=(19, 22, 32))
        draw.polygon([(cx + 4 * scale, cy + 5 * scale), (cx + 31 * scale, cy + 5 * scale),
                      (cx + 39 * scale, cy + 92 * scale), (cx + 12 * scale, cy + 92 * scale)], fill=(19, 22, 32))

    # Soft film grain is deterministic so exports remain reproducible.
    for i in range(95):
        x = (i * 199 + scene_index * 47 + frame_in_scene * 3) % width
        y = (i * 313 + scene_index * 23) % height
        shade = 48 + (i * 37 % 80)
        draw.point((x, y), fill=(shade, shade, shade))
    return image


def render_mp4(slug: str) -> dict:
    state = get_project(slug)
    scenes = state.get("scenes") or []
    if not scenes:
        raise ValueError("Add at least one scene before rendering.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found. Install FFmpeg and add it to PATH to export an MP4.")

    directory = _project_dir(slug)
    output = directory / "film.mp4"
    temp_output = directory / "film-rendering.mp4"
    fps, size = 24, (1280, 720)
    runtime = sum(int(scene["duration"]) for scene in scenes)
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
        "-r", str(fps), "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "fast",
        "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temp_output),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for index, scene in enumerate(scenes):
            frame_count = int(scene["duration"]) * fps
            for frame_no in range(frame_count):
                frame = _draw_frame(scene, index, frame_no, frame_count, size)
                process.stdin.write(frame.tobytes())
        process.stdin.close()
        stderr = process.stderr.read().decode("utf-8", errors="replace")
        code = process.wait()
        process.stdout.close()
        process.stderr.close()
        if code:
            raise RuntimeError(f"FFmpeg could not create the MP4: {stderr[-1200:]}")
        os.replace(temp_output, output)
    except Exception:
        if process.poll() is None:
            process.kill()
        try:
            process.communicate()
        except ValueError:
            pass
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()
        temp_output.unlink(missing_ok=True)
        raise

    result = {
        "file": "film.mp4",
        "duration_seconds": runtime,
        "resolution": "1280x720",
        "fps": fps,
        "audio": "none — silent animatic",
        "bytes": output.stat().st_size,
        "created": time.time(),
    }
    with _lock:
        state["render"] = result
        state["updated"] = time.time()
        _write(directory, state)
    return result


def render_path(slug: str) -> Path:
    directory = _project_dir(slug)
    path = directory / "film.mp4"
    state = json.loads((directory / "project.json").read_text("utf-8"))
    if not state.get("render") or not path.is_file():
        raise FileNotFoundError("This film has not been rendered yet.")
    return path
