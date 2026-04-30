"""
历史记录管理模块
自动保存处理记录，支持搜索和复用
"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import logging

from config import HISTORY_DIR

logger = logging.getLogger(__name__)


class HistoryManager:
    """历史记录管理器"""

    def __init__(self):
        self.db_path = HISTORY_DIR / "history.db"
        self._init_db()

    def _init_db(self):
        """初始化 SQLite 数据库"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    title TEXT,
                    input_files TEXT,
                    output_files TEXT,
                    params TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"初始化历史数据库失败: {e}")

    def add_record(self, record_type: str, title: str = "",
                   input_files: List[str] = None,
                   output_files: List[str] = None,
                   params: Dict = None):
        """添加一条记录"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO records (type, title, input_files, output_files, params, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                record_type,
                title,
                json.dumps(input_files or [], ensure_ascii=False),
                json.dumps(output_files or [], ensure_ascii=False),
                json.dumps(params or {}, ensure_ascii=False),
                datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"添加历史记录失败: {e}")

    def get_records(self, record_type: str = None,
                    keyword: str = "",
                    limit: int = 100) -> List[Dict]:
        """查询记录"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()

            query = "SELECT * FROM records WHERE 1=1"
            params = []

            if record_type:
                query += " AND type = ?"
                params.append(record_type)
            if keyword:
                query += " AND (title LIKE ? OR params LIKE ?)"
                params.extend([f"%{keyword}%", f"%{keyword}%"])

            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()

            records = []
            for row in rows:
                records.append({
                    "id": row[0],
                    "type": row[1],
                    "title": row[2],
                    "input_files": json.loads(row[3] or "[]"),
                    "output_files": json.loads(row[4] or "[]"),
                    "params": json.loads(row[5] or "{}"),
                    "created_at": row[6],
                })
            return records
        except Exception as e:
            logger.error(f"查询历史记录失败: {e}")
            return []

    def delete_record(self, record_id: int) -> bool:
        """删除记录"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM records WHERE id = ?", (record_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"删除历史记录失败: {e}")
            return False

    def clear_all(self):
        """清空所有记录"""
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM records")
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"清空历史记录失败: {e}")
