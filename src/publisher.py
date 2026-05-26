"""Instagram Graph API への投稿。

公式 Graph API は 2 段階:
  1) POST /{ig-user-id}/media          → メディアコンテナ作成（image_url + caption）
  2) POST /{ig-user-id}/media_publish  → 公開

要件:
- Instagram プロアカウント（ビジネス or クリエイター）
- Facebook ページに紐付け済み
- 長期アクセストークン（有効期限 ~60日、自動更新推奨）
- IG_USER_ID（数値）

image_url は public な HTTPS でアクセスできること。
本実装では GitHub Raw URL を想定（stock/ をリポジトリに含めない場合は
別途 Cloudflare R2 など差し替え可）。
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

import requests

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"


@dataclass
class PublishResult:
    media_id: str
    creation_id: str


class InstagramPublishError(RuntimeError):
    pass


def _post(url: str, *, params: dict, timeout: int = 30) -> dict:
    resp = requests.post(url, params=params, timeout=timeout)
    if not resp.ok:
        raise InstagramPublishError(f"{resp.status_code} {resp.text}")
    return resp.json()


def _get(url: str, *, params: dict, timeout: int = 30) -> dict:
    resp = requests.get(url, params=params, timeout=timeout)
    if not resp.ok:
        raise InstagramPublishError(f"{resp.status_code} {resp.text}")
    return resp.json()


def _wait_until_ready(
    creation_id: str,
    access_token: str,
    *,
    max_wait: int = 60,
    poll_interval: int = 3,
) -> None:
    """メディアコンテナの status_code が FINISHED になるまで待つ。

    Reels は処理に時間がかかるため、呼び出し側で max_wait を伸ばすこと。
    """
    url = f"{GRAPH_API_BASE}/{creation_id}"
    deadline = time.time() + max_wait
    while time.time() < deadline:
        data = _get(
            url,
            params={"fields": "status_code", "access_token": access_token},
        )
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise InstagramPublishError(f"container status ERROR: {data}")
        time.sleep(poll_interval)
    raise InstagramPublishError("container did not reach FINISHED in time")


def publish_photo(
    *,
    image_url: str,
    caption: str,
    ig_user_id: str | None = None,
    access_token: str | None = None,
) -> PublishResult:
    """画像 URL とキャプションを Instagram に投稿する。"""
    ig_user_id = ig_user_id or os.environ["IG_USER_ID"]
    access_token = access_token or os.environ["IG_ACCESS_TOKEN"]

    # Step 1: コンテナ作成
    container = _post(
        f"{GRAPH_API_BASE}/{ig_user_id}/media",
        params={
            "image_url": image_url,
            "caption": caption,
            "access_token": access_token,
        },
    )
    creation_id = container["id"]

    # Step 2: 準備完了を待つ（フィード画像は通常すぐ FINISHED になる）
    _wait_until_ready(creation_id, access_token)

    # Step 3: 公開
    publish = _post(
        f"{GRAPH_API_BASE}/{ig_user_id}/media_publish",
        params={
            "creation_id": creation_id,
            "access_token": access_token,
        },
    )
    return PublishResult(media_id=publish["id"], creation_id=creation_id)


def publish_reel(
    *,
    video_url: str,
    caption: str,
    share_to_feed: bool = True,
    ig_user_id: str | None = None,
    access_token: str | None = None,
) -> PublishResult:
    """Reels（動画）を Instagram に投稿する。

    リール仕様（2026時点）:
    - 推奨: 9:16 縦動画, 最長 90秒, MP4/MOV, H.264 + AAC
    - share_to_feed=True でフィードにも同時掲載
    - container 処理に 10〜60秒かかるため max_wait を伸ばす
    """
    ig_user_id = ig_user_id or os.environ["IG_USER_ID"]
    access_token = access_token or os.environ["IG_ACCESS_TOKEN"]

    # Step 1: Reels コンテナ作成
    container = _post(
        f"{GRAPH_API_BASE}/{ig_user_id}/media",
        params={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
            "access_token": access_token,
        },
    )
    creation_id = container["id"]

    # Step 2: 準備完了を待つ（動画は処理に時間がかかる）
    _wait_until_ready(creation_id, access_token, max_wait=300, poll_interval=5)

    # Step 3: 公開
    publish = _post(
        f"{GRAPH_API_BASE}/{ig_user_id}/media_publish",
        params={
            "creation_id": creation_id,
            "access_token": access_token,
        },
    )
    return PublishResult(media_id=publish["id"], creation_id=creation_id)


def build_github_raw_url(filename: str, subdir: str = "queue") -> str:
    """stock/<subdir>/<filename> を指す GitHub raw URL を組み立てる。

    subdir: "queue"（静止画）または "reels"（動画）

    GITHUB_REPOSITORY (owner/repo) と GITHUB_REF_NAME を環境変数から読む
    （GitHub Actions では自動でセットされる）。ローカル実行時は
    GH_RAW_BASE を直接渡すこともできる。
    """
    base = os.environ.get("GH_RAW_BASE")
    if base:
        return f"{base.rstrip('/')}/{subdir}/{filename}"

    repo = os.environ["GITHUB_REPOSITORY"]  # e.g. "user/anii-insta-publisher"
    ref = os.environ.get("GITHUB_REF_NAME", "main")
    return (
        f"https://raw.githubusercontent.com/{repo}/{ref}/"
        f"stock/{subdir}/{filename}"
    )
