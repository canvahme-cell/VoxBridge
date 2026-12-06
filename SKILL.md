---
name: voxbridge-voice-style-bridge
description: Extract exact clean voiceover (no voice cloning), word-level timestamps, and visual motion blueprint from a reference video URL or file for Claude Code (Remotion/FFmpeg) or Muse AI.
---

# voxbridge Voice & Style Bridge Skill

Use this skill whenever the user provides a reference video URL (YouTube, Facebook, etc.) or local video file and wants to create a new video (e.g., for a keyword or topic) using the **exact original voiceover** from that reference video.

## Rules
1. **Never generate or clone a synthetic voice** when the user wants the exact original voiceover. Always use `exact_voiceover.wav` produced by `voxbridge`.
2. Call the MCP tool `extract_voice_and_style(source, keyword, output_dir)` (or run `voxbridge extract "<source>" --keyword "<keyword>" --out "<output_dir>"`).
3. Inspect the returned `manifest.json` and `style_blueprint.json`.
4. Pass `exact_voiceover.wav` directly as the `<Audio>` source in Remotion (or audio asset in FFmpeg / Muse AI) and sync all visual cuts, kinetic captions, and animations to `timestamps.json` and `style_blueprint.json`.
