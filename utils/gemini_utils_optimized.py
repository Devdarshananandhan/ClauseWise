import os
import base64
import asyncio
from pathlib import Path
from google import genai
from google.genai import types as gtypes
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
GEMINI_TEXT_MODEL = "gemini-2.5-pro"
GEMINI_TTS_MODEL = "gemini-2.5-flash-preview-tts"

class GeminiAnalyzer:
    """Optimized Gemini analyzer with enhanced features."""
    
    @staticmethod
    async def analyze_document(doc_text: str, language: str = "english") -> dict:
        """Analyze document with language-specific prompts."""
        
        if not doc_text or not doc_text.strip():
            return {
                "summary": "Empty document",
                "key_points": [],
                "risks": [],
                "action_items": [],
                "detected_language": "unknown",
                "document_type": "Empty"
            }
        
        # Language-specific system instructions
        system_instructions = {
            "english": """You are an expert legal document analyst. Analyze the provided legal text comprehensively and provide:
1. **Summary**: Clear executive summary highlighting main purpose and implications
2. **Key Points**: 5-7 critical terms, obligations, rights, and deadlines
3. **Risks**: 3-5 specific legal, financial, or operational risks
4. **Action Items**: 3-5 concrete next steps
5. **Detected Language**: Primary language of document""",
            
            "tamil": """நீங்கள் ஒரு நிபுணர் சட்ட ஆவண பகுப்பாய்வாளர். வழங்கப்பட்ட சட்ட உரையை விரிவாக பகுப்பாய்வு செய்து வழங்கவும்:
1. **சுருக்கம்**: முக்கிய நோக்கம் மற்றும் தாக்கங்களை வலியுறுத்தும் தெளிவான சுருக்கம்
2. **முக்கிய அம்சங்கள்**: 5-7 முக்கிய விதிமுறைகள், கடமைகள், உரிமைகள் மற்றும் காலக்கெடுகள்
3. **அபாயங்கள்**: 3-5 குறிப்பிட்ட சட்ட, நிதி அல்லது செயல்பாட்டு அபாயங்கள்
4. **செயல் உருப்படிகள்**: 3-5 நடைமுறையில் உள்ள அடுத்த கட்ட நடவடிக்கைகள்
5. **கண்டறியப்பட்ட மொழி**: ஆவணத்தின் முதன்மை மொழி"""
        }
        
        schema = gtypes.Schema(
            type=gtypes.Type.OBJECT,
            properties={
                "summary": gtypes.Schema(type=gtypes.Type.STRING),
                "key_points": gtypes.Schema(type=gtypes.Type.ARRAY, items=gtypes.Schema(type=gtypes.Type.STRING)),
                "risks": gtypes.Schema(type=gtypes.Type.ARRAY, items=gtypes.Schema(type=gtypes.Type.STRING)),
                "action_items": gtypes.Schema(type=gtypes.Type.ARRAY, items=gtypes.Schema(type=gtypes.Type.STRING)),
                "detected_language": gtypes.Schema(type=gtypes.Type.STRING),
                "document_type": gtypes.Schema(type=gtypes.Type.STRING),
            },
            required=["summary", "key_points", "risks", "action_items", "detected_language", "document_type"],
        )

        try:
            res = client.models.generate_content(
                model=GEMINI_TEXT_MODEL,
                config=gtypes.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    system_instruction=system_instructions.get(language, system_instructions["english"])
                ),
                contents=[gtypes.Content(role="user", parts=[gtypes.Part.from_text(text=doc_text)])],
            )
            
            # Ensure we always return a valid dict with all required keys
            result = res.parsed or {}
            
            # Ensure all required keys exist with default values
            return {
                "summary": result.get("summary", "Analysis completed"),
                "key_points": result.get("key_points", []) or [],
                "risks": result.get("risks", []) or [],
                "action_items": result.get("action_items", []) or [],
                "detected_language": result.get("detected_language", "unknown") or "unknown",
                "document_type": result.get("document_type", "General") or "General"
            }
            
        except Exception as e:
            logger.error(f"Error in Gemini analysis: {e}")
            return {
                "summary": "Analysis failed",
                "key_points": [],
                "risks": [],
                "action_items": [],
                "detected_language": "unknown",
                "document_type": "Unknown"
            }

    @staticmethod
    async def translate_text(text: str, target_language: str, source_language: str = "auto") -> str:
        """Translate text with language-specific handling."""
        try:
            # Language mapping
            lang_mapping = {
                "tamil": "Tamil",
                "english": "English",
                "spanish": "Spanish",
                "french": "French",
                "german": "German",
                "chinese": "Chinese",
                "japanese": "Japanese"
            }
            
            target_lang = lang_mapping.get(target_language, target_language)
            
            res = client.models.generate_content(
                model=GEMINI_TEXT_MODEL,
                contents=[
                    gtypes.Content(role="user", parts=[gtypes.Part.from_text(
                        f"Translate the following text from {source_language} to {target_lang}:\n\n{text}"
                    )])
                ],
            )
            return res.text.strip()
        except Exception as e:
            logger.error(f"Error in translation: {e}")
            return "Translation failed"

    @staticmethod
    async def generate_tts(text: str, language: str = "english", voice_name: str = "Kore") -> str:
        """Generate TTS with language and voice selection."""
        try:
            # Language-specific voice mapping
            voice_mapping = {
                "english": {
                    "kore": "Kore",
                    "charon": "Charon",
                    "fenrir": "Fenrir"
                },
                "tamil": {
                    "kore": "Kore",  # Use Kore for Tamil as well
                    "charon": "Charon"
                }
            }
            
            selected_voice = voice_mapping.get(language, {}).get(voice_name.lower(), voice_name)
            
            # Ensure text is within limits
            if not text or len(text.strip()) == 0:
                return ""
            
            max_length = 4000
            if len(text) > max_length:
                text = text[:max_length] + "..."
            
            res = client.models.generate_content(
                model=GEMINI_TTS_MODEL,
                contents=text,
                config=gtypes.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=gtypes.SpeechConfig(
                        voice_config=gtypes.VoiceConfig(
                            prebuilt_voice_config=gtypes.PrebuiltVoiceConfig(voice_name=selected_voice)
                        )
                    )
                ),
            )
            
            if not res.candidates or not res.candidates[0].content.parts:
                return ""
            
            audio_part = res.candidates[0].content.parts[0]
            if not hasattr(audio_part, 'inline_data') or not audio_part.inline_data:
                return ""
            
            b64 = audio_part.inline_data.data
            pcm = base64.b64decode(b64)
            
            import uuid
            filename = f"tts_{uuid.uuid4().hex}_{selected_voice.lower()}.wav"
            outpath = Path("static/audio") / filename
            outpath.parent.mkdir(exist_ok=True)
            
            import wave
            with wave.open(str(outpath), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            
            return f"/static/audio/{filename}"
            
        except Exception as e:
            logger.error(f"TTS generation error: {e}")
            return ""
