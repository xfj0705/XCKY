#!/usr/bin/env python3
"""新传考研网站 - SQLite 数据库初始化脚本"""
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xinchuan.db")

def init_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"[!] 已删除旧数据库: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    c = conn.cursor()

    # ========== 1. 院校表 ==========
    c.execute("""
    CREATE TABLE universities (
        id          TEXT PRIMARY KEY,
        name        TEXT NOT NULL,
        city        TEXT NOT NULL,
        level       TEXT NOT NULL,      -- JSON: ["985","211","double"]
        score_subject TEXT,
        score_num   INTEGER,
        ratio       TEXT,
        difficulty  INTEGER,            -- 1-5
        years       TEXT,
        fee         TEXT,
        plan        TEXT,
        books       TEXT,               -- JSON array
        feature     TEXT,
        created_at  TEXT DEFAULT (datetime('localtime'))
    )
    """)

    # ========== 2. 真题表 ==========
    c.execute("""
    CREATE TABLE exam_papers (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        university_id TEXT NOT NULL,
        src           TEXT,
        year          TEXT,
        notice        TEXT,
        type          TEXT NOT NULL,    -- 名词解释/简答/论述/实务
        question      TEXT NOT NULL,
        answer        TEXT NOT NULL,
        created_at    TEXT DEFAULT (datetime('localtime')),
        FOREIGN KEY (university_id) REFERENCES universities(id)
    )
    """)

    # ========== 3. 专题表 ==========
    c.execute("""
    CREATE TABLE topics (
        id          INTEGER PRIMARY KEY,
        name        TEXT NOT NULL,
        icon        TEXT,
        color       TEXT,
        bg          TEXT,
        progress    INTEGER DEFAULT 0,
        subtitle    TEXT,
        core        TEXT,       -- JSON: [{title, content}]
        keywords    TEXT,       -- JSON: ["关键词1", ...]
        cases       TEXT,       -- JSON: [{title, content}]
        method      TEXT,       -- JSON: [{title, content}]
        recommend   TEXT,
        reading     TEXT,       -- JSON: ["书1", ...]
        created_at  TEXT DEFAULT (datetime('localtime'))
    )
    """)

    # ========== 4. 用户表 ==========
    c.execute("""
    CREATE TABLE users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        nickname      TEXT,
        phone         TEXT UNIQUE,           -- 手机号，用于短信验证
        avatar        TEXT DEFAULT '',
        role          TEXT DEFAULT 'user',   -- user / admin
        created_at    TEXT DEFAULT (datetime('localtime'))
    )
    """)

    # ========== 5. 社区帖子表 ==========
    c.execute("""
    CREATE TABLE posts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        title       TEXT NOT NULL,
        content     TEXT NOT NULL,
        category    TEXT DEFAULT 'general',  -- general/question/experience/resource
        views       INTEGER DEFAULT 0,
        likes       INTEGER DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('localtime')),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    # ========== 6. 评论表 ==========
    c.execute("""
    CREATE TABLE comments (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id     INTEGER NOT NULL,
        user_id     INTEGER NOT NULL,
        content     TEXT NOT NULL,
        created_at  TEXT DEFAULT (datetime('localtime')),
        FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    # ========== 7. 学习进度表 ==========
    c.execute("""
    CREATE TABLE study_progress (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id       INTEGER NOT NULL,
        topic_id      INTEGER NOT NULL,
        progress      INTEGER DEFAULT 0,     -- 0-100
        last_study_at TEXT DEFAULT (datetime('localtime')),
        UNIQUE(user_id, topic_id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (topic_id) REFERENCES topics(id)
    )
    """)

    # ========== 8. 收藏夹表 ==========
    c.execute("""
    CREATE TABLE favorites (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        fav_type    TEXT NOT NULL,   -- university/exam/topic/post/note
        target_id   TEXT NOT NULL,
        created_at  TEXT DEFAULT (datetime('localtime')),
        UNIQUE(user_id, fav_type, target_id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    # ========== 9. 刷题记录表 ==========
    c.execute("""
    CREATE TABLE quiz_records (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        exam_id     INTEGER NOT NULL,
        is_correct  INTEGER DEFAULT 0,
        user_answer TEXT,
        created_at  TEXT DEFAULT (datetime('localtime')),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (exam_id) REFERENCES exam_papers(id)
    )
    """)

    # ========== 10. 笔记分享表 ==========
    c.execute("""
    CREATE TABLE notes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        title       TEXT NOT NULL,
        content     TEXT NOT NULL,
        topic_id    INTEGER,
        likes       INTEGER DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('localtime')),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (topic_id) REFERENCES topics(id)
    )
    """)

    # ========== 11. 短信验证码表 ==========
    c.execute("""
    CREATE TABLE sms_codes (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        phone       TEXT NOT NULL,          -- 手机号
        code        TEXT NOT NULL,          -- 6位验证码
        used        INTEGER DEFAULT 0,      -- 0=未使用, 1=已使用
        created_at  TEXT DEFAULT (datetime('localtime')),
        expires_at  TEXT NOT NULL,          -- 过期时间（15分钟后）
        UNIQUE(phone, code)
    )
    """)

    # ========== 索引 ==========
    c.execute("CREATE INDEX idx_exam_univ ON exam_papers(university_id)")
    c.execute("CREATE INDEX idx_exam_type ON exam_papers(type)")
    c.execute("CREATE INDEX idx_posts_cat ON posts(category)")
    c.execute("CREATE INDEX idx_comments_post ON comments(post_id)")
    c.execute("CREATE INDEX idx_progress_user ON study_progress(user_id)")
    c.execute("CREATE INDEX idx_fav_user ON favorites(user_id)")
    c.execute("CREATE INDEX idx_quiz_user ON quiz_records(user_id)")
    c.execute("CREATE INDEX idx_sms_phone ON sms_codes(phone)")
    c.execute("CREATE INDEX idx_sms_expires ON sms_codes(expires_at)")

    # ========== 默认管理员 ==========
    import hashlib
    default_pass = hashlib.sha256("admin123".encode()).hexdigest()
    c.execute(
        "INSERT INTO users (username, password_hash, nickname, role) VALUES (?, ?, ?, ?)",
        ("admin", default_pass, "管理员", "admin")
    )

    conn.commit()
    conn.close()
    print(f"[OK] 数据库已创建: {DB_PATH}")
    print(f"     11 张表 + 9 个索引已就绪")
    print(f"     默认管理员: admin / admin123")

if __name__ == "__main__":
    init_db()
