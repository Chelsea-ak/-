"""
功能5: 模板化行程输出 + 客户信息管理
"""
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import logging

from utils.ocr_utils import OCREngine, InfoExtractor, check_expiry_valid
from utils.doc_utils import WordProcessor, ExcelProcessor
from config import OUTPUT_DIR, WEATHER_OPTIONS, FLAG_COLORS, TEMP_DIR

logger = logging.getLogger(__name__)


class ItineraryManager:
    """行程模板管理器"""

    # 内置地接社列表
    DEFAULT_AGENCIES = [
        "请选择或输入",
        "北京和平天下国际旅行社",
        "上海春秋国际旅行社",
        "广州广之旅国际旅行社",
        "深圳华侨城国际旅行社",
        "成都中国旅行社",
        "杭州国际旅行社",
        "西安中国国际旅行社",
    ]

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "itinerary"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ocr = OCREngine()

    def process_itinerary(self, doc_path: str,
                          departure_msg: str = "",
                          agency: str = "",
                          guide_name: str = "",
                          guide_phone: str = "",
                          escort_name: str = "",
                          escort_phone: str = "",
                          include_escort: bool = False,
                          flag_color: str = "红色",
                          pickup_info: str = "",
                          weather: str = "晴天") -> str:
        """
        处理原始行程文档，输出标准化行程
        """
        if not Path(doc_path).exists():
            raise FileNotFoundError(f"文档不存在: {doc_path}")

        # 提取原文本
        text = WordProcessor.extract_text_from_docx(doc_path)

        # 尝试提取航班、行程信息
        extracted = self._extract_itinerary_info(text)

        # 生成标准化文档
        output_path = str(self.output_dir / f"标准行程_{Path(doc_path).stem}.docx")
        doc = WordProcessor.create_document()

        # 标题
        WordProcessor.add_heading(doc, "标准化行程单", level=1)

        # 基本信息表格
        headers = ["项目", "内容"]
        rows = [
            ["出发语", departure_msg or "祝大家旅途愉快！"],
            ["地接社", agency or "待定"],
            ["导游", f"{guide_name} {guide_phone}" if guide_name else "待定"],
            ["全陪", f"{escort_name} {escort_phone}" if include_escort and escort_name else "无"],
            ["旗帜颜色", flag_color],
            ["接机信息", pickup_info or "待定"],
            ["天气", weather],
        ]
        WordProcessor.add_table(doc, headers, rows)
        doc.add_paragraph()

        # 行程内容
        WordProcessor.add_heading(doc, "详细行程", level=2)
        for line in text.split('\n')[:50]:
            if line.strip():
                WordProcessor.add_paragraph(doc, line.strip())

        # 航班信息（如果提取到）
        if extracted.get("flights"):
            WordProcessor.add_heading(doc, "航班信息", level=2)
            for flight in extracted["flights"]:
                info = f"航班号: {flight.get('flight_no', '')} | 出发: {flight.get('departure_airport', '')} {flight.get('departure_time', '')} | 到达: {flight.get('arrival_airport', '')} {flight.get('arrival_time', '')}"
                WordProcessor.add_paragraph(doc, info)

        doc.save(output_path)
        return output_path

    def _extract_itinerary_info(self, text: str) -> Dict:
        """从文本中提取行程相关信息"""
        flights = []
        lines = text.split('\n')
        for line in lines:
            if any(k in line for k in ["航班", "机场", "航空", "起飞"]):
                flight_info = InfoExtractor.extract_flight_info(line)
                if flight_info.get("flight_no"):
                    flights.append(flight_info)
        return {"flights": flights}

    def process_id_cards(self, image_paths: List[str],
                         product_name: str = "",
                         product_date: str = "",
                         operator_name: str = "") -> Tuple[str, List[Dict]]:
        """
        批量处理证件照片，按线路产品归纳
        返回: (excel_path, 识别结果列表)
        """
        results = []
        for img_path in image_paths:
            if not Path(img_path).exists():
                continue

            text = self.ocr.extract_all_text(img_path)
            category = InfoExtractor.classify_image(text)

            if category == "id_card":
                info = InfoExtractor.extract_id_info(text)
            elif category == "passport":
                info = InfoExtractor.extract_passport_info(text)
            else:
                info = {"type": "unknown", "raw": text[:100]}

            # 添加产品关联信息
            info["产品名称"] = product_name or "未指定"
            info["出团日期"] = product_date or "未指定"
            info["计调"] = operator_name or "未指定"

            # 检查有效期
            if info.get("expiry"):
                valid, msg = check_expiry_valid(info["expiry"])
                info["expiry_valid"] = valid
                info["expiry_warning"] = msg
            else:
                info["expiry_valid"] = True
                info["expiry_warning"] = ""

            results.append(info)

        # 导出 Excel，以产品名称作为 sheet 名或文件名的一部分
        safe_product = "".join(c for c in (product_name or "通用") if c.isalnum() or c in "_-")
        excel_name = f"客户信息_{safe_product}_{product_date or datetime.now().strftime('%Y%m%d')}.xlsx"
        excel_path = str(self.output_dir / excel_name)

        if results:
            headers = list(results[0].keys())
            rows = [list(r.values()) for r in results]
            wb = ExcelProcessor.create_workbook()
            ws = wb.active
            ws.title = safe_product[:31] or "证件信息"
            ExcelProcessor.write_data(ws, headers, rows)

            # 标红有效期不足的证件
            for r_idx, info in enumerate(results, 2):
                if not info.get("expiry_valid") or info.get("expiry_warning"):
                    for c_idx in range(1, len(headers) + 1):
                        cell = ws.cell(row=r_idx, column=c_idx)
                        cell.fill = openpyxl.styles.PatternFill(start_color="FFCDD2", end_color="FFCDD2", fill_type="solid")

            wb.save(excel_path)

        return excel_path, results


import openpyxl
