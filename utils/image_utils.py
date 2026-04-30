"""
图片处理工具模块
处理图片缩放、格式转换、宣传图合成
"""
import os
import io
import math
from pathlib import Path
from typing import List, Tuple, Optional, Dict
from datetime import datetime
import logging

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import cv2
import numpy as np

from config import POSTER_WIDTH, POSTER_HEIGHT, PRIMARY_COLOR

logger = logging.getLogger(__name__)


class ImageProcessor:
    """图片处理工具"""

    @staticmethod
    def resize_image(image_path: str, max_size: Tuple[int, int] = (1920, 1080),
                     output_path: Optional[str] = None) -> str:
        """等比例缩放图片"""
        img = Image.open(image_path)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)

        if output_path is None:
            output_path = str(Path(image_path).with_suffix('.resized.jpg'))

        # 转换模式确保兼容性
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')

        img.save(output_path, quality=90)
        return output_path

    @staticmethod
    def create_thumbnail(image_path: str, size: Tuple[int, int] = (200, 200)) -> Image.Image:
        """创建缩略图"""
        img = Image.open(image_path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return img

    @staticmethod
    def convert_format(image_path: str, target_format: str = "PNG") -> str:
        """转换图片格式"""
        img = Image.open(image_path)
        output_path = str(Path(image_path).with_suffix(f'.{target_format.lower()}'))

        if img.mode in ('RGBA', 'P') and target_format.upper() != 'PNG':
            img = img.convert('RGB')

        img.save(output_path)
        return output_path


class PosterGenerator:
    """旅游宣传图生成器"""

    # 预设配色方案
    COLOR_SCHEMES = {
        "ocean": {"bg": "#E3F2FD", "accent": "#2196F3", "text": "#1565C0"},
        "sunset": {"bg": "#FFF3E0", "accent": "#FF9800", "text": "#E65100"},
        "nature": {"bg": "#E8F5E9", "accent": "#4CAF50", "text": "#2E7D32"},
        "elegant": {"bg": "#F3E5F5", "accent": "#9C27B0", "text": "#6A1B9A"},
        "warm": {"bg": "#FBE9E7", "accent": "#FF5722", "text": "#BF360C"},
    }

    @staticmethod
    def generate_poster(title: str, content_lines: List[str],
                        output_path: str,
                        bg_image: Optional[str] = None,
                        scheme: str = "ocean") -> str:
        """
        生成旅游宣传图
        """
        scheme_colors = PosterGenerator.COLOR_SCHEMES.get(scheme, PosterGenerator.COLOR_SCHEMES["ocean"])

        # 创建画布
        width, height = POSTER_WIDTH, POSTER_HEIGHT
        if bg_image and Path(bg_image).exists():
            bg = Image.open(bg_image).convert("RGB")
            bg = bg.resize((width, height), Image.Resampling.LANCZOS)
            # 添加半透明遮罩
            overlay = Image.new("RGB", (width, height), scheme_colors["bg"])
            bg = Image.blend(bg, overlay, alpha=0.4)
        else:
            bg = Image.new("RGB", (width, height), scheme_colors["bg"])

        draw = ImageDraw.Draw(bg)

        # 尝试加载字体
        fonts = PosterGenerator._load_fonts()

        # 绘制装饰边框
        margin = 40
        draw.rectangle([margin, margin, width - margin, height - margin],
                       outline=scheme_colors["accent"], width=4)
        draw.rectangle([margin + 10, margin + 10, width - margin - 10, height - margin - 10],
                       outline=scheme_colors["accent"], width=2)

        # 绘制标题
        title_y = 100
        PosterGenerator._draw_centered_text(draw, title, width // 2, title_y,
                                            fonts.get("title"), scheme_colors["text"])

        # 绘制分隔线
        line_y = title_y + 80
        draw.line([(100, line_y), (width - 100, line_y)], fill=scheme_colors["accent"], width=3)

        # 绘制内容
        content_y = line_y + 60
        line_height = 50
        for i, line in enumerate(content_lines):
            if content_y > height - 200:
                break
            PosterGenerator._draw_left_text(draw, line, 120, content_y,
                                            fonts.get("body"), scheme_colors["text"])
            content_y += line_height

        # 绘制底部信息
        footer_y = height - 100
        footer_text = f"易旅调生成 | {datetime.now().strftime('%Y-%m-%d')}"
        PosterGenerator._draw_centered_text(draw, footer_text, width // 2, footer_y,
                                            fonts.get("small"), scheme_colors["text"])

        bg.save(output_path, quality=95)
        return output_path

    @staticmethod
    def _load_fonts() -> Dict[str, ImageFont.FreeTypeFont]:
        """加载字体，支持多种系统"""
        fonts = {}
        font_paths = [
            "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑 Windows
            "C:/Windows/Fonts/simhei.ttf",     # 黑体 Windows
            "/System/Library/Fonts/PingFang.ttc",  # 苹方 Mac
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",  # Linux
        ]

        for path in font_paths:
            if Path(path).exists():
                try:
                    fonts["title"] = ImageFont.truetype(path, 56)
                    fonts["subtitle"] = ImageFont.truetype(path, 36)
                    fonts["body"] = ImageFont.truetype(path, 28)
                    fonts["small"] = ImageFont.truetype(path, 20)
                    break
                except Exception:
                    pass

        if not fonts:
            fonts["title"] = ImageFont.load_default()
            fonts["subtitle"] = ImageFont.load_default()
            fonts["body"] = ImageFont.load_default()
            fonts["small"] = ImageFont.load_default()

        return fonts

    @staticmethod
    def _draw_centered_text(draw, text, x, y, font, color):
        """居中绘制文字"""
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]
        except AttributeError:
            text_w = draw.textlength(text, font=font)
        draw.text((x - text_w // 2, y), text, fill=color, font=font)

    @staticmethod
    def _draw_left_text(draw, text, x, y, font, color):
        """左对齐绘制文字"""
        draw.text((x, y), text, fill=color, font=font)


class ReceiptSplitter:
    """混贴票据自动切分"""

    @staticmethod
    def split_receipts(image_path: str, output_dir: str) -> List[str]:
        """
        自动切分一张包含多个票据的混贴截图
        返回切分后的图片路径列表
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        img = cv2.imread(image_path)
        if img is None:
            logger.error(f"无法读取图片: {image_path}")
            return []

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # 二值化
        _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        # 形态学操作连接文字区域
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (30, 30))
        dilated = cv2.dilate(binary, kernel, iterations=2)

        # 查找轮廓
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        results = []
        h, w = img.shape[:2]
        min_area = (w * h) * 0.02  # 最小面积阈值

        for i, cnt in enumerate(contours):
            x, y, cw, ch = cv2.boundingRect(cnt)
            area = cw * ch

            if area < min_area:
                continue

            # 添加边距
            pad = 20
            x1 = max(0, x - pad)
            y1 = max(0, y - pad)
            x2 = min(w, x + cw + pad)
            y2 = min(h, y + ch + pad)

            crop = img[y1:y2, x1:x2]
            out_path = output_dir / f"receipt_{i:03d}.png"
            cv2.imwrite(str(out_path), crop)
            results.append(str(out_path))

        if not results:
            # 如果没有切分出有效区域，返回原图
            out_path = output_dir / "receipt_000.png"
            cv2.imwrite(str(out_path), img)
            results.append(str(out_path))

        logger.info(f"票据切分完成，共 {len(results)} 张")
        return sorted(results)
