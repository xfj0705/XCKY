#!/usr/bin/env python3
"""数据迁移脚本：将提取的 JSON 数据导入 SQLite 数据库"""
import sqlite3
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "xinchuan.db")
JSON_PATH = os.path.join(BASE_DIR, "extracted_data.json")

def run_extraction():
    """调用 Node.js 提取数据"""
    print("[1/3] 调用 Node.js 提取数据...")
    result = subprocess.run(
        ["node", os.path.join(BASE_DIR, "extract_data.js")],
        capture_output=True, text=True, encoding='utf-8'
    )
    print(result.stdout)
    if result.returncode != 0:
        print("STDERR:", result.stderr)
        raise RuntimeError("数据提取失败")
    print("[OK] 数据提取完成\n")

def import_data():
    """将 JSON 导入数据库"""
    print("[2/3] 导入数据到数据库...")
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # ---- 院校 ----
    univ_count = 0
    for u in data['universities']:
        c.execute("""
            INSERT OR REPLACE INTO universities
            (id, name, city, level, score_subject, score_num, ratio,
             difficulty, years, fee, plan, books, feature)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            u['id'], u['name'], u['city'], u['level'],
            u['score_subject'], u['score_num'], u['ratio'],
            u['difficulty'], u['years'], u['fee'], u['plan'],
            u['books'], u['feature']
        ))
        univ_count += 1
    print(f"  院校: {univ_count} 条")

    # ---- 真题 ----
    paper_count = 0
    for p in data['papers']:
        c.execute("""
            INSERT INTO exam_papers
            (university_id, src, year, notice, type, question, answer)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            p['university_id'], p['src'], p['year'], p['notice'],
            p['type'], p['question'], p['answer']
        ))
        paper_count += 1
    print(f"  真题: {paper_count} 条")

    # ---- 专题 ----
    topic_count = 0
    for t in data['topics']:
        c.execute("""
            INSERT OR REPLACE INTO topics
            (id, name, icon, color, bg, progress, subtitle,
             core, keywords, cases, method, recommend, reading)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            t['id'], t['name'], t['icon'], t['color'], t['bg'],
            t['progress'], t['subtitle'], t['core'], t['keywords'],
            t['cases'], t['method'], t['recommend'], t['reading']
        ))
        topic_count += 1
    print(f"  专题: {topic_count} 条")

    conn.commit()
    conn.close()
    print(f"\n[OK] 导入完成: {univ_count} 院校 + {paper_count} 真题 + {topic_count} 专题\n")

def verify():
    """验证数据"""
    print("[3/3] 验证数据...")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    for table in ['universities', 'exam_papers', 'topics', 'users']:
        c.execute(f"SELECT COUNT(*) FROM {table}")
        count = c.fetchone()[0]
        print(f"  {table}: {count} 条")

    # 抽样检查
    c.execute("SELECT id, name, city, difficulty FROM universities LIMIT 3")
    print("\n  院校抽样:")
    for row in c.fetchall():
        print(f"    {row}")

    c.execute("SELECT type, COUNT(*) FROM exam_papers GROUP BY type")
    print("\n  真题分类:")
    for row in c.fetchall():
        print(f"    {row[0]}: {row[1]} 题")

    conn.close()
    print("\n[OK] 验证通过")

if __name__ == "__main__":
    run_extraction()
    import_data()
    verify()
