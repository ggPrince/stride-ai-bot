import sqlite3
import datetime
from typing import Optional, List, Dict, Any
from config import DATABASE_PATH

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Posts table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        content TEXT NOT NULL,
        image_url TEXT,
        local_image_path TEXT,
        source_url TEXT,
        topic TEXT,
        status TEXT DEFAULT 'pending', -- pending, approved, rejected, published
        admin_message_id INTEGER,
        channel_message_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        published_at TIMESTAMP
    )
    """)
    
    # Topic / News history table to prevent duplicates
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS topics_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        source_url TEXT UNIQUE,
        summary TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    
    # Custom / Premium Emojis table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS custom_emojis (
        emoji_id TEXT PRIMARY KEY,
        fallback_char TEXT DEFAULT '⚡️',
        category TEXT DEFAULT 'general',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Auto-seed verified emojis if empty
    cursor.execute("SELECT COUNT(*) FROM custom_emojis")
    if cursor.fetchone()[0] < 10:
        default_emojis = [
            ("5433903768615790484", "🧠", "header_ai"),
            ("5244837092042750681", "📈", "header_trend"),
            ("5363867128489323430", "🔥", "header_fire"),
            ("5415803084213329506", "💥", "header_blast"),
            ("5321060112868056372", "💻", "header_code"),
            ("5251489485283140234", "✈️", "header_telegram"),
            ("5436240965264226153", "🌐", "header_web"),
            ("5273805757396031980", "✅", "bullet_check"),
            ("5316653334688446735", "✅", "bullet_green_check"),
            ("5273849153745592110", "😈", "bullet_devil"),
            ("4992752147041878773", "🖥", "bullet_desktop"),
            ("4985519258906657477", "🖥", "bullet_desktop"),
            ("5442988938706823136", "💫", "bullet_star"),
            ("5379932110062629707", "💸", "bullet_money"),
            ("5370810157871667232", "😱", "bullet_shock"),
            ("5258247264136082007", "🫴", "bullet_takeaway"),
            ("5319119947291440757", "🦶", "bullet_step"),
            ("5818813162815753343", "👨‍💻", "bullet_dev"),
            ("5819154994967874788", "🧑‍💻", "bullet_coder"),
            ("5294482451513484911", "📒", "bullet_notes"),
            ("5442983582882601962", "🗿", "bullet_sigma"),
            ("5442912415274510645", "🔗", "bullet_link"),
            ("5084960086955131630", "⌨️", "bullet_keyboard"),
            ("5470177992950946662", "👇", "interactive_down"),
            ("5819167501912640906", "❔", "interactive_question"),
            ("5359760504099182963", "💀", "footer_skull"),
            ("5318987567809443875", "☑️", "footer_verified"),
            ("5316643215745498571", "💜", "reaction_heart"),
            ("5316798307014556036", "👻", "reaction_ghost"),
            ("5316990468146346495", "💙", "reaction_blue_heart"),
            ("5316994101688677895", "🐾", "reaction_paw"),
            ("5323442290708985472", "©", "bullet_copyright"),
            ("5229177516727478228", "©️", "bullet_copyright")
        ]
        cursor.executemany("""
            INSERT OR REPLACE INTO custom_emojis (emoji_id, fallback_char, category)
            VALUES (?, ?, ?)
        """, default_emojis)

    conn.commit()
    conn.close()

def save_custom_emoji(emoji_id: str, fallback_char: str = "⚡️", category: str = "general"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO custom_emojis (emoji_id, fallback_char, category)
        VALUES (?, ?, ?)
    """, (emoji_id, fallback_char, category))
    conn.commit()
    conn.close()

def get_all_custom_emojis():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT emoji_id, fallback_char, category FROM custom_emojis")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def is_topic_already_used(source_url: str = None, title: str = None) -> bool:
    """Tekshiradi: Ushbu mavzu yoki havola oldin yoritilganmi?"""
    conn = get_db()
    cursor = conn.cursor()
    
    if source_url:
        cursor.execute("SELECT 1 FROM topics_history WHERE source_url = ?", (source_url,))
        if cursor.fetchone():
            conn.close()
            return True
            
    if title:
        # Title o'xshashligini tekshirish
        cursor.execute("SELECT 1 FROM topics_history WHERE title LIKE ?", (f"%{title[:30]}%",))
        if cursor.fetchone():
            conn.close()
            return True
            
    conn.close()
    return False

def add_topic_history(title: str, source_url: Optional[str] = None, summary: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO topics_history (title, source_url, summary)
        VALUES (?, ?, ?)
    """, (title, source_url or "", summary or ""))
    conn.commit()
    conn.close()

def save_draft_post(title: str, content: str, image_url: str, local_image_path: str = "", source_url: str = "", topic: str = "") -> int:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO posts (title, content, image_url, local_image_path, source_url, topic, status)
        VALUES (?, ?, ?, ?, ?, ?, 'pending')
    """, (title, content, image_url, local_image_path, source_url, topic))
    post_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return post_id

def update_post_admin_message(post_id: int, admin_message_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE posts SET admin_message_id = ? WHERE id = ?", (admin_message_id, post_id))
    conn.commit()
    conn.close()

def get_post_by_id(post_id: int) -> Optional[Dict[str, Any]]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def update_post_status(post_id: int, status: str, channel_message_id: Optional[int] = None):
    conn = get_db()
    cursor = conn.cursor()
    now = datetime.datetime.now().isoformat() if status == 'published' else None
    if channel_message_id:
        cursor.execute("UPDATE posts SET status = ?, channel_message_id = ?, published_at = ? WHERE id = ?", (status, channel_message_id, now, post_id))
    else:
        cursor.execute("UPDATE posts SET status = ? WHERE id = ?", (status, post_id))
    conn.commit()
    conn.close()

def update_post_content(post_id: int, new_content: str, new_image_url: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    if new_image_url:
        cursor.execute("UPDATE posts SET content = ?, image_url = ? WHERE id = ?", (new_content, new_image_url, post_id))
    else:
        cursor.execute("UPDATE posts SET content = ? WHERE id = ?", (new_content, post_id))
    conn.commit()
    conn.close()

def get_recent_posts(limit: int = 10) -> List[Dict[str, Any]]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Initialize DB on load
init_db()
