# viral-pakuri

**User-tailored deep research, statistical outlier detection, and shot-by-shot visual/hook reverse-engineering ("pakuri") for YouTube, Reddit, and X — built as a local-first CLI, MCP Server, and Web Dissection Studio.**

Most viral tools are split cleanly in half:
- **Social research & outlier tools** stop at titles, thumbnails, and transcripts (zero framing, person placement, lighting, or color-grade extraction).
- **Video breakdown tools** (`rea-video`, `dissect`, `editast`) excel at local clip forensics, but have zero upstream cross-platform discovery or statistical outlier detection.

`viral-pakuri` bridges both halves in one local-first, BYO-key pipeline:
1. **Multi-Round Deep Research (`YouTube` + `Reddit` + `X`)**: Decomposes your product promotion brief into multi-angle queries (direct niche, adjacent viral, audience pain points, aesthetic formats) + Round 2 snowball queries, using direct keyless adapters out of the box (plus optional BYO API keys).
2. **Dual Statistical Outlier + Top-Performer Scoring**: Computes separate Shorts vs. long-form channel-median ratios, `Viral Score = clamp(0, 100, 50 + 25·log₂(ratio))`, multi-signal engagement ratios, modified z-scores (MAD), follower leverage (`views / followers`), and non-replicable spike filtering (giveaways/breaking news/drama), combined with semantic intent-fit scoring.
3. **Two-Stage Video Dissection (`VIDEO.md` + `editast` + `timeline.json`)**:
   - **Stage 1 (Zero-API-Cost Local CV/Audio)**: Runs [`editast`](https://github.com/Pranav-Conova/video-reverse-engineer) (beat grid, BPM, cut-on-beat ratio, inferred edit rules, FCPXML export), [`PySceneDetect`](https://github.com/Breakthrough/PySceneDetect), OpenCV optical flow (camera pan/tilt/zoom/handheld/whip), Haar/HOG person & face placement (shot scale, rule-of-thirds score, headroom, caption safe zone), K-means color palette, lighting classification, and Rec.709 brightness curves. Automatically invokes [`rea-video`](https://github.com/JuneYaooo/rea-video) when installed.
   - **Stage 2 (Targeted Vision LLM)**: Sends compact 0–3s hook contact sheets + timeline sheets (85–95% fewer tokens than raw video ingestion) to extract hook psychology, visual-audio delta, narrative arc, constants to copy, and variables to swap.
   - **Official `videomd: 1` Output**: Emits spec-compliant `VIDEO.md` layered packages verified with [`videomd.check()`](https://github.com/ReaVideoLab/videomd).
4. **Hook Lab & Promo Pakuri Blueprint**: Synthesizes cross-video `formula.md`, 6 shootable 0–3s hook variants (exact spoken line, on-screen text, person placement, camera motion, hex color tokens, audio cues), a shot-by-shot storyboard (`promo-blueprint.md`), and platform-specific cut adaptations for YouTube Shorts, X, and Reddit.

---

## Architecture

```mermaid
flowchart LR
  Brief["Promo Intent Brief"] --> Plan["Multi-Angle Research Planner"]
  Plan --> YT["YouTube Direct Adapter\n(Keyless Innertube + optional Data API v3)"]
  Plan --> RD["Reddit Direct Adapter\n(Public JSON / OAuth / Web+oEmbed)"]
  Plan --> X["X Direct Adapter\n(Keyless Web+FxTwitter / twitterapi.io / v2)"]
  YT & RD & X --> Score["Outlier + Top Performer Engine\n(Channel Medians · Viral Score · Mod-Z · Intent Fit)"]
  Score --> Snowball["Round 2 Snowball Queries"]
  Snowball --> Shortlist["Top 3–5 Outliers & Winners"]
  Shortlist --> Stage1["Stage 1 Local CV\neditast · PySceneDetect · OpenCV\n(Cuts · Motion · Person Framing · Palette)"]
  Stage1 --> Stage2["Stage 2 Targeted VLM\n(0–3s Hook Sheet + Timeline Sheet)"]
  Stage2 --> VideoMD["Official VIDEO.md (videomd: 1)\n+ timeline.json + edit.json + FCPXML"]
  VideoMD --> Synth["Hook Lab & Pakuri Synthesizer\nformula.md · promo-blueprint.md"]
  Synth --> Interfaces["CLI · MCP Server (stdio/HTTP) · Web Studio"]
```

---

## Quickstart

### Prerequisites
- Python `>= 3.11` and [`uv`](https://docs.astral.sh/uv/)
- `ffmpeg` and `ffprobe` on `PATH` (or `~/.local/bin/`)

### Install

```bash
git clone https://github.com/minsing-jin/viral-pakuri.git
cd viral-pakuri
uv sync
cp .env.example .env
```

Optional: install `rea-video` for extra shot forensics:
```bash
uv sync --extra rea
```

### Configuration (`.env`)

`viral-pakuri` works **without platform API keys** (keyless YouTube Innertube, Reddit public/oEmbed, X web+FxTwitter). Add BYO keys in `.env` to unlock VLM semantics and higher quotas:

| Variable | Purpose | Required? |
|---|---|---|
| `OPENROUTER_API_KEY` (or `OPENAI_API_KEY` / `GEMINI_API_KEY`) | Intent planning, semantic fit, VLM video teardown, Hook Lab | Recommended (falls back to offline CV/heuristics without it) |
| `PAKURI_LLM_MODEL` / `PAKURI_VLM_MODEL` | Default: `google/gemini-4-neon` | Optional |
| `YOUTUBE_API_KEY` | Enriches likes/comments/subscriber counts via YouTube Data API v3 | Optional |
| `TWITTERAPI_IO_KEY` or `X_BEARER_TOKEN` | Native high-volume X search with follower counts & video URLs | Optional |
| `REDDIT_CLIENT_ID` & `REDDIT_CLIENT_SECRET` | Official Reddit OAuth for native upvote/comment & subreddit baselines | Optional |

---

## Usage

### 1. CLI

```bash
# Multi-round deep research across YouTube, Reddit, and X
uv run viral-pakuri research \
  --product "YourProduct" \
  --summary "What it does and why people stop scrolling" \
  --audience "indie founders, AI builders" \
  --goal "viral launch video and signups" \
  --platforms "youtube,reddit,x" \
  --rounds 2

# Dissect any video URL or local video file into VIDEO.md + timeline.json + editast + FCPXML
uv run viral-pakuri dissect "https://www.youtube.com/shorts/..." --title "my-outlier-ref"

# Generate 6 shootable 0–3s Hook Variants grounded in measured video telemetry
uv run viral-pakuri hooks \
  --product "YourProduct" \
  --summary "What it does" \
  --run-id res-... \
  --dissections my-outlier-ref

# Build full Pakuri Blueprint (formula.md + promo-blueprint.md + storyboard)
uv run viral-pakuri pakuri \
  --product "YourProduct" \
  --summary "What it does" \
  --run-id res-... \
  --dissections my-outlier-ref
```

### 2. Web Dissection Studio & Hook Builder

```bash
uv run viral-pakuri serve --host 0.0.0.0 --port 8765
```
Open `http://localhost:8765` (or your Tailscale IP on port `8765`):
- **Tab 1 — Deep Research & Outliers**: Submit a promotion brief, inspect multi-round queries and pain points, filter statistical outliers vs. top performers, and click **Dissect →** on any video.
- **Tab 2 — Video Dissection Studio**: Inspect 0–3s hook contact sheets, brightness curves, clickable color palette tokens, interactive **Rule-of-Thirds / Face & Person Placement / Caption Safe Zone** overlays on every shot keyframe, and browse official `VIDEO.md` layers + download `timeline.json` / `edit.json` / `FCPXML`.
- **Tab 3 — Hook Lab & Pakuri Blueprint**: Mix research runs + dissected videos to generate shootable 0–3s hook variants, a shot-by-shot storyboard, and exportable `formula.md` / `promo-blueprint.md`.

### 3. MCP Server (Claude Code, Codex, Cursor, omp)

Run over `stdio` (default) or `streamable-http`:
```bash
uv run viral-pakuri mcp --transport stdio
# or
uv run viral-pakuri mcp --transport streamable-http --host 127.0.0.1 --port 8766
```

Example MCP config (`.mcp.json` / Claude Code / Codex):
```json
{
  "mcpServers": {
    "viral-pakuri": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/viral-pakuri", "viral-pakuri-mcp"]
    }
  }
}
```

Exposed MCP tools:
- `deep_research` — Multi-round YouTube/Reddit/X discovery + statistical outlier & top-performer ranking
- `dissect_video` — Full 2-stage CV + VLM teardown into official `VIDEO.md` (`videomd: 1`) + `editast` + `timeline.json`
- `read_videomd_layer` — Token-efficient progressive reader (`VIDEO.md`, `timeline`, `content`, `look`, `sound`, `pakuri`, `shot`)
- `generate_hooks` — 0–3s shootable promotional hook variants with framing, camera, color, and audio cues
- `build_pakuri_blueprint` — Complete `formula.md` + `promo-blueprint.md` + shot-by-shot storyboard
- `list_workspace_artifacts` — Inspect saved research runs, dissections, and blueprints

---


### 4. Agent Plugin Install (Claude Code & Codex)

This repo ships native MCP plugin manifests (, , , ) — no standalone skill boilerplate required:

- **Claude Code**:
  Adding marketplace…
Installing plugin "viral-pakuri"...
- **Codex / Cursor / omp** (direct MCP):
  Added stdio MCP server viral-pakuri with command: uv run --directory /path/to/viral-pakuri viral-pakuri-mcp to local config
File modified: /home/gajet/.claude.json [project: /home/gajet/viral-pakuri]

---

## Built On & Inspired By Open Source

`viral-pakuri` directly depends on or integrates patterns from outstanding open-source projects:
- **[`JuneYaooo/rea-video`](https://github.com/JuneYaooo/rea-video)** & **[`ReaVideoLab/videomd`](https://github.com/ReaVideoLab/videomd)** (Apache-2.0) — Official `videomd: 1` layered video breakdown spec & validator.
- **[`Pranav-Conova/video-reverse-engineer` (`editast`)](https://github.com/Pranav-Conova/video-reverse-engineer)** (MIT) — Pure-CPU Edit AST, beat/BPM sync, inferred edit rules, and FCPXML export.
- **[`0xpratzyy/dissect`](https://github.com/0xpratzyy/dissect)** (MIT) — Frame-accurate `timeline.json`, Rec.709 brightness curves, hook contact sheets, and cross-video `formula.md` pattern.
- **[`jindratilk/youtube-research-mcp`](https://github.com/jindratilk/youtube-research-mcp)** (MIT) & **[`codelasak/openoutlier`](https://github.com/codelasak/openoutlier)** (MIT) — Keyless YouTube Innertube discovery, separate Shorts/long-form channel medians, and log-normalized Viral Score.
- **[`Breakthrough/PySceneDetect`](https://github.com/Breakthrough/PySceneDetect)** (BSD-3-Clause) & **[`yt-dlp`](https://github.com/yt-dlp/yt-dlp)** (Unlicense).

## License

MIT — see `LICENSE`.
