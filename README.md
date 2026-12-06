# voxbridge — Exact Voice & Style Bridge for AI Video Agents

**voxbridge** is a 100% free, open-source pre-production engine for AI video agents (**Claude Code + Remotion**, **Muse AI**, **Antigravity**, **FFmpeg**).

Given a reference video URL (YouTube, Facebook, etc.) or local video file and a target keyword/prompt, `voxbridge`:
1. **Extracts the exact original voice** (`exact_voiceover.wav`) — stripping background music (BGM), SFX, and noise without generating/cloning a synthetic voice.
2. **Generates word-level timestamps** (`timestamps.json` & `subtitles.srt`) for frame-accurate caption and motion-graphic syncing.
3. **Extracts a Visual & Motion Style Blueprint** (`style_blueprint.json`) — aspect ratio, FPS, resolution, scene-cut pacing, and motion rhythm.
4. **Packages a ready-to-render Production Bundle** (`remotion_props.json` for Claude Code + Remotion, `muse_payload.json` for Muse AI).

---

## Install Directly from GitHub

```bash
# Core CLI + MCP Server
pip install "git+https://github.com/canvahme-cell/VoxBridge-.git"

# With REST API server (for Muse AI / web agents)
pip install "voxbridge[api] @ git+https://github.com/canvahme-cell/VoxBridge-.git"

# Optional SOTA AI backends (Demucs + faster-whisper + PySceneDetect)
pip install "voxbridge[ai] @ git+https://github.com/canvahme-cell/VoxBridge-.git"
```

---

## How AI Agents Connect & Call `voxbridge`

### 1. Claude Code / Antigravity / Cursor (MCP Server)
Connect directly from GitHub via `uvx` or local install:
```bash
claude mcp add voxbridge -- uvx --from git+https://github.com/canvahme-cell/VoxBridge- voxbridge-mcp
```
Or include `.mcp.json` in your workspace (already included in this repo).

### 2. Muse AI (Shell or HTTP API)
See the full **[Muse AI Integration Guide](docs/MUSE_AI.md)**:
- **CLI / Local Agent:** `voxbridge extract "<URL>" --keyword "<TOPIC>" --out ./bundles/muse_job` -> pass `exact_voiceover.wav` + `muse_payload.json`.
- **Cloud / Web Agent:** Run `voxbridge-api` (or `docker run -p 8000:8000 voxbridge-api`) and `POST /api/v1/extract` to receive `download_urls.voiceover` and `muse_payload`.

### 3. Universal CLI
```bash
voxbridge extract "https://www.youtube.com/watch?v=VIDEO_ID" --keyword "AI Agents" --out ./bundles/my_video
voxbridge doctor
```
