"""
功能3: 商旅信息 OCR 归纳整理（计调报价助手）
识别机票、酒店、车辆、门票信息
"""
from pathlib import Path
from typing import List, Dict, Tuple
import logging

from utils.ocr_utils import OCREngine, ImagePreprocessor, InfoExtractor, check_expiry_valid
from utils.doc_utils import WordProcessor, ExcelProcessor
from utils.history_manager import HistoryManager
from config import OUTPUT_DIR, TEMP_DIR

logger = logging.getLogger(__name__)


class OCRAssistant:
    """OCR 商旅信息识别助手"""

    def __init__(self):
        self.ocr = OCREngine()
        self.output_dir = OUTPUT_DIR / "ocr_assistant"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir = TEMP_DIR / "ocr"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.history = HistoryManager()

    def process_images(self, image_paths: List[str],
                       preprocess: bool = True) -> Dict[str, List[Dict]]:
        """
        批量处理截图，分类整理信息
        返回: {"flight": [...], "hotel": [...], "vehicle": [...], "ticket": [...], "unknown": [...]}
        """
        results = {
            "flight": [],
            "hotel": [],
            "vehicle": [],
            "ticket": [],
            "unknown": [],
        }

        for img_path in image_paths:
            if not Path(img_path).exists():
                continue

            # 预处理
            process_path = img_path
            if preprocess:
                process_path = ImagePreprocessor.preprocess(
                    img_path,
                    str(self.temp_dir / Path(img_path).name)
                )

            # OCR 识别
            text = self.ocr.extract_all_text(process_path)
            if not text.strip():
                continue

            # 分类
            category = InfoExtractor.classify_image(text)

            # 提取信息
            if category == "flight":
                info = InfoExtractor.extract_flight_info(text)
                results["flight"].append(info)
            elif category == "hotel":
                info = InfoExtractor.extract_hotel_info(text)
                results["hotel"].append(info)
            elif category == "vehicle":
                info = InfoExtractor.extract_vehicle_info(text)
                results["vehicle"].append(info)
            elif category in ["ticket"]:
                info = InfoExtractor.extract_ticket_info(text)
                results["ticket"].append(info)
            elif category in ["id_card", "passport"]:
                # 证件信息也归类到 ticket 或单独处理
                if category == "id_card":
                    info = InfoExtractor.extract_id_info(text)
                else:
                    info = InfoExtractor.extract_passport_info(text)
                # 这里证件信息可以单独存储，暂时放在 unknown
                results["unknown"].append(info)
            else:
                results["unknown"].append({"raw_text": text[:200]})

        # 排序
        results["flight"] = self._sort_flights(results["flight"])
        results["hotel"] = self._sort_hotels(results["hotel"])
        results["vehicle"] = self._sort_vehicles(results["vehicle"])
        results["ticket"] = self._sort_tickets(results["ticket"])

        # 去重
        results["flight"] = self._deduplicate(results["flight"])
        results["hotel"] = self._deduplicate(results["hotel"])

        return results

    def _sort_flights(self, flights: List[Dict]) -> List[Dict]:
        """按出发时间排序"""
        def key_fn(f):
            return f.get("date", "") + f.get("departure_time", "")
        return sorted(flights, key=key_fn)

    def _sort_hotels(self, hotels: List[Dict]) -> List[Dict]:
        """按入住时间排序"""
        return sorted(hotels, key=lambda h: h.get("checkin", ""))

    def _sort_vehicles(self, vehicles: List[Dict]) -> List[Dict]:
        return vehicles

    def _sort_tickets(self, tickets: List[Dict]) -> List[Dict]:
        return tickets

    def _deduplicate(self, items: List[Dict]) -> List[Dict]:
        """简单去重"""
        seen = set()
        result = []
        for item in items:
            key = tuple(sorted((k, str(v)) for k, v in item.items() if v))
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result

    def export_to_excel(self, data: Dict[str, List[Dict]], output_path: str) -> str:
        """导出到 Excel"""
        ExcelProcessor.export_from_dict(data, output_path)
        return output_path

    def export_to_word(self, data: Dict[str, List[Dict]], output_path: str) -> str:
        """导出到 Word"""
        doc = WordProcessor.create_document()
        WordProcessor.add_heading(doc, "商旅信息整理", level=1)

        category_names = {
            "flight": "机票信息",
            "hotel": "酒店信息",
            "vehicle": "车辆信息",
            "ticket": "门票信息",
        }

        for category, items in data.items():
            if not items or category == "unknown":
                continue

            name = category_names.get(category, category)
            WordProcessor.add_heading(doc, name, level=2)

            if items:
                headers = list(items[0].keys())
                rows = [list(item.values()) for item in items]
                WordProcessor.add_table(doc, headers, rows)
            doc.add_paragraph()

        doc.save(output_path)
        return output_path
