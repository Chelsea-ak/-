"""
功能4: 地区化文档归纳系统
按地区分类整理 Word/PDF 文档，生成二维码和宣传图
"""
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging

from utils.doc_utils import WordProcessor, PDFProcessor
from utils.qr_utils import QRCodeManager
from utils.image_utils import PosterGenerator
from config import OUTPUT_DIR, TEMP_DIR, ALL_REGIONS

logger = logging.getLogger(__name__)


class RegionDocSystem:
    """地区化文档归纳系统"""

    def __init__(self):
        self.output_dir = OUTPUT_DIR / "region_docs"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.qr_cache: Dict[str, str] = {}

    def process_document(self, doc_path: str,
                         reference_image: Optional[str] = None,
                         scheme: str = "ocean") -> Dict:
        """
        处理文档，按地区分类
        返回: {"regions": {"地区名": {"text": str, "qr": str, "poster": str}}, "combined_doc": str}
        """
        if not Path(doc_path).exists():
            raise FileNotFoundError(f"文档不存在: {doc_path}")

        # 提取文本
        ext = Path(doc_path).suffix.lower()
        if ext == '.docx':
            text = WordProcessor.extract_text_from_docx(doc_path)
        elif ext == '.pdf':
            text = PDFProcessor.extract_text(doc_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")

        # 按地区分割
        regions_data = self._split_by_region(text)

        # 为每个地区生成二维码和宣传图
        region_results = {}
        for region_name, content in regions_data.items():
            # 二维码
            qr_path = str(self.output_dir / f"{region_name}_qr.png")
            QRCodeManager.generate_region_qr(region_name, content, qr_path)

            # 宣传图
            poster_path = str(self.output_dir / f"{region_name}_poster.png")
            lines = [line.strip() for line in content.split('\n') if line.strip()][:15]
            title = f"{region_name} 精彩行程"
            PosterGenerator.generate_poster(title, lines, poster_path,
                                            bg_image=reference_image, scheme=scheme)

            region_results[region_name] = {
                "text": content,
                "qr": qr_path,
                "poster": poster_path,
            }

        # 生成整合文档
        combined_doc = self._generate_combined_doc(region_results)

        return {
            "regions": region_results,
            "combined_doc": combined_doc,
        }

    def _split_by_region(self, text: str) -> Dict[str, str]:
        """
        按地区名称分割文档内容
        """
        regions = {}
        current_region = "其他"
        current_lines = []

        lines = text.split('\n')
        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 检测是否为新地区标题
            found_region = None
            for region in ALL_REGIONS:
                if region in line_stripped and len(line_stripped) < len(region) + 10:
                    found_region = region
                    break

            if found_region:
                if current_lines:
                    regions[current_region] = '\n'.join(current_lines)
                current_region = found_region
                current_lines = [line_stripped]
            else:
                current_lines.append(line_stripped)

        if current_lines:
            regions[current_region] = '\n'.join(current_lines)

        # 合并同一省份下的内容
        merged = {}
        for region, content in regions.items():
            if region in merged:
                merged[region] += '\n' + content
            else:
                merged[region] = content

        return merged

    def _generate_combined_doc(self, region_results: Dict) -> str:
        """生成整合后的 Word 文档"""
        output_path = str(self.output_dir / "地区整合文档.docx")
        doc = WordProcessor.create_document()
        WordProcessor.add_heading(doc, "地区化行程文档", level=1)

        for region_name, data in region_results.items():
            WordProcessor.add_heading(doc, f"【{region_name}】", level=2)
            for line in data["text"].split('\n')[:30]:
                if line.strip():
                    WordProcessor.add_paragraph(doc, line.strip())

            # 插入二维码
            if Path(data["qr"]).exists():
                WordProcessor.add_paragraph(doc, "【扫码查看详情】")
                WordProcessor.add_image(doc, data["qr"], width=1.5)

            # 插入宣传图
            if Path(data["poster"]).exists():
                WordProcessor.add_image(doc, data["poster"], width=4)

            doc.add_page_break()

        doc.save(output_path)
        return output_path
