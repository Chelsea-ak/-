"""
文档处理工具模块
处理 Word、PDF、Excel 的读写
"""
import re
import os
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import logging

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from PyPDF2 import PdfReader

logger = logging.getLogger(__name__)


class WordProcessor:
    """Word 文档处理器"""

    @staticmethod
    def create_document() -> Document:
        """创建一个新的 Word 文档，使用默认样式"""
        doc = Document()
        style = doc.styles['Normal']
        style.font.name = '微软雅黑'
        style.font.size = Pt(10.5)
        style._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        return doc

    @staticmethod
    def load_document(path: str) -> Optional[Document]:
        """加载现有 Word 文档"""
        try:
            return Document(path)
        except Exception as e:
            logger.error(f"加载文档失败: {e}")
            return None

    @staticmethod
    def copy_styles(source_doc: Document, target_doc: Document):
        """将源文档的样式复制到目标文档"""
        for style in source_doc.styles:
            try:
                if style.type == 1:  # 段落样式
                    target_style = target_doc.styles[style.name]
                    target_style.font.name = style.font.name
                    target_style.font.size = style.font.size
                    target_style.font.bold = style.font.bold
                    target_style.font.color.rgb = style.font.color.rgb
            except Exception:
                pass

    @staticmethod
    def add_heading(doc: Document, text: str, level: int = 1):
        """添加标题"""
        heading = doc.add_heading(level=level)
        run = heading.add_run(text)
        run.font.name = '微软雅黑'
        run.font.size = Pt(16 if level == 1 else 14)
        run.font.color.rgb = RGBColor(0x21, 0x96, 0xF3)
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return heading

    @staticmethod
    def add_paragraph(doc: Document, text: str, bold: bool = False, size: int = 10):
        """添加段落"""
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.name = '微软雅黑'
        run.font.size = Pt(size)
        run.font.bold = bold
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        return p

    @staticmethod
    def add_image(doc: Document, image_path: str, width: Optional[float] = None):
        """添加图片到文档"""
        if width:
            doc.add_picture(image_path, width=Inches(width))
        else:
            doc.add_picture(image_path, width=Inches(5.5))
        # 居中
        for paragraph in doc.paragraphs:
            if paragraph._element.xpath('.//pic:pic'):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    @staticmethod
    def add_table(doc: Document, headers: List[str], rows: List[List[str]]) -> any:
        """添加表格"""
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        # 表头
        hdr_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.size = Pt(10)
                    run.font.name = '微软雅黑'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 表头背景色
            hdr_cells[i].paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            shading_elm = parse_xml(r'<w:shd {} w:fill="2196F3"/>'.format(nsdecls('w')))
            hdr_cells[i]._tc.get_or_add_tcPr().append(shading_elm)

        # 数据行
        for row_data in rows:
            row_cells = table.add_row().cells
            for i, cell_text in enumerate(row_data):
                row_cells[i].text = str(cell_text)
                for paragraph in row_cells[i].paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(9.5)
                        run.font.name = '微软雅黑'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        return table

    @staticmethod
    def images_to_word(image_paths: List[str], output_path: str,
                       reference_doc: Optional[str] = None,
                       sort_by_name: bool = True) -> bool:
        """
        将多张图片整合到一个 Word 文档中
        """
        try:
            if sort_by_name:
                image_paths = sorted(image_paths, key=lambda x: Path(x).name)

            if reference_doc and Path(reference_doc).exists():
                ref_doc = WordProcessor.load_document(reference_doc)
                doc = Document(reference_doc)  # 基于参考文档创建
            else:
                doc = WordProcessor.create_document()

            WordProcessor.add_heading(doc, "景点图片资料", level=1)
            WordProcessor.add_paragraph(doc,
                f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            doc.add_paragraph()

            for i, img_path in enumerate(image_paths, 1):
                WordProcessor.add_paragraph(doc, f"图 {i}: {Path(img_path).stem}", bold=True)
                try:
                    WordProcessor.add_image(doc, img_path)
                except Exception as e:
                    WordProcessor.add_paragraph(doc, f"[图片加载失败: {e}]")
                doc.add_paragraph()

            doc.save(output_path)
            return True
        except Exception as e:
            logger.error(f"图片转Word失败: {e}")
            return False

    @staticmethod
    def extract_text_from_docx(path: str) -> str:
        """从 Word 文档中提取纯文本"""
        try:
            doc = Document(path)
            texts = []
            for para in doc.paragraphs:
                texts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        texts.append(cell.text)
            return '\n'.join(texts)
        except Exception as e:
            logger.error(f"提取Word文本失败: {e}")
            return ""

    @staticmethod
    def extract_images_from_docx(docx_path: str, output_dir: str) -> List[str]:
        """从 Word 文档中提取所有图片"""
        import zipfile

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        extracted = []

        try:
            with zipfile.ZipFile(docx_path, 'r') as z:
                for name in z.namelist():
                    if name.startswith('word/media/'):
                        data = z.read(name)
                        ext = Path(name).suffix
                        out_name = f"image_{len(extracted):03d}{ext}"
                        out_path = output_dir / out_name
                        out_path.write_bytes(data)
                        extracted.append(str(out_path))
        except Exception as e:
            logger.error(f"提取图片失败: {e}")

        return extracted


class PDFProcessor:
    """PDF 文档处理器"""

    @staticmethod
    def extract_text(path: str) -> str:
        """从 PDF 提取文本"""
        try:
            reader = PdfReader(path)
            texts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    texts.append(text)
            return '\n'.join(texts)
        except Exception as e:
            logger.error(f"PDF文本提取失败: {e}")
            return ""

    @staticmethod
    def extract_images(path: str, output_dir: str) -> List[str]:
        """从 PDF 提取图片 (尝试)"""
        # PyPDF2 提取图片能力有限，这里做基础尝试
        extracted = []
        try:
            reader = PdfReader(path)
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)

            for page_num, page in enumerate(reader.pages):
                if '/XObject' in page['/Resources']:
                    xObject = page['/Resources']['/XObject'].get_object()
                    for obj_name in xObject:
                        obj = xObject[obj_name]
                        if obj['/Subtype'] == '/Image':
                            try:
                                size = (obj['/Width'], obj['/Height'])
                                data = obj.get_data()
                                if obj['/ColorSpace'] == '/DeviceRGB':
                                    mode = "RGB"
                                else:
                                    mode = "P"

                                ext = ".png"
                                if obj.get('/Filter') == '/DCTDecode':
                                    ext = ".jpg"
                                    img = Image.open(io.BytesIO(data))
                                elif obj.get('/Filter') == '/FlateDecode':
                                    img = Image.frombytes(mode, size, data)
                                else:
                                    continue

                                out_path = output_dir / f"pdf_img_{page_num}_{obj_name[1:]}{ext}"
                                img.save(str(out_path))
                                extracted.append(str(out_path))
                            except Exception:
                                pass
        except Exception as e:
            logger.error(f"PDF图片提取失败: {e}")

        return extracted


class ExcelProcessor:
    """Excel 处理器"""

    @staticmethod
    def create_workbook() -> openpyxl.Workbook:
        """创建新的 Excel 工作簿"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        return wb

    @staticmethod
    def write_data(ws, headers: List[str], rows: List[List], start_row: int = 1):
        """写入数据到工作表"""
        # 表头样式
        header_fill = PatternFill(start_color="2196F3", end_color="2196F3", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        header_align = Alignment(horizontal="center", vertical="center")

        # 边框
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # 写入表头
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_align
            cell.border = thin_border

        # 写入数据
        for r_idx, row_data in enumerate(rows, start_row + 1):
            for c_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="center", vertical="center")

        # 自动调整列宽
        for col in range(1, len(headers) + 1):
            max_length = 0
            for row in range(start_row, start_row + len(rows) + 1):
                cell = ws.cell(row=row, column=col)
                try:
                    cell_len = len(str(cell.value))
                    if cell_len > max_length:
                        max_length = cell_len
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = adjusted_width

    @staticmethod
    def export_from_dict(data_dict: Dict[str, List[Dict]], output_path: str):
        """
        将分类数据导出到 Excel，每个类别一个 Sheet
        """
        wb = openpyxl.Workbook()
        wb.remove(wb.active)  # 删除默认sheet

        for category, items in data_dict.items():
            ws = wb.create_sheet(title=category[:31])  # Excel sheet名最多31字符
            if not items:
                continue
            headers = list(items[0].keys())
            rows = [list(item.values()) for item in items]
            ExcelProcessor.write_data(ws, headers, rows)

        wb.save(output_path)
        return True


from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from PIL import Image
import io
