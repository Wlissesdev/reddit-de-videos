#!/usr/bin/env python3
"""Gera lote de vídeos Reddit Story em alemão."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from bubble import render_bubble
from compose import compose_video
from tts import generate_story_tts, generate_title_tts


MAX_STORIES_FILE_BYTES = 2 * 1024 * 1024
MAX_STORY_COUNT = 100
MAX_TITLE_CHARS = 300
MAX_BODY_CHARS = 8_000
MAX_VIDEO_PIXELS = 8_294_400


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError("config.yaml deve conter um objeto YAML.")

    required = {"voice", "width", "height", "bubble", "subtitles", "video"}
    missing = required - set(config)
    if missing:
        raise ValueError(f"Configuração incompleta: {', '.join(sorted(missing))}")

    width = config["width"]
    height = config["height"]
    if not isinstance(width, int) or not isinstance(height, int):
        raise ValueError("width e height devem ser inteiros.")
    if not (320 <= width <= 2160 and 320 <= height <= 3840):
        raise ValueError("Dimensões de vídeo fora dos limites (320–2160 × 320–3840).")
    if width * height > MAX_VIDEO_PIXELS:
        raise ValueError("Resolução excede o limite de pixels para esta aplicação.")

    bubble = config["bubble"]
    subtitles = config["subtitles"]
    video = config["video"]
    if not isinstance(bubble, dict) or not isinstance(subtitles, dict) or not isinstance(video, dict):
        raise ValueError("bubble, subtitles e video devem ser objetos YAML.")

    for field, low, high in (("duration_padding", 0, 3), ("fade_out", 0, 2)):
        try:
            value = float(bubble[field])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"bubble.{field} deve ser numérico.") from exc
        if not low <= value <= high:
            raise ValueError(f"bubble.{field} fora do limite ({low}–{high}).")

    for field in ("subreddit", "username", "upvotes", "comments"):
        value = bubble.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > 100:
            raise ValueError(f"bubble.{field} deve conter texto de até 100 caracteres.")

    font_size = subtitles.get("font_size")
    margin_bottom = subtitles.get("margin_bottom")
    if not isinstance(font_size, int) or not 18 <= font_size <= 100:
        raise ValueError("subtitles.font_size deve ficar entre 18 e 100.")
    if not isinstance(margin_bottom, int) or not 0 <= margin_bottom <= 500:
        raise ValueError("subtitles.margin_bottom deve ficar entre 0 e 500.")
    if not isinstance(video.get("loop"), bool):
        raise ValueError("video.loop deve ser true ou false.")
    if not isinstance(config.get("voice"), str) or len(config["voice"]) > 40:
        raise ValueError("voice deve ser uma string curta.")

    return config


def load_stories(path: Path) -> list[dict]:
    if path.stat().st_size > MAX_STORIES_FILE_BYTES:
        raise ValueError("stories.json excede o limite de 2 MB.")

    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list) or not data:
        raise ValueError("stories.json deve ser uma lista não vazia de histórias.")
    if len(data) > MAX_STORY_COUNT:
        raise ValueError(f"O lote pode conter no máximo {MAX_STORY_COUNT} histórias.")

    validated = []
    for index, story in enumerate(data, start=1):
        if not isinstance(story, dict):
            raise ValueError(f"História {index}: cada item deve ser um objeto.")
        title = story.get("title")
        body = story.get("body")
        if not isinstance(title, str) or not title.strip() or len(title) > MAX_TITLE_CHARS:
            raise ValueError(f"História {index}: title deve ter de 1 a {MAX_TITLE_CHARS} caracteres.")
        if not isinstance(body, str) or not body.strip() or len(body) > MAX_BODY_CHARS:
            raise ValueError(f"História {index}: body deve ter de 1 a {MAX_BODY_CHARS} caracteres.")
        for field in ("subreddit", "username"):
            value = story.get(field)
            if value is not None and (not isinstance(value, str) or len(value) > 100):
                raise ValueError(f"História {index}: {field} deve conter até 100 caracteres.")
        validated.append({
            **story,
            "title": title.strip(),
            "body": body.strip(),
        })
    return validated


def process_story(
    index: int,
    story: dict,
    *,
    background_video: Path,
    output_dir: Path,
    config: dict,
) -> Path:
    work = output_dir / f"story_{index:02d}"
    work.mkdir(parents=True, exist_ok=True)

    title = story["title"].strip()
    body = story["body"].strip()
    bubble_cfg = config["bubble"]
    subreddit = story.get("subreddit", bubble_cfg["subreddit"])
    username = story.get("username", bubble_cfg["username"])

    print(f"[{index:02d}] Gerando balão Reddit...")
    bubble_png = render_bubble(
        title,
        work / "bubble.png",
        subreddit=subreddit,
        username=username,
        upvotes=bubble_cfg["upvotes"],
        comments=bubble_cfg["comments"],
    )

    voice = config["voice"]
    print(f"[{index:02d}] Gerando narração do título...")
    title_tts = generate_title_tts(title, voice, work / "title.mp3")

    print(f"[{index:02d}] Gerando narração da história + legendas...")
    story_tts = generate_story_tts(body, voice, work / "story.mp3", work / "story.srt")

    final_path = output_dir / f"video_{index:02d}.mp4"
    print(f"[{index:02d}] Montando vídeo final...")
    compose_video(
        background_video,
        bubble_png,
        title_tts.audio_path,
        story_tts.audio_path,
        story_tts.srt_path,
        final_path,
        title_duration=title_tts.duration,
        title_padding=float(bubble_cfg["duration_padding"]),
        bubble_fade_out=float(bubble_cfg["fade_out"]),
        width=int(config["width"]),
        height=int(config["height"]),
        loop_video=bool(config["video"]["loop"]),
        subtitle_font_size=int(config["subtitles"]["font_size"]),
        subtitle_margin_bottom=int(config["subtitles"]["margin_bottom"]),
    )
    print(f"[{index:02d}] Pronto: {final_path}")
    return final_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Automatiza vídeos Reddit Story em alemão")
    parser.add_argument("--video", type=Path, default=ROOT / "input" / "video.mp4", help="Vídeo de fundo")
    parser.add_argument("--stories", type=Path, default=ROOT / "input" / "stories.json", help="JSON com histórias")
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml", help="Configurações")
    parser.add_argument("--output", type=Path, default=ROOT / "output", help="Pasta de saída")
    parser.add_argument("--from", dest="from_index", type=int, default=1, help="Índice inicial (1-based)")
    parser.add_argument("--to", dest="to_index", type=int, default=0, help="Índice final (0 = todas)")
    args = parser.parse_args()

    if not args.video.exists():
        raise SystemExit(f"Vídeo não encontrado: {args.video}\nColoque seu vídeo em input/video.mp4")
    if not args.stories.exists():
        raise SystemExit(
            f"Arquivo de histórias não encontrado: {args.stories}\n"
            f"Copie input/stories.example.json para input/stories.json e edite."
        )

    config = load_config(args.config)
    stories = load_stories(args.stories)
    args.output.mkdir(parents=True, exist_ok=True)

    start = max(1, args.from_index)
    end = args.to_index if args.to_index > 0 else len(stories)
    end = min(end, len(stories))

    print(f"Processando histórias {start} a {end} de {len(stories)}...")
    for i in range(start, end + 1):
        process_story(i, stories[i - 1], background_video=args.video, output_dir=args.output, config=config)

    print("\nConcluído! Vídeos em:", args.output.resolve())


if __name__ == "__main__":
    main()
