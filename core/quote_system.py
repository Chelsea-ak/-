"""
功能6: 自动报价核算系统
基于 OCR 识别的成本信息自动计算报价
"""
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import logging

from utils.doc_utils import ExcelProcessor, WordProcessor
from config import OUTPUT_DIR

logger = logging.getLogger(__name__)


class QuoteSystem:
    """自动报价核算系统"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "quotes"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir = self.output_dir / "templates"
        self.templates_dir.mkdir(parents=True, exist_ok=True)

    def calculate_quote(self,
                        flights: List[Dict] = None,
                        hotels: List[Dict] = None,
                        vehicles: List[Dict] = None,
                        tickets: List[Dict] = None,
                        team_size: int = 1,
                        markups: Dict[str, float] = None) -> Dict:
        """
        自动核算报价
        markups: {"flight": 0.10, "hotel": 0.15, ...} 加价比例
        """
        markups = markups or {
            "flight": 0.10,
            "hotel": 0.15,
            "vehicle": 0.10,
            "ticket": 0.10,
        }

        categories = {
            "机票": {"items": flights or [], "key": "price", "markup": markups.get("flight", 0.1)},
            "酒店": {"items": hotels or [], "key": "price", "markup": markups.get("hotel", 0.15)},
            "用车": {"items": vehicles or [], "key": "price", "markup": markups.get("vehicle", 0.1)},
            "门票": {"items": tickets or [], "key": "price", "markup": markups.get("ticket", 0.1)},
        }

        detail_rows = []
        total_cost = 0.0
        total_quote = 0.0

        for category_name, cfg in categories.items():
            for item in cfg["items"]:
                price_str = str(item.get(cfg["key"], "0")).replace(",", "").replace("¥", "").replace("￥", "")
                try:
                    cost = float(price_str)
                except ValueError:
                    cost = 0.0

                quote = cost * (1 + cfg["markup"])
                total_cost += cost
                total_quote += quote

                detail_rows.append({
                    "类别": category_name,
                    "项目": item.get("name") or item.get("flight_no") or item.get("car_type") or item.get("spot_name") or "",
                    "成本价": round(cost, 2),
                    "加价比例": f"{cfg['markup'] * 100:.0f}%",
                    "报价": round(quote, 2),
                })

        per_person_cost = total_cost / team_size if team_size > 0 else 0
        per_person_quote = total_quote / team_size if team_size > 0 else 0
        profit = total_quote - total_cost

        return {
            "details": detail_rows,
            "summary": {
                "团队人数": team_size,
                "单人成本": round(per_person_cost, 2),
                "单人报价": round(per_person_quote, 2),
                "团队总成本": round(total_cost, 2),
                "团队总报价": round(total_quote, 2),
                "利润": round(profit, 2),
                "利润率": f"{(profit / total_quote * 100):.1f}%" if total_quote > 0 else "0%",
            },
            "generated_at": datetime.now().isoformat(),
        }

    def export_quote_excel(self, quote_data: Dict, output_path: str) -> str:
        """导出报价单为 Excel"""
        wb = ExcelProcessor.create_workbook()

        # 明细 Sheet
        ws1 = wb.active
        ws1.title = "报价明细"
        if quote_data["details"]:
            headers = list(quote_data["details"][0].keys())
            rows = [list(item.values()) for item in quote_data["details"]]
            ExcelProcessor.write_data(ws1, headers, rows)

        # 汇总 Sheet
        ws2 = wb.create_sheet(title="报价汇总")
        summary = quote_data["summary"]
        summary_rows = [[k, v] for k, v in summary.items()]
        ExcelProcessor.write_data(ws2, ["项目", "金额/数值"], summary_rows)

        wb.save(output_path)
        return output_path

    def export_quote_word(self, quote_data: Dict, output_path: str) -> str:
        """导出报价单为 Word"""
        doc = WordProcessor.create_document()
        WordProcessor.add_heading(doc, "旅游报价单", level=1)
        WordProcessor.add_paragraph(doc,
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph()

        # 明细表格
        WordProcessor.add_heading(doc, "报价明细", level=2)
        if quote_data["details"]:
            headers = list(quote_data["details"][0].keys())
            rows = [list(item.values()) for item in quote_data["details"]]
            WordProcessor.add_table(doc, headers, rows)

        doc.add_paragraph()
        WordProcessor.add_heading(doc, "报价汇总", level=2)
        for k, v in quote_data["summary"].items():
            WordProcessor.add_paragraph(doc, f"{k}: {v}")

        doc.save(output_path)
        return output_path

    def save_template(self, name: str, markups: Dict, team_size: int):
        """保存报价模板"""
        template = {
            "name": name,
            "markups": markups,
            "team_size": team_size,
            "created_at": datetime.now().isoformat(),
        }
        path = self.templates_dir / f"{name}.json"
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(template, f, ensure_ascii=False, indent=2)
        return str(path)

    def load_templates(self) -> List[Dict]:
        """加载所有报价模板"""
        templates = []
        for path in self.templates_dir.glob("*.json"):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    templates.append(json.load(f))
            except Exception:
                pass
        return templates
