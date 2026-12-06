# CLAUDE.md

This repository provides **voxbridge**, a bridge tool for extracting exact clean voiceovers and visual motion blueprints from reference videos.

## Agent Instructions
- When asked to create a video using a reference link and a keyword/prompt:
  1. Run `voxbridge extract "<url_or_path>" --keyword "<keyword>" --out ./bundles/<slug>` (or call the `extract_voice_and_style` MCP tool).
  2. Use `./bundles/<slug>/exact_voiceover.wav` directly as the voiceover track — **do not** synthesize or clone a new voice.
  3. Read `./bundles/<slug>/style_blueprint.json` and `./bundles/<slug>/timestamps.json` to match the scene pacing, aspect ratio, and word-level caption timing in Remotion or FFmpeg.
  4. Use `./bundles/<slug>/remotion_props.json` if rendering with Remotion, or `./bundles/<slug>/muse_payload.json` if handing off to Muse AI.
