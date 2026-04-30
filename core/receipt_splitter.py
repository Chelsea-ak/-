"""
功能9: 混贴票据自动切分
"""
from pathlib import Path
from typing import List
import logging

from utils.image_utils import ReceiptSplitter
from utils.ocr_utils import OCREngine, ImagePreprocessor
from config import OUTPUT_DIR, TEMP_DIR

logger = logging.getLogger(__name__)


class ReceiptSplitterService:
    """混贴票据切分服务"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "receipts"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir = TEMP_DIR / "receipts"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.ocr = OCREngine()

    def process(self, image_path: str, auto_recognize: bool = True) -> List[dict]:
        """
        切分票据并可选自动识别
        返回: [{"image": path, "text": str, "category": str}]
        """
        if not Path(image_path).exists():
            raise FileNotFoundError(f"图片不存在: {image_path}")

        # 切分
        split_dir = self.temp_dir / Path(image_path).stem
        split_dir.mkdir(parents=True, exist_ok=True)
        image_paths = ReceiptSplitter.split_receipts(image_path, str(split_dir))

        results = []
        for path in image_paths:
            result = {"image": path, "text": "", "category": "unknown"}

            if auto_recognize:
                # 预处理
                preprocessed = ImagePreprocessor.preprocess(path)
                text = self.ocr.extract_all_text(preprocessed)
                result["text"] = text

                from utils.ocr_utils import InfoExtractor
                result["category"] = InfoExtractor.classify_image(text)

            results.append(result)

        return results
