"""
二维码工具模块
生成高质量二维码，支持内容更新自动刷新
"""
import io
import json
import hashlib
from pathlib import Path
from typing import Optional, Dict
import logging

import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw, ImageFont

from config import QR_ERROR_CORRECTION, QR_BOX_SIZE, QR_BORDER, PRIMARY_COLOR

logger = logging.getLogger(__name__)


class QRCodeManager:
    """二维码管理器，支持内容更新和缓存"""

    _cache: Dict[str, str] = {}  # content_hash -> file_path

    @staticmethod
    def generate(content: str, output_path: str,
                 size: int = 10,
                 border: int = 2,
                 embed_logo: Optional[str] = None) -> str:
        """
        生成二维码图片
        content: 二维码内容（文本或URL）
        output_path: 输出路径
        embed_logo: 中心嵌入的logo图片路径
        """
        try:
            qr = qrcode.QRCode(
                version=None,
                error_correction=ERROR_CORRECT_H,
                box_size=size,
                border=border,
            )
            qr.add_data(content)
            qr.make(fit=True)

            img = qr.make_image(fill_color=PRIMARY_COLOR, back_color="white")
            img = img.convert('RGB')

            # 嵌入logo
            if embed_logo and Path(embed_logo).exists():
                logo = Image.open(embed_logo)
                logo_size = min(img.size) // 4
                logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)

                pos = ((img.size[0] - logo_size) // 2,
                       (img.size[1] - logo_size) // 2)
                img.paste(logo, pos, logo if logo.mode == 'RGBA' else None)

            img.save(output_path, quality=95)
            return output_path
        except Exception as e:
            logger.error(f"二维码生成失败: {e}")
            return ""

    @staticmethod
    def generate_vcard(name: str, phone: str, title: str = "",
                       company: str = "", output_path: str = "") -> str:
        """生成电子名片二维码"""
        vcard = f"""BEGIN:VCARD
VERSION:3.0
FN:{name}
TEL:{phone}
TITLE:{title}
ORG:{company}
END:VCARD"""
        return QRCodeManager.generate(vcard, output_path)

    @staticmethod
    def generate_region_qr(region_name: str, region_content: str,
                           output_path: str) -> str:
        """
        生成地区信息二维码
        扫描后显示该地区行程文本
        """
        content = f"【{region_name}行程】\n\n{region_content}"
        return QRCodeManager.generate(content, output_path)

    @staticmethod
    def get_content_hash(content: str) -> str:
        """获取内容哈希，用于缓存"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    @staticmethod
    def get_or_create(content: str, output_dir: str,
                      prefix: str = "qr") -> str:
        """
        获取或创建二维码，自动缓存
        """
        content_hash = QRCodeManager.get_content_hash(content)

        if content_hash in QRCodeManager._cache:
            cached = QRCodeManager._cache[content_hash]
            if Path(cached).exists():
                return cached

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = str(output_dir / f"{prefix}_{content_hash[:8]}.png")

        result = QRCodeManager.generate(content, output_path)
        if result:
            QRCodeManager._cache[content_hash] = result

        return result

    @staticmethod
    def batch_generate(contents: Dict[str, str], output_dir: str) -> Dict[str, str]:
        """
        批量生成二维码
        contents: {name: content}
        返回: {name: file_path}
        """
        results = {}
        for name, content in contents.items():
            safe_name = "".join(c for c in name if c.isalnum() or c in (' ', '-', '_')).strip()
            output_path = str(Path(output_dir) / f"qr_{safe_name}.png")
            path = QRCodeManager.generate(content, output_path)
            if path:
                results[name] = path
        return results
