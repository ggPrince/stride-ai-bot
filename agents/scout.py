import logging
import feedparser
import json
from typing import Dict, Any, List
from duckduckgo_search import DDGS
from database import is_topic_already_used
from agents.gemini_client import call_gemini

logger = logging.getLogger(__name__)

RSS_FEEDS = [
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.theverge.com/rss/index.xml",
    "https://feeds.arstechnica.com/arstechnica/index",
]

def fetch_rss_news() -> List[Dict[str, str]]:
    """RSS lentasidan yangiliklarni olib, filtrlash"""
    news_items = []
    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:8]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", "").strip()
                
                # HTML teglardan tozalash
                if "<" in summary and ">" in summary:
                    import re
                    summary = re.sub(r'<[^>]+>', '', summary)
                
                if title and link:
                    if not is_topic_already_used(source_url=link, title=title):
                        news_items.append({
                            "title": title,
                            "link": link,
                            "summary": summary[:400],
                            "source": feed.feed.get("title", "Tech News")
                        })
        except Exception as e:
            logger.warning(f"RSS xatosi ({feed_url}): {e}")
            continue
    return news_items

def fetch_search_news() -> List[Dict[str, str]]:
    """DuckDuckGo orqali so'nggi IT va AI yangiliklarini qidirish"""
    search_items = []
    queries = [
        "artificial intelligence breakthrough news",
        "new open source AI models tools",
        "latest tech news AI software development"
    ]
    try:
        with DDGS() as ddgs:
            for q in queries:
                results = list(ddgs.news(q, max_results=5))
                for r in results:
                    title = r.get("title", "").strip()
                    url = r.get("url", "").strip()
                    body = r.get("body", "").strip()
                    if title and url and not is_topic_already_used(source_url=url, title=title):
                        search_items.append({
                            "title": title,
                            "link": url,
                            "summary": body[:400],
                            "source": r.get("source", "Web News")
                        })
                if len(search_items) >= 6:
                    break
    except Exception as e:
        logger.warning(f"Qidiruv xatosi: {e}")
    return search_items

def scout_topic() -> Dict[str, Any]:
    """1-Agent: Mavzu va yangilik izlash. Eng dolzarb bitta mavzuni tanlab qaytaradi."""
    candidates = fetch_rss_news()
    if len(candidates) < 3:
        candidates.extend(fetch_search_news())
        
    if not candidates:
        # Fallback: Agar tarmoq xatolari bo'lsa, Gemini o'zi qiziqarli AI/IT fakt yoki yangi mavzu tanlaydi
        fallback_prompt = """IT va Sun'iy intellekt sohasi bo'yicha Telegram kanali uchun bugungi kunda eng qiziqarli, dolzarb va hayratlanarli bitta mavzu/texnologiyani taklif qil.
Javobni quyidagi JSON formatida qaytar:
{
    "title": "Mavzu sarlavhasi (inglizcha yoki o'zbekcha)",
    "summary": "Mavzu haqida qisqacha ma'lumot va faktlar",
    "link": "https://openai.com",
    "category": "AI Modellar / Dasturlash / Yangiliklar"
}"""
        response_text = call_gemini(fallback_prompt)
        try:
            cleaned = response_text.strip("```json").strip("```").strip()
            return json.loads(cleaned)
        except Exception:
            return {
                "title": "Sun'iy intellektning dasturlashdagi inqilobi",
                "summary": "AI yordamida kod yozish va avtomatlashtirish qanday qilib ishlab chiquvchilar tezligini 3 barobarga oshirmoqda.",
                "link": "https://github.com",
                "category": "AI & Coding"
            }

    # Gemini orqali eng yaxshisini tanlash
    prompt = f"""Quyidagi yangiliklar ro'yxatidan Stride AI Telegram kanali (IT, dasturlash va Sun'iy Intellekt auditoriyasi) uchun ENG QIZIQARLI, VIRAL va DIQQATNI TORTUVCHI bitta yangilikni tanla.

Nomzodlar:
{json.dumps(candidates[:8], indent=2, ensure_ascii=False)}

Tanlangan yangilikni FAQAT quyidagi JSON formatida qaytar:
{{
    "title": "Yangilikning original sarlavhasi",
    "summary": "Yangilikning asosiy tafsilotlari (qisqacha)",
    "link": "Manba havolasi",
    "category": "Kategoriya (masalan: AI Modellar, Yangiliklar, Dasturlash, Gadjetlar)"
}}"""

    response_text = call_gemini(prompt)
    try:
        cleaned = response_text.strip("```json").strip("```").strip()
        data = json.loads(cleaned)
        return data
    except Exception as e:
        logger.error(f"Scout JSON parsing xatosi: {e}, birinchi nomzod olinmoqda.")
        first = candidates[0]
        return {
            "title": first.get("title"),
            "summary": first.get("summary"),
            "link": first.get("link"),
            "category": "IT News"
        }
