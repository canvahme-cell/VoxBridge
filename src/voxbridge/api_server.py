"""Optional FastAPI server for Muse AI, n8n, and remote web agents."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from voxbridge.core.pipeline import run_extraction_pipeline

BUNDLES_ROOT = Path("./bundles").resolve()


def _safe_bundle_slug(source: str, custom_name: str | None = None) -> str:
    if custom_name:
        cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", custom_name).strip("_")
        if cleaned:
            return cleaned
    return hashlib.sha256(source.strip().encode("utf-8")).hexdigest()[:12]


def create_app() -> Any:
    try:
        from fastapi import FastAPI, HTTPException, Request
        from fastapi.responses import FileResponse
        from pydantic import BaseModel
    except ImportError as exc:
        raise RuntimeError(
            "FastAPI is not installed. Run `pip install -e '.[api]'` to enable voxbridge-api."
        ) from exc

    BUNDLES_ROOT.mkdir(parents=True, exist_ok=True)
    api = FastAPI(
        title="voxbridge API",
        description="Exact Voice Extraction & Visual Style Blueprint API for Muse AI and Web Agents.",
        version="0.1.0",
    )

    class ExtractRequest(BaseModel):
        source: str
        keyword: str | None = None
        bundle_name: str | None = None
        whisper_model: str = "base"
        prefer_demucs: bool = True

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.post("/api/v1/extract")
    def extract_endpoint(req: ExtractRequest, request: Request) -> dict[str, Any]:
        slug = _safe_bundle_slug(req.source, req.bundle_name)
        out_dir = (BUNDLES_ROOT / slug).resolve()

        manifest = run_extraction_pipeline(
            source=req.source,
            output_dir=out_dir,
            keyword=req.keyword,
            whisper_model=req.whisper_model,
            prefer_demucs=req.prefer_demucs,
        )
        data = manifest.model_dump()
        base_url = str(request.base_url).rstrip("/")
        data["download_urls"] = {
            "voiceover": f"{base_url}/api/v1/bundles/{slug}/exact_voiceover.wav",
            "timestamps": f"{base_url}/api/v1/bundles/{slug}/timestamps.json",
            "subtitles": f"{base_url}/api/v1/bundles/{slug}/subtitles.srt",
            "style_blueprint": f"{base_url}/api/v1/bundles/{slug}/style_blueprint.json",
            "muse_payload": f"{base_url}/api/v1/bundles/{slug}/muse_payload.json",
            "remotion_props": f"{base_url}/api/v1/bundles/{slug}/remotion_props.json",
        }
        return data

    @api.get("/api/v1/bundles/{slug}/{filename}")
    def download_bundle_file(slug: str, filename: str) -> FileResponse:
        safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "", slug)
        safe_file = Path(filename).name
        target = (BUNDLES_ROOT / safe_slug / safe_file).resolve()
        if not str(target).startswith(str(BUNDLES_ROOT)) or not target.is_file():
            raise HTTPException(status_code=404, detail="Bundle file not found")
        return FileResponse(path=target, filename=safe_file)

    return api


def main() -> None:
    import uvicorn

    uvicorn.run(create_app(), host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
