"""
AI Skin Analyzer — FastAPI Backend
"""

import os
import io
import logging
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from dotenv import load_dotenv
from PIL import Image

from .analyzer import analyze_skin
from .models import AnalysisResponse, SkinAnalysisResult

# ─────────────────────────────────────────────
#  Bootstrap
# ─────────────────────────────────────────────

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
#  App
# ─────────────────────────────────────────────

app = FastAPI(
    title="AI Skin Analyzer",
    version="1.0.0",
    description="Computer-vision powered skin analysis with dermatology-backed insights.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the React/HTML frontend from /static
STATIC_DIR = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# ─────────────────────────────────────────────
#  Config
# ─────────────────────────────────────────────

ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# ─────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health_check():
    provider = os.getenv("AI_PROVIDER", "gemini")
    return {"status": "ok", "provider": provider}


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_image(file: UploadFile = File(...)):
    # ── Validate MIME type ────────────────────
    content_type = file.content_type or ""
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{content_type}'. Upload a JPEG, PNG, or WebP image.",
        )

    # ── Read & size-check ────────────────────
    image_bytes = await file.read()
    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum allowed size is {MAX_FILE_SIZE_MB} MB.",
        )

    # ── Validate it's a real image ───────────
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.verify()
    except Exception:
        raise HTTPException(
            status_code=422,
            detail="The uploaded file does not appear to be a valid image.",
        )

    # ── Run AI analysis ──────────────────────
    try:
        raw_result = await analyze_skin(image_bytes, content_type)
        result = SkinAnalysisResult(**raw_result)
        return AnalysisResponse(success=True, data=result)

    except ValueError as exc:
        # Config errors (missing API key, bad provider)
        logger.error("Configuration error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    except Exception as exc:
        logger.exception("Analysis failed: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=(
                "The AI analysis could not be completed. "
                "Please ensure your API key is correct and the image shows a clear face."
            ),
        )
