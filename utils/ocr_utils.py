"""
OCR 工具模块
封装 PaddleOCR，提供统一的识别接口
"""
import re
import cv2
import numpy as np
from PIL import Image
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OCREngine:
    """PaddleOCR 封装类，支持本地离线识别"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, use_gpu: bool = False, lang: str = "ch"):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self._initialized = True
        self.use_gpu = use_gpu
        self.lang = lang
        self._ocr = None
        self._init_ocr()

    def _init_ocr(self):
        """延迟初始化 OCR 引擎"""
        if self._ocr is None:
            try:
                from paddleocr import PaddleOCR
                logger.info("正在初始化 PaddleOCR...")
                self._ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=self.lang,
                    use_gpu=self.use_gpu,
                    show_log=False
                )
                logger.info("PaddleOCR 初始化完成")
            except Exception as e:
                logger.error(f"PaddleOCR 初始化失败: {e}")
                self._ocr = None

    def is_ready(self) -> bool:
        return self._ocr is not None

    def recognize(self, image_path: str) -> List[Dict]:
        """
        识别图片中的文字
        返回: [{"text": str, "confidence": float, "box": [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]}]
        """
        if not self.is_ready():
            self._init_ocr()
            if not self.is_ready():
                return []

        path = Path(image_path)
        if not path.exists():
            logger.error(f"文件不存在: {image_path}")
            return []

        try:
            result = self._ocr.ocr(str(path), cls=True)
            if result is None or len(result) == 0:
                return []

            items = []
            for line in result[0]:
                if line is None:
                    continue
                box, (text, confidence) = line
                items.append({
                    "text": text,
                    "confidence": confidence,
                    "box": box
                })
            return items
        except Exception as e:
            logger.error(f"OCR 识别失败: {e}")
            return []

    def recognize_image(self, image: Image.Image) -> List[Dict]:
        """直接传入 PIL Image 进行识别"""
        temp_path = Path(__file__).parent.parent / "temp" / "ocr_temp.png"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(str(temp_path))
        return self.recognize(str(temp_path))

    def extract_all_text(self, image_path: str) -> str:
        """提取图片中的所有文字，按行返回"""
        results = self.recognize(image_path)
        texts = [r["text"] for r in results]
        return "\n".join(texts)


class ImagePreprocessor:
    """图像预处理工具，提升 OCR 识别率"""

    @staticmethod
    def preprocess(image_path: str, output_path: Optional[str] = None) -> str:
        """
        对图像进行预处理：灰度化、去噪、二值化、倾斜校正
        """
        img = cv2.imread(image_path)
        if img is None:
            return image_path

        # 灰度化
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 高斯去噪
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # 自适应二值化
        binary = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )

        # 倾斜校正
        corrected = ImagePreprocessor._deskew(binary)

        # 清晰度增强
        enhanced = ImagePreprocessor._sharpen(corrected)

        if output_path is None:
            output_path = str(Path(image_path).with_suffix('.preprocessed.png'))

        cv2.imwrite(output_path, enhanced)
        return output_path

    @staticmethod
    def _deskew(image: np.ndarray) -> np.ndarray:
        """倾斜校正"""
        coords = np.column_stack(np.where(image > 0))
        if len(coords) < 100:
            return image
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle

        if abs(angle) < 0.5:
            return image

        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h),
                                  flags=cv2.INTER_CUBIC,
                                  borderMode=cv2.BORDER_REPLICATE)
        return rotated

    @staticmethod
    def _sharpen(image: np.ndarray) -> np.ndarray:
        """清晰度增强"""
        kernel = np.array([[-1, -1, -1],
                           [-1,  9, -1],
                           [-1, -1, -1]])
        sharpened = cv2.filter2D(image, -1, kernel)
        return sharpened


class InfoExtractor:
    """从 OCR 结果中提取结构化商旅信息"""

    # 正则模式
    PATTERNS = {
        "flight": {
            "flight_no": re.compile(r'([A-Z]{2}\d{2,4}|\d{2}[A-Z]\d{2,3}|[A-Z]{1,2}\d{3,4})'),
            "airport": re.compile(r'([一-鿿]+(?:国际机场|机场|航站))'),
            "time": re.compile(r'(\d{1,2}[:：]\d{2}(?:\s*-\s*\d{1,2}[:：]\d{2})?)'),
            "date": re.compile(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?|\d{1,2}月\d{1,2}日)'),
            "price": re.compile(r'(?:¥|￥|价格|票价)[\s]*([\d,]+(?:\.\d{2})?)'),
            "airline": re.compile(r'(中国国航|东方航空|南方航空|海南航空|厦门航空|四川航空|春秋航空|吉祥航空|深圳航空|山东航空|[^\d]{2,4}航空)'),
        },
        "hotel": {
            "name": re.compile(r'(酒店|宾馆|饭店|度假村|民宿)'),
            "checkin": re.compile(r'(入住[:：]?\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*入住)'),
            "checkout": re.compile(r'(退房[:：]?\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*退房)'),
            "room_type": re.compile(r'(大床房|双床房|标准间|豪华间|套房|行政房|海景房|园景房)'),
            "price": re.compile(r'(?:¥|￥|价格|房价)[\s]*([\d,]+(?:\.\d{2})?)'),
            "nights": re.compile(r'(\d+)\s*[晚天]'),
        },
        "vehicle": {
            "car_type": re.compile(r'(大巴|中巴|商务车|轿车|SUV|面包车|考斯特|金龙|宇通|丰田|别克|奔驰|宝马)'),
            "days": re.compile(r'(\d+)\s*[天日]'),
            "price": re.compile(r'(?:¥|￥|价格|车费)[\s]*([\d,]+(?:\.\d{2})?)'),
            "capacity": re.compile(r'(\d+)\s*座'),
        },
        "ticket": {
            "spot_name": re.compile(r'(景区|景点|公园|博物馆|纪念馆|乐园|动物园|植物园|海洋馆|温泉)'),
            "ticket_type": re.compile(r'(成人票|儿童票|学生票|老人票|团体票|套票|联票|电子票|优惠票|免票)'),
            "price": re.compile(r'(?:¥|￥|价格|票价)[\s]*([\d,]+(?:\.\d{2})?)'),
            "validity": re.compile(r'(有效期|使用期限|截止|至)\s*[:：]?\s*(\d{4}[-/]\d{1,2}[-/]\d{1,2})'),
        },
        "id_card": {
            "name": re.compile(r'姓名[:：]?\s*([一-鿿]{2,4})'),
            "id_number": re.compile(r'((?:\d{6})(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx])'),
            "passport": re.compile(r'([EeGg]\d{8}|[\d]{9})'),
            "birth": re.compile(r'(出生|生日)[:：]?\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)'),
            "expiry": re.compile(r'(有效期至|到期日|截止)[:：]?\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)'),
            "phone": re.compile(r'(1[3-9]\d{9})'),
        }
    }

    @staticmethod
    def classify_image(text: str) -> str:
        """根据 OCR 文本判断截图类型"""
        text = text.upper()
        scores = {
            "flight": 0,
            "hotel": 0,
            "vehicle": 0,
            "ticket": 0,
            "id_card": 0,
            "passport": 0,
        }

        flight_keywords = ["航班", "机场", "起飞", "降落", "登机", "机票", "航空", "舱位"]
        hotel_keywords = ["酒店", "入住", "退房", "房型", "房价", "预订", "客房"]
        vehicle_keywords = ["用车", "包车", "车费", "车型", "座位", "司机"]
        ticket_keywords = ["门票", "景区", "票价", "景点", "游览", "入园"]
        id_keywords = ["身份证", "公民身份号码", "姓名", "性别", "民族", "住址"]
        passport_keywords = ["护照", "PASSPORT", "国籍", "签发", "出生日期"]

        for kw in flight_keywords:
            if kw in text:
                scores["flight"] += 1
        for kw in hotel_keywords:
            if kw in text:
                scores["hotel"] += 1
        for kw in vehicle_keywords:
            if kw in text:
                scores["vehicle"] += 1
        for kw in ticket_keywords:
            if kw in text:
                scores["ticket"] += 1
        for kw in id_keywords:
            if kw in text:
                scores["id_card"] += 1
        for kw in passport_keywords:
            if kw in text:
                scores["passport"] += 1

        # 护照和身份证区分
        if scores["passport"] > 0 and ("PASSPORT" in text or "护照" in text):
            return "passport"

        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return "unknown"
        return best

    @staticmethod
    def extract_flight_info(text: str) -> Dict:
        """提取机票信息"""
        lines = text.split('\n')
        info = {
            "type": "flight",
            "flight_no": "",
            "departure_airport": "",
            "arrival_airport": "",
            "departure_time": "",
            "arrival_time": "",
            "date": "",
            "price": "",
            "airline": "",
        }

        # 提取航班号
        matches = InfoExtractor.PATTERNS["flight"]["flight_no"].findall(text)
        if matches:
            info["flight_no"] = matches[0]

        # 提取机场
        airports = InfoExtractor.PATTERNS["flight"]["airport"].findall(text)
        if len(airports) >= 2:
            info["departure_airport"] = airports[0]
            info["arrival_airport"] = airports[1]
        elif len(airports) == 1:
            info["departure_airport"] = airports[0]

        # 提取时间
        times = InfoExtractor.PATTERNS["flight"]["time"].findall(text)
        if times:
            if '-' in times[0] or '－' in times[0] or '-' in times[0]:
                parts = times[0].replace('－', '-').replace('：', ':').split('-')
                info["departure_time"] = parts[0].strip()
                info["arrival_time"] = parts[1].strip() if len(parts) > 1 else ""
            else:
                info["departure_time"] = times[0]

        # 提取日期
        dates = InfoExtractor.PATTERNS["flight"]["date"].findall(text)
        if dates:
            info["date"] = dates[0]

        # 提取价格
        prices = InfoExtractor.PATTERNS["flight"]["price"].findall(text)
        if prices:
            info["price"] = prices[0]

        # 提取航空公司
        airlines = InfoExtractor.PATTERNS["flight"]["airline"].findall(text)
        if airlines:
            info["airline"] = airlines[0]

        return info

    @staticmethod
    def extract_hotel_info(text: str) -> Dict:
        """提取酒店信息"""
        info = {
            "type": "hotel",
            "name": "",
            "checkin": "",
            "checkout": "",
            "room_type": "",
            "price": "",
            "nights": "",
        }

        # 酒店名称 - 取包含"酒店"的行
        for line in text.split('\n'):
            if '酒店' in line or '宾馆' in line or '饭店' in line:
                info["name"] = line.strip()
                break

        # 入住退房
        checkins = InfoExtractor.PATTERNS["hotel"]["checkin"].findall(text)
        if checkins:
            info["checkin"] = checkins[0][-10:] if isinstance(checkins[0], tuple) else checkins[0]

        checkouts = InfoExtractor.PATTERNS["hotel"]["checkout"].findall(text)
        if checkouts:
            info["checkout"] = checkouts[0][-10:] if isinstance(checkouts[0], tuple) else checkouts[0]

        # 房型
        rooms = InfoExtractor.PATTERNS["hotel"]["room_type"].findall(text)
        if rooms:
            info["room_type"] = rooms[0]

        # 价格
        prices = InfoExtractor.PATTERNS["hotel"]["price"].findall(text)
        if prices:
            info["price"] = prices[0]

        # 晚数
        nights = InfoExtractor.PATTERNS["hotel"]["nights"].findall(text)
        if nights:
            info["nights"] = nights[0]

        return info

    @staticmethod
    def extract_vehicle_info(text: str) -> Dict:
        """提取车辆信息"""
        info = {
            "type": "vehicle",
            "car_type": "",
            "days": "",
            "price": "",
            "capacity": "",
        }

        cars = InfoExtractor.PATTERNS["vehicle"]["car_type"].findall(text)
        if cars:
            info["car_type"] = cars[0]

        days = InfoExtractor.PATTERNS["vehicle"]["days"].findall(text)
        if days:
            info["days"] = days[0]

        prices = InfoExtractor.PATTERNS["vehicle"]["price"].findall(text)
        if prices:
            info["price"] = prices[0]

        caps = InfoExtractor.PATTERNS["vehicle"]["capacity"].findall(text)
        if caps:
            info["capacity"] = caps[0]

        return info

    @staticmethod
    def extract_ticket_info(text: str) -> Dict:
        """提取门票信息"""
        info = {
            "type": "ticket",
            "spot_name": "",
            "ticket_type": "",
            "price": "",
            "validity": "",
        }

        # 景点名称
        for line in text.split('\n'):
            if any(k in line for k in ["景区", "景点", "公园", "博物馆", "乐园"]):
                info["spot_name"] = line.strip()
                break

        ttypes = InfoExtractor.PATTERNS["ticket"]["ticket_type"].findall(text)
        if ttypes:
            info["ticket_type"] = ttypes[0]

        prices = InfoExtractor.PATTERNS["ticket"]["price"].findall(text)
        if prices:
            info["price"] = prices[0]

        validity = InfoExtractor.PATTERNS["ticket"]["validity"].findall(text)
        if validity:
            info["validity"] = validity[0][-1] if isinstance(validity[0], tuple) else validity[0]

        return info

    @staticmethod
    def extract_id_info(text: str) -> Dict:
        """提取身份证信息"""
        info = {
            "type": "id_card",
            "name": "",
            "id_number": "",
            "birth": "",
            "expiry": "",
            "phone": "",
        }

        names = InfoExtractor.PATTERNS["id_card"]["name"].findall(text)
        if names:
            info["name"] = names[0]

        ids = InfoExtractor.PATTERNS["id_card"]["id_number"].findall(text)
        if ids:
            info["id_number"] = ids[0]

        births = InfoExtractor.PATTERNS["id_card"]["birth"].findall(text)
        if births:
            info["birth"] = births[0][-1] if isinstance(births[0], tuple) else births[0]

        exps = InfoExtractor.PATTERNS["id_card"]["expiry"].findall(text)
        if exps:
            info["expiry"] = exps[0][-1] if isinstance(exps[0], tuple) else exps[0]

        phones = InfoExtractor.PATTERNS["id_card"]["phone"].findall(text)
        if phones:
            info["phone"] = phones[0]

        return info

    @staticmethod
    def extract_passport_info(text: str) -> Dict:
        """提取护照信息"""
        info = {
            "type": "passport",
            "name": "",
            "passport_no": "",
            "birth": "",
            "expiry": "",
            "nationality": "中国",
        }

        names = InfoExtractor.PATTERNS["id_card"]["name"].findall(text)
        if names:
            info["name"] = names[0]

        pps = InfoExtractor.PATTERNS["id_card"]["passport"].findall(text)
        if pps:
            info["passport_no"] = pps[0]

        births = InfoExtractor.PATTERNS["id_card"]["birth"].findall(text)
        if births:
            info["birth"] = births[0][-1] if isinstance(births[0], tuple) else births[0]

        exps = InfoExtractor.PATTERNS["id_card"]["expiry"].findall(text)
        if exps:
            info["expiry"] = exps[0][-1] if isinstance(exps[0], tuple) else exps[0]

        return info


def check_expiry_valid(expiry_date_str: str) -> Tuple[bool, str]:
    """
    检查证件有效期是否不足6个月
    返回: (是否有效, 提示信息)
    """
    from datetime import datetime, timedelta
    import re

    if not expiry_date_str:
        return True, ""

    # 尝试解析日期
    date_str = re.sub(r'[年月/]', '-', expiry_date_str).replace('日', '').strip()
    for fmt in ["%Y-%m-%d", "%Y-%m-%d", "%y-%m-%d"]:
        try:
            expiry = datetime.strptime(date_str, fmt)
            six_months_later = datetime.now() + timedelta(days=180)
            if expiry < datetime.now():
                return False, "⚠️ 已过期"
            elif expiry < six_months_later:
                return True, "⚠️ 有效期不足6个月"
            else:
                return True, ""
        except ValueError:
            continue

    return True, ""
