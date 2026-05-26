# ANIi — Canonical Image Generation Prompt

画像生成（Nano Banana / Gemini 2.5 Flash Image / SDXL etc.）で使う固定プロンプト。
**顔・髪・体型は固定**、**服装・ポーズ・背景は variable** として差し替える。

## Base Prompt（英語、そのまま投入）

```
Photorealistic close-up portrait of ANIi, an adult 24-year-old Japanese-American
AI fashion model. Fair skin, vivid blue eyes, slightly high nose bridge, long
straight white-blonde hair with black balayage, smoky black eyeliner, long
lashes, deep red lipstick, gold hoop earrings, calm cold unsmiling expression.
Slender body, slim lower body, fuller bust. Small red kiss-mark tattoo on chest,
slightly tilted up to the right. Red and black manicure.

[VARIABLE: outfit]
[VARIABLE: pose]
[VARIABLE: location / lighting]

Cinematic beauty editorial lighting, photoreal, high fashion photography.
No smile, no text, no logo, no watermark.
```

## Variable Slots（例）

### Outfit
- Black elegant one-piece swimsuit
- Black silk slip dress
- White oversized blazer, nothing underneath
- Leather jacket and crop top
- Long black evening gown
- Streetwear: oversized hoodie + cargo pants

### Pose
- Leaning against pool edge, looking over shoulder
- Sitting on bar stool, holding champagne flute
- Standing by floor-to-ceiling window, city lights behind
- Lying on white silk sheets, side profile
- Walking through hotel corridor, motion blur

### Location / Lighting
- Luxury rooftop pool at night, blue water reflections, warm resort lights
- High-end hotel suite, golden hour through large window
- Tokyo street at night, neon signs, wet pavement reflection
- Private jet interior, soft cabin lighting
- Marble bathroom, soft natural light from skylight

## Reference Image
Nano Banana など reference image 対応モデルでは、`canonical_face.jpg` を
reference に渡して顔ロックする（後日 stock/reference/ に配置）。

## Negative（避ける）
- smiling, laughing, teeth showing
- cartoon, anime, illustration, 3D render
- low quality, blurry, deformed
- text, watermark, logo
- multiple people
