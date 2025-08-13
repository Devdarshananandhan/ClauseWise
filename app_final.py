from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import List, Optional
import os
import logging

load_dotenv()

from utils.pdf_utils_optimized import PDFProcessor
from utils.gemini_utils_optimized import GeminiAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Legal Document Analyzer (Optimized)", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

class AnalyzeResponse(BaseModel):
    granite_doc_type: str
    detected_language: Optional[str]
    summary: str
    key_points: List[str]
    risks: List[str]
    action_items: List[str]
    translation: Optional[str] = None
    tts_path: Optional[str] = None
    document_type: str

@app.get("/", response_class=HTMLResponse)
async def home(request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    file: UploadFile = File(...),
    translate_to: Optional[str] = Form(None),
    tts: Optional[bool] = Form(False),
    tts_voice: Optional[str] = Form("Kore"),
    language: Optional[str] = Form("english")
):
    try:
        data = await file.read()
        if file.filename.lower().endswith(".pdf"):
            text = await PDFProcessor.extract_text_chunked(data)
        else:
            text = data.decode(errors="ignore")
        if not text.strip():
            raise HTTPException(status_code=400, detail="No extractable text.")
        analysis = await GeminiAnalyzer.analyze_document(text, language)
        translation = None
        if translate_to:
            translation = await GeminiAnalyzer.translate_text(
                analysis.get("summary", "") + "\n" + "\n".join(analysis.get("key_points", [])),
                translate_to
            )
        tts_path = None
        if tts:
            tts_path = await GeminiAnalyzer.generate_tts(
                analysis["summary"],
                language,
                tts_voice
            )
        return AnalyzeResponse(
            granite_doc_type=analysis["document_type"],
            detected_language=analysis.get("detected_language"),
            summary=analysis["summary"],
            key_points=analysis["key_points"],
            risks=analysis["risks"],
            action_items=analysis["action_items"],
            translation=translation,
            tts_path=tts_path,
            document_type=analysis["document_type"]
        )
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/tts")
async def tts_endpoint(
    text: str = Form(...), 
    voice: Optional[str] = Form("Kore"), 
    language: Optional[str] = Form("english")
):
    try:
        path = await GeminiAnalyzer.generate_tts(text, language, voice)
        return FileResponse(path, media_type="audio/wav", filename=os.path.basename(path))
    except Exception as e:
        logger.error(f"TTS error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "Optimized Legal Document Analyzer is running!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, port=8000)
