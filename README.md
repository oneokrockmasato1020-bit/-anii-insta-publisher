# insta-publisher — ANIi Instagram 自動投稿

AI モデル「ANIi」の Instagram アカウント [`@anii.ai.official`](https://instagram.com/anii.ai.official) を 1日1回 自動投稿で運用する子会社。

## 月額コスト目安

| 項目 | プラン | 月額 |
|---|---|---|
| GitHub Actions | Free (public無制限 / private 2000分) | $0 |
| Instagram Graph API | 無料 | $0 |
| Claude API | Haiku 4.5（30回/月、画像入力） | 約 $0.10〜0.30 |
| 画像生成 | Google AI Studio で手動（Nano Banana） | $0 |
| **合計** | | **$1未満** |

## アーキテクチャ

```
（手動）Google AI Studio で ANIi 画像を生成
         ↓ ダウンロード
   stock/queue/  ←  ユーザーが「使う画像」だけ厳選して投入
         ↓
   ┌─ selector.py    : 未投稿画像から1枚選ぶ
   ├─ caption_writer : Claude Haiku 4.5 で ANIi トーンのキャプション生成
   └─ publisher.py   : Instagram Graph API で投稿
         ↓
   stock/posted/  + stock/log.json
```

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `prompts/anii_persona.md` | ANIi のキャラ設定（固定要素） |
| `prompts/anii_canon_style.md` | 画像生成プロンプトテンプレ |
| `prompts/caption_style.md` | キャプション文体ルール |
| `src/selector.py` | 投稿画像の選択ロジック |
| `src/caption_writer.py` | Claude Haiku 4.5 でキャプション生成 |
| `src/publisher.py` | Instagram Graph API クライアント |
| `src/main.py` | パイプライン本体 |
| `stock/queue/` | 投稿待ち**画像**（gitに含める＝raw URLで配信） |
| `stock/reels/` | 投稿待ち**動画**（リール用） |
| `stock/posted/` | 投稿済みアーカイブ（gitignore） |
| `stock/log.json` | 投稿履歴・重複防止 |
| `prompts/reference/canonical_face.png` | 画像生成時の顔ロック用reference |
| `prompts/reference/canon_reference_sheet.png` | キャラ仕様シート |
| `.github/workflows/post.yml` | GitHub Actions cron |

## 初期ストック（投入済み）

| カテゴリ | 枚数/本 | ファイル名 |
|---|---|---|
| 静止画 | 11枚 | `anii_0001.png` 〜 `anii_0011.png` |
| リール | 2本  | `anii_reel_0001.mp4`, `anii_reel_0002.mp4` |

⚠️ `anii_reel_0002.mp4`（元 `v2_watermarked-...mp4`）は **動画生成サービスの透かしが入っている可能性** あり。
投稿前に再生確認し、透かし入りなら使わずに削除してください。

---

## セットアップ

### 1. Instagram 側の準備（一度だけ・手動）

#### 1-1. Instagram をプロアカウントに切替
- Instagram アプリ → 設定 → アカウント → プロアカウントに切替
- **クリエイター** or **ビジネス** を選ぶ（どちらでも Graph API は使える）

#### 1-2. Facebook ページを作成して連携
- Facebook で新規ページを作成（カテゴリは「アーティスト」等で可）
- Instagram アプリ → 設定 → アカウントセンター → Facebook ページとリンク

#### 1-3. Meta for Developers でアプリ作成
1. https://developers.facebook.com/ → 「マイアプリ」→ アプリを作成
2. ユースケース: **「その他」** → タイプ: **「ビジネス」**
3. 製品を追加: **Instagram Graph API**
4. 「Instagram Graph API」→「設定」→ アクセストークン生成
   - 上記 Facebook ページを選択 → 権限: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`

#### 1-4. 長期トークン（60日）に変換
短期トークンは1〜2時間で切れるので、必ず長期トークンに変換:
```bash
curl -G "https://graph.facebook.com/v21.0/oauth/access_token" \
  -d "grant_type=fb_exchange_token" \
  -d "client_id=YOUR_APP_ID" \
  -d "client_secret=YOUR_APP_SECRET" \
  -d "fb_exchange_token=SHORT_LIVED_TOKEN"
```
レスポンスの `access_token` が長期トークン（60日有効）。これを `IG_ACCESS_TOKEN` として使う。

#### 1-5. IG_USER_ID を取得
```bash
# まず自分の Facebook ページ一覧を取得
curl "https://graph.facebook.com/v21.0/me/accounts?access_token=LONG_LIVED_TOKEN"

# 出てきた page id を使って、紐付いた Instagram Business Account の id を取得
curl "https://graph.facebook.com/v21.0/PAGE_ID?fields=instagram_business_account&access_token=LONG_LIVED_TOKEN"
```
返ってきた `instagram_business_account.id`（17桁の数値）が `IG_USER_ID`。

### 2. リポジトリ準備

このプロジェクトは **public GitHub repository** として運用します（Instagram Graph API が
画像/動画の raw URL を取りに来るため、認証なしでアクセスできる必要があります）。

```bash
cd /c/Users/User/Desktop/anii-insta-publisher
git init -b main
git add .
git commit -m "init: ANIi Instagram auto-poster"

# GitHub Web で空の public リポジトリを作成（リポジトリ名: anii-insta-publisher）
# https://github.com/new

git remote add origin https://github.com/<YOUR_USERNAME>/anii-insta-publisher.git
git push -u origin main
```

> 📝 戦略書や他プロジェクトを含む `ai-company` 本体は別途 private のまま運用してください。
> このリポジトリには ANIi の画像生成プロンプトとストック画像しか含まれず、
> 競合に見られて困る情報はありません。

### 3. GitHub Secrets を登録

リポジトリの Settings → Secrets and variables → Actions → New repository secret:
- `ANTHROPIC_API_KEY`
- `IG_ACCESS_TOKEN`（長期トークン）
- `IG_USER_ID`

### 4. ローカルで dry-run

```bash
cd anii-insta-publisher
python -m venv .venv
.venv\Scripts\activate              # Windows PowerShell
pip install -r requirements.txt
copy .env.example .env              # .env を編集してキー記入

# テスト用画像を1枚入れる
copy test.jpg stock\queue\

# 投稿せず、選んだ画像とキャプションだけ確認
python -m src.main --dry-run
```

### 5. 本番投稿テスト

```bash
# 画像（フィード）
python -m src.main

# リール（動画）— 初回は dry-run でキャプション確認推奨
python -m src.main --mode reel --dry-run
python -m src.main --mode reel --hint "poolside, champagne"
```
Instagram アプリを開いて投稿されたか確認。

### 6. 自動化開始

`.github/workflows/post.yml` を push すれば、毎日 19:00 JST に自動投稿開始。
デフォルトは photo モード。リールを自動化したい場合は workflow を複製して
`--mode reel` を渡すジョブを別 cron で追加してください（例: 週1木曜20:00）。

---

## 運用フロー

### 画像生成（週次・手動）

1. https://aistudio.google.com/ → Nano Banana (Gemini 2.5 Flash Image)
2. `prompts/anii_canon_style.md` の base prompt を貼り付け
3. `[VARIABLE: outfit]` `[VARIABLE: pose]` `[VARIABLE: location]` を差し替えながら大量生成
4. reference image に `prompts/reference/canonical_face.png` を渡して顔ロック
5. 出来の良いものだけ `stock/queue/` に投入（連番ファイル名推奨: `anii_0012.png`, `anii_0013.png`, ...）
6. git commit + push

### リール生成（不定期・手動）

1. Vidu / Runway / Kling など動画生成サービスで、静止画を i2v（image-to-video）
2. 出力された .mp4 を `stock/reels/` へ `anii_reel_0003.mp4` のように連番で配置
3. **透かしチェック**: 無料プランの動画ツールは透かしが入ることがある。投稿前に必ず再生確認
4. git commit + push

### 残量モニタ

```python
# Python から
from pathlib import Path
from src.selector import queue_count

root = Path(".")
print("photo:", queue_count(root / "stock/queue", root / "stock/log.json", kind="photo"))
print("reel :", queue_count(root / "stock/reels", root / "stock/log.json", kind="reel"))
```
photo が5枚を切ったら次の生成バッチを回す、というルールで運用。
reel は週1ペースなら2本以上キープ。

### トークン更新（60日に1回）

長期トークンは 60日で切れる。期限7日前くらいに同じ手順 (1-4) で再生成して
`IG_ACCESS_TOKEN` の Secret を更新。

将来的に自動更新したい場合は別途リフレッシュスクリプトを追加。

---

## 注意・運用ルール

- **AI開示**: Instagram プロフィール bio に `AI model · all images generated` を明記。
- **Meta規約**: 過度な裸体・性的コンテンツは即BAN。水着・下着のファッション写真までが安全圏。
- **投稿頻度**: 1日1回が上限の目安。複数回投稿はエンゲージメント低下＋スパム判定リスク。
- **コメント/DM自動化**: Graph API では制限が厳しい上、規約違反リスク大。本プロジェクトでは扱わない。
- **画像のリポジトリ肥大化**: queue が肥大化したら、別ホスティング（R2等）に移行し `publisher.build_github_raw_url()` を差し替える。
