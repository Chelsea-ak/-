"""
功能1: 图片转 Word 文档
支持批量上传、参考文档格式对齐
"""
import os
from pathlib import Path
from typing import List, Optional
import logging

from utils.doc_utils import WordProcessor
from config import OUTPUT_DIR

logger = logging.getLogger(__name__)


class ImageToWordConverter:
    """图片转 Word 转换器"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "img_to_word"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def convert(self, image_paths: List[str],
                reference_doc: Optional[str] = None,
                output_name: Optional[str] = None) -> str:
        """
        将多张图片转换为 Word 文档
        """
        if not image_paths:
            raise ValueError("请至少上传一张图片")

        # 过滤无效路径
        valid_paths = [p for p in image_paths if Path(p).exists()]
        if not valid_paths:
            raise ValueError("所有图片路径均无效")

        if output_name is None:
            output_name = f"景点图片_{Path(valid_paths[0]).stem}.docx"

        output_path = str(self.output_dir / output_name)

        success = WordProcessor.images_to_word(
            valid_paths,
            output_path,
            reference_doc=reference_doc,
            sort_by_name=True
        )

        if success:
            logger.info(f"Word 文档已生成: {output_path}")
            return output_path
        else:
            raise RuntimeError("Word 文档生成失败")
