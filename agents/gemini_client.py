import json
import time
import logging
import urllib.request
import urllib.error
from typing import Optional, Dict, Any
from config import GEMINI_API_KEYS, GEMINI_MODEL

logger = logging.getLogger(__name__)

FALLBACK_MODELS = [
    GEMINI_MODEL,
    "gemini-flash-latest",
    "gemini-3.5-flash",
    "gemini-flash-lite-latest",
    "gemini-2.5-flash-lite"
]

CURRENT_KEY_INDEX = 0

def get_current_key() -> str:
    global CURRENT_KEY_INDEX
    if not GEMINI_API_KEYS:
        raise ValueError("GEMINI_API_KEYS sozlanmagan!")
    return GEMINI_API_KEYS[CURRENT_KEY_INDEX % len(GEMINI_API_KEYS)]

def rotate_key():
    global CURRENT_KEY_INDEX
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(GEMINI_API_KEYS)
    logger.info(f"Kalit almashtirildi: yangi kalit indeksi {CURRENT_KEY_INDEX}/{len(GEMINI_API_KEYS)}")

def call_gemini(prompt: str, system_instruction: Optional[str] = None, temperature: float = 0.7) -> str:
    """Gemini API ga so'rov yuborish (avtomatik kalit rotatsiyasi va fallback modellari bilan)"""
    last_error = None

    # Barcha kalitlar va barcha modellar bo'yicha urinish
    for key_attempt in range(len(GEMINI_API_KEYS)):
        api_key = get_current_key()
        
        for model_name in FALLBACK_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            
            payload_dict: Dict[str, Any] = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": 2048,
                }
            }
            
            if system_instruction:
                payload_dict["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }
                
            payload = json.dumps(payload_dict).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            
            try:
                with urllib.request.urlopen(req, timeout=40) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    candidates = data.get("candidates", [])
                    if not candidates:
                        continue
                    
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join([p.get("text", "") for p in parts])
                    return text.strip()

            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8")
                last_error = f"{model_name} HTTP {e.code}: {err_body}"
                
                # 429 (Rate limit) bo'lsa, zaxira kalitga o'tish
                if e.code == 429:
                    logger.warning(f"Kalitda 429 limiti tugadi. Keyingi kalitga o'tilmoqda...")
                    rotate_key()
                    api_key = get_current_key()
                    break  # Keyingi kalit bilan sinash
                elif e.code == 503:
                    # 503 bo'lsa, keyingi modelga o'tish
                    logger.warning(f"{model_name} 503 band. Zaxira modelga o'tilmoqda...")
                    continue
                else:
                    break
                    
            except Exception as e:
                last_error = str(e)
                continue

    raise RuntimeError(f"Barcha Gemini kalitlari va modellari xatolik bilan tugadi: {last_error}")
