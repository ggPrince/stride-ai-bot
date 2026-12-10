import logging
from typing import Dict, Any, Optional
from agents.scout import scout_topic
from agents.writer import write_post
from agents.visual import find_and_download_image
from agents.reviewer import review_and_refine
from database import save_draft_post, add_topic_history

logger = logging.getLogger(__name__)

def generate_full_post_pipeline(custom_instructions: str = "", specific_topic: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Yangilangan 4 ta agent konveyeri:
    1-Agent (Scout): Internetdan eng dolzarb IT/AI yangilikni topadi
    2-Agent (Writer): Rasm tavsifi (caption) uchun mos, ixcham, premium emojili post yozadi
    4-Agent (Reviewer): Grammatika, HTML va 1000 belgilik caption limitini tekshiradi
    3-Agent (Visual Curator): Maqoladan yoki internetdan 100% mos rasmiy fotosuratni topadi va yuklaydi
    """
    logger.info("1-Agent (Scout): Mavzu va yangilik izlanmoqda...")
    if specific_topic:
        topic_data = specific_topic
    else:
        topic_data = scout_topic()
        
    title = topic_data.get("title", "")
    source_url = topic_data.get("link", "")
    logger.info(f"Mavzu tanlandi: {title} (Manba: {source_url})")

    logger.info("2-Agent (Writer): Rasm captioniga mos ixcham post yozilmoqda...")
    draft_data = write_post(topic_data, custom_instructions=custom_instructions)

    logger.info("4-Agent (Reviewer): Sifat nazorati va hajm tekshiruvi...")
    reviewed_data = review_and_refine(draft_data)

    logger.info("3-Agent (Visual Curator): Rasmiy manbadan 100% mos rasm qidirilmoqda...")
    local_image_path, image_url = find_and_download_image(source_url=source_url, topic_title=title)

    # SQLite bazasiga saqlash
    post_id = save_draft_post(
        title=reviewed_data.get("title", title),
        content=reviewed_data.get("content", ""),
        image_url=image_url,
        local_image_path=local_image_path,
        source_url=source_url,
        topic=title
    )
    
    # Takrorlanmaslik uchun tarixga kiritish
    add_topic_history(
        title=title,
        source_url=source_url,
        summary=topic_data.get("summary", "")
    )

    logger.info(f"Post muvaffaqiyatli tayyorlandi! ID: {post_id}")
    return {
        "post_id": post_id,
        "title": reviewed_data.get("title"),
        "content": reviewed_data.get("content"),
        "local_image_path": local_image_path,
        "image_url": image_url,
        "score": reviewed_data.get("score"),
        "feedback": reviewed_data.get("feedback")
    }
