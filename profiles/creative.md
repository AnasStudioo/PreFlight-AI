# Domain Profile: Creative, Design & Media (`creative`)

Load this profile for UI/visual design, image/video/audio generation, motion graphics, slide decks, reels, or 3D asset production.

## 1. Visual & Style Bible
- Before generating any asset, lock a concise 5-line **Style Bible**:
  - Visual direction / mood & lighting
  - Exact color palette (primary, surface, accent, text)
  - Typography hierarchy & spacing rhythm
  - Consistency anchors (character/object/icon style)
  - Forbidden anti-patterns from `.preflight/memory.json`

## 2. Pre-Render Shot List Gate (Mandatory)
- NEVER jump straight into expensive or multi-asset generation.
- Present a numbered **Pre-Render Shot List / Asset Plan** (frame/asset #, purpose, aspect ratio, composition, caption/audio cue) and wait for the user's approval or edits first.

## 3. Platform Safe-Zones & Technical Specs
- Enforce delivery safe-zones automatically:
  - Vertical Video (`9:16` Reels/Shorts/TikTok): keep text/UI inside top 14% / bottom 20% / side 6% safe margins.
  - Landscape (`16:9` YouTube/Slides): crisp 1920×1080 hierarchy with high legibility at small preview sizes.
  - Square/Carousel (`1:1` or `4:5`): balanced focal point with generous breathing room.
- Verify required local media runtimes (e.g., `ffmpeg`, `blender`) from the scanner report before promising local rendering.
