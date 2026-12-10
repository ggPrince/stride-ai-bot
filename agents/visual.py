import os
import time
import logging
import io
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
from duckduckgo_search import DDGS
from config import BASE_DIR

logger = logging.getLogger(__name__)

MEDIA_DIR = BASE_DIR / "media"
MEDIA_DIR.mkdir(exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
}

def extract_og_image(source_url: str) -> str:
    """Manba maqoladan rasmiy og:image yoki twitter:image havolasini olish"""
    if not source_url or not source_url.startswith("http"):
        return ""
    try:
        resp = requests.get(source_url, headers=HEADERS, timeout=12)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            
            # 1. og:image
            og_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "og:image"})
            if og_img and og_img.get("content"):
                img_url = og_img.get("content").strip()
                if img_url.startswith("http"):
                    return img_url

            # 2. twitter:image
            tw_img = soup.find("meta", property="twitter:image") or soup.find("meta", attrs={"name": "twitter:image"})
            if tw_img and tw_img.get("content"):
                img_url = tw_img.get("content").strip()
                if img_url.startswith("http"):
                    return img_url

            # 3. Katta article image
            article_img = soup.find("article")
            if article_img:
                img = article_img.find("img")
                if img and img.get("src") and img.get("src").startswith("http"):
                    return img.get("src").strip()
    except Exception as e:
        logger.warning(f"og:image ajratishda xatolik ({source_url}): {e}")
    return ""

def search_web_image(query: str) -> str:
    """DuckDuckGo orqali mavzuga 100% mos rasmiy/sifatli surat topish"""
    clean_query = query.replace("“", "").replace("”", "").replace('"', '').strip()
    # Texnologik va sifatli qidiruv
    search_terms = [
        f"{clean_query} tech news official",
        f"{clean_query} technology",
        clean_query
    ]
    for term in search_terms:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.images(term, max_results=5))
                for r in results:
                    img_url = r.get("image")
                    # Kichik ikonka yoki gif bo'lmasligi kerak
                    width = r.get("width", 0)
                    height = r.get("height", 0)
                    if img_url and not img_url.endswith(".gif") and (width == 0 or width >= 500):
                        return img_url
        except Exception as e:
            logger.warning(f"DDG rasm qidiruvida xato ({term}): {e}")
            continue
    return ""

def find_and_download_image(source_url: str, topic_title: str) -> tuple[str, str]:
    """
    3-Agent: Post uchun internetdan 100% mos, rasmiy va sifatli rasm topish va saqlash.
    Qaytaradi: (local_file_path, image_url)
    """
    logger.info(f"3-Agent: '{topic_title}' mavzusi uchun rasmiy rasm izlanmoqda...")
    
    # 1-qadam: Maqolaning o'zidan rasmiy og:image olish
    image_url = extract_og_image(source_url)
    if image_url:
        logger.info(f"Maqolaning o'zidan rasmiy rasm topildi: {image_url}")
    else:
        # 2-qadam: DuckDuckGo orqali mavzuga mos rasmiy fotosurat qidirish
        logger.info("Maqolada rasm topilmadi, internetdan aniq mos surat qidirilmoqda...")
        image_url = search_web_image(topic_title)

    timestamp = int(time.time())
    local_file_path = MEDIA_DIR / f"official_{timestamp}.jpg"

    # Agar rasm havolasi topilgan bo'lsa, uni yuklab olib tekshirish
    if image_url:
        try:
            resp = requests.get(image_url, headers=HEADERS, timeout=15)
            if resp.status_code == 200:
                img = Image.open(io.BytesIO(resp.content))
                # RGBA yoki Palette bo'lsa, RGB ga o'tkazish
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                img.save(local_file_path, "JPEG", quality=90)
                logger.info(f"Rasmiy rasm muvaffaqiyatli saqlandi: {local_file_path} (Hajmi: {img.size})")
                return str(local_file_path), image_url
        except Exception as e:
            logger.warning(f"Topilgan rasmni yuklashda xatolik: {e}. Qayta qidirilmoqda...")

    # Zaxira: Qidiruv orqali umumiy mavzu fotosurati
    fallback_url = search_web_image(f"{topic_title[:30]} AI tech")
    if fallback_url:
        try:
            resp = requests.get(fallback_url, headers=HEADERS, timeout=15)
            if resp.status_code == 200:
                img = Image.open(io.BytesIO(resp.content))
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                img.save(local_file_path, "JPEG", quality=90)
                return str(local_file_path), fallback_url
        except Exception as e:
            logger.error(f"Zaxira rasmni yuklab bo'lmadi: {e}")

    # Agar mutlaqo topilmasa, toza texnologik fon yaratish
    img = Image.new("RGB", (1200, 675), color=(15, 23, 42))
    img.save(local_file_path, "JPEG")
    return str(local_file_path), ""
