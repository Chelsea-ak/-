"""
功能2: Word 转宣传图 + 产品二维码
"""
import os
import zipfile
from pathlib import Path
from typing import Optional, List
import logging

from utils.doc_utils import WordProcessor
from utils.image_utils import PosterGenerator
from utils.qr_utils import QRCodeManager
from config import OUTPUT_DIR, TEMP_DIR

logger = logging.getLogger(__name__)


class WordToPosterConverter:
    """Word 转宣传图 + 二维码"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "word_to_poster"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir = TEMP_DIR / "word_to_poster"
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def convert(self, word_path: str,
                reference_image: Optional[str] = None,
                scheme: str = "ocean",
                qr_content: Optional[str] = None,
                output_name: Optional[str] = None) -> dict:
        """
        将 Word 转换为宣传图 + 二维码
        返回: {"poster": path, "qr": path, "package": path}
        """
        if not Path(word_path).exists():
            raise FileNotFoundError(f"Word 文档不存在: {word_path}")

        # 提取文本内容
        text = WordProcessor.extract_text_from_docx(word_path)
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # 提取标题（取第一行或文件名）
        title = lines[0] if lines else Path(word_path).stem
        content_lines = lines[1:20] if len(lines) > 1 else lines[:20]

        # 生成文件名
        base_name = output_name or Path(word_path).stem

        # 生成宣传图
        poster_path = str(self.output_dir / f"{base_name}_poster.png")
        PosterGenerator.generate_poster(
            title=title,
            content_lines=content_lines,
            output_path=poster_path,
            bg_image=reference_image,
            scheme=scheme
        )

        # 生成二维码
        qr_path = str(self.output_dir / f"{base_name}_qr.png")
        if qr_content is None:
            qr_content = text[:500]  # 限制内容长度
        QRCodeManager.generate(qr_content, qr_path)

        # 打包
        package_path = str(self.output_dir / f"{base_name}_package.zip")
        with zipfile.ZipFile(package_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            if Path(poster_path).exists():
                zf.write(poster_path, Path(poster_path).name)
            if Path(qr_path).exists():
                zf.write(qr_path, Path(qr_path).name)

        return {
            "poster": poster_path,
            "qr": qr_path,
            "package": package_path,
        }
