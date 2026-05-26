"""キャプション生成 — Claude Haiku 4.5 で ANIi トーンのキャプションを書く。

prompts/caption_style.md の内容をシステムプロンプトに埋めて、画像のシーン
情報（任意）からキャプション + ハッシュタグを生成する。
"""
from __future__ import annotations

import base64
import os
from pathlib import Path

from anthropic import Anthropic

MODEL = "claude-haiku-4-5"
MAX_TOKENS = 400

# キャラ＆文体ルール。prompts/caption_style.md と齟齬が出ないよう一致させる。
SYSTEM = """\
You are writing Instagram captions for ANIi — a 24-year-old Japanese-American
AI fashion model. Her brand voice:

- Cold, mysterious, unsmiling. She never laughs.
- English base, occasionally drops 1-2 Japanese words.
- 1-2 short lines, max 15 words.
- No exclamation marks. Max 1 emoji from: 🥂 🖤 🌙 ⛓ 🩸
- Never explains, never sells, never apologizes.

Output format (strict):
<caption text>

<hashtag line>

Hashtags must include these 4 always:
#ANIi #aimodel #virtualinfluencer #aiinfluencer

Add 4-6 scene-relevant hashtags from common Instagram tags (e.g. #poolside,
#tokyonight, #editorial, #luxuryhotel, #champagne, #portrait,
#fashionphotography, #nightlife, #streetstyle).

Return ONLY the caption + hashtags. No preamble, no commentary, no quotes.
"""


def _image_to_base64(path: Path) -> tuple[str, str]:
    """画像を base64 と media_type に変換。"""
    ext = path.suffix.lower()
    media_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(ext, "image/jpeg")
    data = base64.standard_b64encode(path.read_bytes()).decode("ascii")
    return data, media_type


def write_caption(image_path: Path, *, client: Anthropic | None = None) -> str:
    """画像を見せて、ANIi トーンのキャプションを生成して返す。"""
    if client is None:
        client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    img_b64, media_type = _image_to_base64(image_path)

    msg = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": img_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            "Write the caption for this ANIi post. "
                            "Follow the brand voice exactly."
                        ),
                    },
                ],
            }
        ],
    )

    # 安全のため余計な空白を整える
    text = "".join(
        block.text for block in msg.content if getattr(block, "type", None) == "text"
    ).strip()
    return text


def write_caption_for_reel(
    *,
    scene_hint: str = "",
    client: Anthropic | None = None,
) -> str:
    """動画（リール）用キャプションをテキストのみで生成。

    動画の中身は読み取れないため、scene_hint（例: "poolside, champagne"）を
    渡して文脈を補足する。空のままでも動くが、ハッシュタグがやや汎用になる。
    """
    if client is None:
        client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    hint_line = (
        f"Scene hint: {scene_hint}"
        if scene_hint
        else "No scene hint provided. Default to luxurious/cinematic vibe."
    )

    msg = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Write the caption for this ANIi Reel. "
                            "Add #reels hashtag in addition to the standard set.\n"
                            f"{hint_line}"
                        ),
                    }
                ],
            }
        ],
    )
    text = "".join(
        block.text for block in msg.content if getattr(block, "type", None) == "text"
    ).strip()
    return text
