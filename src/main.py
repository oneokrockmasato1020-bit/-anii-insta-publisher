"""ANIi Instagram 自動投稿パイプライン.

モード:
  photo : stock/queue/  から画像を1枚 → フィード投稿
  reel  : stock/reels/  から動画を1本 → リール投稿（フィードにも掲載）

Usage:
    python -m src.main                       # photo モードで投稿
    python -m src.main --mode reel           # reel モードで投稿
    python -m src.main --dry-run             # 投稿せず、選んだ素材とキャプションだけ表示
    python -m src.main --mode reel --hint "poolside, champagne"
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

# Windows のコンソール（cp932）で絵文字を print してもクラッシュしないように UTF-8 化
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ローカル実行時のみ .env を自動ロード（GitHub Actions では env が既にセット済み）
# override=True で、シェルに空文字で存在する場合も .env の値で上書きする
try:
    from dotenv import load_dotenv

    load_dotenv(override=True)
except ImportError:
    pass

from . import caption_writer, publisher, selector

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "stock" / "queue"
REELS_DIR = ROOT / "stock" / "reels"
POSTED_DIR = ROOT / "stock" / "posted"
LOG_PATH = ROOT / "stock" / "log.json"


def _src_dir_for(mode: str) -> Path:
    return REELS_DIR if mode == "reel" else QUEUE_DIR


def _subdir_for(mode: str) -> str:
    return "reels" if mode == "reel" else "queue"


def run(mode: str = "photo", dry_run: bool = False, hint: str = "") -> int:
    src_dir = _src_dir_for(mode)

    # 1. 素材を選ぶ
    try:
        picked = selector.pick_next(src_dir, LOG_PATH, kind=mode)
    except selector.NoImageAvailable as e:
        print(f"[skip] {e}", file=sys.stderr)
        return 0

    print(f"[pick] {mode}: {picked.filename}")
    remaining = selector.queue_count(src_dir, LOG_PATH, kind=mode) - 1
    print(f"[stock] {remaining} {mode}(s) remaining after this post")

    # 2. キャプション生成
    if mode == "photo":
        caption = caption_writer.write_caption(picked.path)
    else:
        caption = caption_writer.write_caption_for_reel(scene_hint=hint)
    print("[caption]")
    print(caption)

    if dry_run:
        print("[dry-run] 投稿はスキップしました")
        return 0

    # 3. 投稿
    media_url = publisher.build_github_raw_url(
        picked.filename, subdir=_subdir_for(mode)
    )
    print(f"[upload] media_url = {media_url}")

    if mode == "photo":
        result = publisher.publish_photo(image_url=media_url, caption=caption)
    else:
        result = publisher.publish_reel(video_url=media_url, caption=caption)
    print(f"[posted] media_id = {result.media_id}")

    # 4. ログ追記 + posted/ へ移動
    selector.mark_posted(
        LOG_PATH,
        picked.filename,
        media_id=result.media_id,
        caption=caption,
    )
    POSTED_DIR.mkdir(parents=True, exist_ok=True)
    shutil.move(str(picked.path), str(POSTED_DIR / picked.filename))
    print(f"[archive] moved to {POSTED_DIR / picked.filename}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="ANIi Instagram auto-poster")
    parser.add_argument(
        "--mode",
        choices=["photo", "reel"],
        default="photo",
        help="photo: フィード画像投稿 / reel: リール（動画）投稿",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="素材選択とキャプション生成だけ行い、投稿はしない",
    )
    parser.add_argument(
        "--hint",
        default="",
        help="リール用キャプションに渡すシーンヒント（例: 'poolside, champagne'）",
    )
    args = parser.parse_args()
    return run(mode=args.mode, dry_run=args.dry_run, hint=args.hint)


if __name__ == "__main__":
    raise SystemExit(main())
