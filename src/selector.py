"""画像セレクタ — stock/queue/ から未投稿画像を1枚選ぶ。

ルール:
- log.json に記録された投稿済みファイル名は除外
- 残りからファイル名昇順で最古を1枚返す（生成順 = ファイル名順を想定）
- 投稿後、main.py 側で mark_posted() を呼んで log.json に追記
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov"}


def _exts_for(kind: str) -> set[str]:
    if kind == "photo":
        return IMAGE_EXTS
    if kind == "reel":
        return VIDEO_EXTS
    raise ValueError(f"unknown kind: {kind!r} (expected 'photo' or 'reel')")


@dataclass
class PickedImage:
    path: Path
    filename: str


class NoImageAvailable(Exception):
    """queue に未投稿画像がない場合に投げる。"""


def _load_log(log_path: Path) -> dict:
    if not log_path.exists():
        return {"posted": []}
    return json.loads(log_path.read_text(encoding="utf-8"))


def _save_log(log_path: Path, data: dict) -> None:
    log_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def pick_next(
    src_dir: Path, log_path: Path, *, kind: str = "photo"
) -> PickedImage:
    """src_dir から未投稿メディアを最古順で1つ返す。

    kind: "photo" → 画像、"reel" → 動画
    """
    exts = _exts_for(kind)
    log = _load_log(log_path)
    posted = {entry["filename"] for entry in log.get("posted", [])}

    candidates = sorted(
        p
        for p in src_dir.iterdir()
        if p.is_file() and p.suffix.lower() in exts and p.name not in posted
    )

    if not candidates:
        raise NoImageAvailable(
            f"投稿可能な{kind}が {src_dir} にありません。"
            "新しい素材を生成して追加してください。"
        )

    chosen = candidates[0]
    return PickedImage(path=chosen, filename=chosen.name)


def mark_posted(
    log_path: Path,
    filename: str,
    *,
    media_id: str | None = None,
    caption: str | None = None,
) -> None:
    """投稿済みとしてログに追記。"""
    log = _load_log(log_path)
    log.setdefault("posted", []).append(
        {
            "filename": filename,
            "posted_at": datetime.now(timezone.utc).isoformat(),
            "media_id": media_id,
            "caption": caption,
        }
    )
    _save_log(log_path, log)


def queue_count(src_dir: Path, log_path: Path, *, kind: str = "photo") -> int:
    """未投稿の残数（運用監視用）。"""
    exts = _exts_for(kind)
    log = _load_log(log_path)
    posted = {entry["filename"] for entry in log.get("posted", [])}
    return sum(
        1
        for p in src_dir.iterdir()
        if p.is_file() and p.suffix.lower() in exts and p.name not in posted
    )
