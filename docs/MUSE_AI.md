# Muse AI Integration Guide

This guide explains how **Muse AI** (and any cloud/web AI video agent) connects to **voxbridge** from GitHub and uses the extracted exact voiceover (`exact_voiceover.wav`) + visual motion blueprint (`muse_payload.json`).

---

## Option 1: Direct Install from GitHub (Agent / Sandbox with Shell)

If Muse AI or an orchestrating coding agent has Python/shell access, it can install `voxbridge` directly from your GitHub repository:

```bash
pip install "git+https://github.com/canvahme-cell/VoxBridge-.git"
```

Then run:
```bash
voxbridge extract "<VIDEO_URL>" --keyword "<YOUR_TOPIC>" --out ./bundles/muse_job
```

The agent then reads `./bundles/muse_job/muse_payload.json`:
- **`voiceover_asset`**: Path to `exact_voiceover.wav` (attach/upload this verbatim as the voiceover audio track — do **not** synthesize a new voice).
- **`visual_prompt`**: Ready-to-use visual direction prompt matching the reference video's aspect ratio, FPS, pacing, and caption style for your keyword.
- **`subtitles.srt` / `timestamps.json`**: Exact word-level timing for captions and scene transitions.

---

## Option 2: HTTP / REST API Mode (Cloud Muse AI / No Shell)

If Muse AI is running in a cloud/web environment without local shell access, run `voxbridge-api` (locally with a tunnel, or free on Hugging Face Spaces / Render / Docker):

```bash
pip install "voxbridge[api] @ git+https://github.com/canvahme-cell/VoxBridge-.git"
voxbridge-api
```

Or via Docker:
```bash
docker build -t voxbridge-api .
docker run -p 8000:8000 voxbridge-api
```

### API Request
`POST /api/v1/extract`
```json
{
  "source": "https://www.youtube.com/watch?v=VIDEO_ID",
  "keyword": "Future of AI"
}
```

### API Response (Highlights)
The response includes `download_urls` so Muse AI can directly fetch the clean audio and JSON payloads over HTTP:
```json
{
  "download_urls": {
    "voiceover": "https://your-host/api/v1/bundles/<slug>/exact_voiceover.wav",
    "muse_payload": "https://your-host/api/v1/bundles/<slug>/muse_payload.json",
    "style_blueprint": "https://your-host/api/v1/bundles/<slug>/style_blueprint.json",
    "subtitles": "https://your-host/api/v1/bundles/<slug>/subtitles.srt"
  }
}
```
