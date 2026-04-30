"""
GUI 功能标签页
每个核心功能对应一个标签页
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QMessageBox, QScrollArea, QFrame, QLineEdit,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QTextEdit,
    QSplitter, QGroupBox, QGridLayout, QSizePolicy, QTabWidget,
    QFormLayout, QStackedWidget
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from pathlib import Path
from typing import List, Dict
import logging

from config import (
    PRIMARY_COLOR, PRIMARY_DARK, PRIMARY_LIGHT, BG_COLOR,
    CARD_BG, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR,
    SUCCESS_COLOR, WARNING_COLOR, ERROR_COLOR, INFO_COLOR,
    WEATHER_OPTIONS, FLAG_COLORS, OUTPUT_DIR
)
from gui.widgets import DropArea, StatusLabel, EditableTable, ProgressWidget, FileListWidget
from core.img_to_word import ImageToWordConverter
from core.word_to_poster import WordToPosterConverter
from core.ocr_assistant import OCRAssistant
from core.region_doc_system import RegionDocSystem
from core.itinerary_manager import ItineraryManager
from core.quote_system import QuoteSystem
from core.receipt_splitter import ReceiptSplitterService
from utils.history_manager import HistoryManager
from utils.qr_utils import QRCodeManager

logger = logging.getLogger(__name__)


class WorkerThread(QThread):
    """后台工作线程，防止 GUI 卡死"""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    progress = pyqtSignal(int, str)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class BaseTab(QWidget):
    """标签页基类"""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.title = title
        self.history = HistoryManager()
        self._setup_ui()

    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setSpacing(16)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.setStyleSheet(f"background-color: {BG_COLOR};")

    def show_message(self, msg: str, msg_type: str = "info"):
        if msg_type == "error":
            QMessageBox.critical(self, "错误", msg)
        elif msg_type == "warning":
            QMessageBox.warning(self, "警告", msg)
        elif msg_type == "success":
            QMessageBox.information(self, "成功", msg)
        else:
            QMessageBox.information(self, "提示", msg)

    def open_file_dialog(self, title: str = "选择文件", filter_str: str = "所有文件 (*)") -> str:
        path, _ = QFileDialog.getOpenFileName(self, title, "", filter_str)
        return path

    def save_file_dialog(self, title: str = "保存文件", filter_str: str = "所有文件 (*)") -> str:
        path, _ = QFileDialog.getSaveFileName(self, title, "", filter_str)
        return path


class ImageToWordTab(BaseTab):
    """功能1: 图片转 Word 文档"""

    def __init__(self, parent=None):
        super().__init__("图片转Word", parent)
        self.converter = ImageToWordConverter()
        self._init_ui()

    def _init_ui(self):
        # 标题
        title = QLabel("📷 图片转 Word 文档")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        desc = QLabel("上传景点图片，批量生成可复制的 Word 文档，支持按文件名自动排序")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.main_layout.addWidget(desc)

        # 拖拽上传区
        self.drop_area = DropArea(accept_types="images")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_area)

        # 文件列表
        self.file_list = FileListWidget()
        self.main_layout.addWidget(self.file_list)

        # 参考文档
        ref_layout = QHBoxLayout()
        ref_layout.addWidget(QLabel("参考文档样式:"))
        self.ref_path_edit = QLineEdit()
        self.ref_path_edit.setPlaceholderText("可选：选择参考 Word 文档以匹配样式")
        self.ref_path_edit.setReadOnly(True)
        ref_layout.addWidget(self.ref_path_edit)
        ref_btn = QPushButton("浏览...")
        ref_btn.setStyleSheet(f"background-color: {PRIMARY_COLOR}; color: white; padding: 4px 12px; border-radius: 4px;")
        ref_btn.clicked.connect(self._select_ref_doc)
        ref_layout.addWidget(ref_btn)
        self.main_layout.addLayout(ref_layout)

        # 操作按钮
        btn_layout = QHBoxLayout()
        self.process_btn = QPushButton("🚀 开始生成 Word 文档")
        self.process_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 12px 24px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.process_btn.clicked.connect(self._process)
        btn_layout.addStretch()
        btn_layout.addWidget(self.process_btn)
        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        # 进度
        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)

        # 状态
        self.status = StatusLabel("请上传图片")
        self.main_layout.addWidget(self.status)

        self.main_layout.addStretch()

    def _on_files_dropped(self, files: List[str]):
        image_files = [f for f in files if Path(f).suffix.lower() in ['.png', '.jpg', '.jpeg', '.bmp', '.gif']]
        self.file_list.add_files(image_files)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 张图片")

    def _select_ref_doc(self):
        path = self.open_file_dialog("选择参考文档", "Word 文档 (*.docx)")
        if path:
            self.ref_path_edit.setText(path)

    def _process(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传图片", "warning")
            return

        self.process_btn.setEnabled(False)
        self.progress.set_progress(0, "正在生成...")
        self.status.set_info("处理中...")

        ref_doc = self.ref_path_edit.text() or None

        def do_work():
            return self.converter.convert(files, reference_doc=ref_doc)

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, result):
        self.process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        self.status.set_success(f"Word 文档已生成: {result}")
        self.history.add_record("img_to_word", title="图片转Word", input_files=self.file_list.get_files(), output_files=[result])
        self.show_message(f"Word 文档已保存到:\n{result}", "success")

    def _on_error(self, msg):
        self.process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class WordToPosterTab(BaseTab):
    """功能2: Word 转宣传图 + 二维码"""

    def __init__(self, parent=None):
        super().__init__("Word转宣传图", parent)
        self.converter = WordToPosterConverter()
        self._init_ui()

    def _init_ui(self):
        title = QLabel("📄 Word 转宣传图 + 产品二维码")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        # 上传区
        self.drop_area = DropArea(accept_types="documents")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_area)

        self.file_list = FileListWidget()
        self.main_layout.addWidget(self.file_list)

        # 选项
        options = QGroupBox("生成选项")
        options_layout = QFormLayout(options)

        self.scheme_combo = QComboBox()
        self.scheme_combo.addItems(["ocean-海洋蓝", "sunset-夕阳橙", "nature-自然绿", "elegant-优雅紫", "warm-暖色红"])
        options_layout.addRow("配色方案:", self.scheme_combo)

        self.qr_content_edit = QLineEdit()
        self.qr_content_edit.setPlaceholderText("自定义二维码内容（留空使用文档内容）")
        options_layout.addRow("二维码内容:", self.qr_content_edit)

        ref_layout = QHBoxLayout()
        self.ref_img_edit = QLineEdit()
        self.ref_img_edit.setPlaceholderText("可选：参考背景图片")
        self.ref_img_edit.setReadOnly(True)
        ref_layout.addWidget(self.ref_img_edit)
        ref_btn = QPushButton("浏览...")
        ref_btn.clicked.connect(self._select_ref_image)
        ref_layout.addWidget(ref_btn)
        options_layout.addRow("背景图:", ref_layout)

        self.main_layout.addWidget(options)

        # 按钮
        btn_layout = QHBoxLayout()
        self.process_btn = QPushButton("🎨 生成宣传图和二维码")
        self.process_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 12px 24px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.process_btn.clicked.connect(self._process)
        btn_layout.addStretch()
        btn_layout.addWidget(self.process_btn)
        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)
        self.status = StatusLabel("请上传 Word 文档")
        self.main_layout.addWidget(self.status)
        self.main_layout.addStretch()

    def _on_files_dropped(self, files: List[str]):
        doc_files = [f for f in files if Path(f).suffix.lower() == '.docx']
        self.file_list.add_files(doc_files)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 个文档")

    def _select_ref_image(self):
        path = self.open_file_dialog("选择参考图片", "图片 (*.png *.jpg *.jpeg)")
        if path:
            self.ref_img_edit.setText(path)

    def _process(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传 Word 文档", "warning")
            return

        self.process_btn.setEnabled(False)
        scheme = self.scheme_combo.currentText().split("-")[0]
        ref_img = self.ref_img_edit.text() or None
        qr_content = self.qr_content_edit.text() or None

        def do_work():
            return self.converter.convert(
                files[0],
                reference_image=ref_img,
                scheme=scheme,
                qr_content=qr_content
            )

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, result: dict):
        self.process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        self.status.set_success("宣传图和二维码已生成")
        msg = f"宣传图: {result.get('poster')}\n二维码: {result.get('qr')}\n打包文件: {result.get('package')}"
        self.show_message(msg, "success")

    def _on_error(self, msg):
        self.process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class OCRAssistantTab(BaseTab):
    """功能3: 商旅信息 OCR 归纳整理"""

    def __init__(self, parent=None):
        super().__init__("OCR报价助手", parent)
        self.assistant = OCRAssistant()
        self.current_data = {}
        self._init_ui()

    def _init_ui(self):
        title = QLabel("🔍 商旅信息 OCR 归纳整理（计调报价助手）")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        desc = QLabel("上传机票/酒店/车辆/门票截图，自动识别并分类整理到表格中")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.main_layout.addWidget(desc)

        # 上传区
        self.drop_area = DropArea(accept_types="images")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_area)

        self.file_list = FileListWidget()
        self.main_layout.addWidget(self.file_list)

        # 按钮
        btn_layout = QHBoxLayout()
        self.process_btn = QPushButton("🔍 开始识别")
        self.process_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.process_btn.clicked.connect(self._process)
        btn_layout.addWidget(self.process_btn)

        self.export_excel_btn = QPushButton("📊 导出 Excel")
        self.export_excel_btn.clicked.connect(self._export_excel)
        self.export_excel_btn.setEnabled(False)
        btn_layout.addWidget(self.export_excel_btn)

        self.export_word_btn = QPushButton("📝 导出 Word")
        self.export_word_btn.clicked.connect(self._export_word)
        self.export_word_btn.setEnabled(False)
        btn_layout.addWidget(self.export_word_btn)

        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        # 进度
        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)

        # 结果表格（使用 Tab 显示不同类别）
        self.result_tabs = QTabWidget()
        self.result_tabs.setStyleSheet(f"""
            QTabBar::tab {{
                padding: 8px 16px;
                background-color: {CARD_BG};
                border: 1px solid {BORDER_COLOR};
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }}
            QTabBar::tab:selected {{
                background-color: {PRIMARY_COLOR};
                color: white;
            }}
        """)
        self.main_layout.addWidget(self.result_tabs)

        self.status = StatusLabel("请上传截图")
        self.main_layout.addWidget(self.status)

    def _on_files_dropped(self, files: List[str]):
        image_files = [f for f in files if Path(f).suffix.lower() in ['.png', '.jpg', '.jpeg', '.bmp']]
        self.file_list.add_files(image_files)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 张截图")

    def _process(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传截图", "warning")
            return

        self.process_btn.setEnabled(False)
        self.progress.set_progress(10, "正在识别...")
        self.status.set_info("OCR 识别中，请稍候...")

        def do_work():
            return self.assistant.process_images(files)

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, result: dict):
        self.process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        self.current_data = result
        self._display_results(result)
        self.status.set_success(f"识别完成: 机票 {len(result.get('flight', []))} 条, 酒店 {len(result.get('hotel', []))} 条, 用车 {len(result.get('vehicle', []))} 条, 门票 {len(result.get('ticket', []))} 条")
        self.export_excel_btn.setEnabled(True)
        self.export_word_btn.setEnabled(True)

    def _display_results(self, data: dict):
        self.result_tabs.clear()
        category_map = {
            "flight": ("✈️ 机票信息", ["航班号", "出发机场", "到达机场", "出发时间", "到达时间", "日期", "价格", "航空公司"]),
            "hotel": ("🏨 酒店信息", ["名称", "入住", "退房", "房型", "价格", "晚数"]),
            "vehicle": ("🚗 车辆信息", ["车型", "天数", "价格", "座位数"]),
            "ticket": ("🎫 门票信息", ["景点名称", "门票类型", "价格", "有效期"]),
        }

        for key, (title, default_headers) in category_map.items():
            items = data.get(key, [])
            if not items:
                continue

            table = EditableTable(list(items[0].keys()) if items else default_headers)
            if items:
                rows = [list(item.values()) for item in items]
                table.set_data(rows)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(table)
            self.result_tabs.addTab(scroll, f"{title} ({len(items)})")

    def _export_excel(self):
        if not self.current_data:
            return
        path = self.save_file_dialog("导出 Excel", "Excel (*.xlsx)")
        if path:
            if not path.endswith('.xlsx'):
                path += '.xlsx'
            self.assistant.export_to_excel(self.current_data, path)
            self.status.set_success(f"已导出: {path}")

    def _export_word(self):
        if not self.current_data:
            return
        path = self.save_file_dialog("导出 Word", "Word (*.docx)")
        if path:
            if not path.endswith('.docx'):
                path += '.docx'
            self.assistant.export_to_word(self.current_data, path)
            self.status.set_success(f"已导出: {path}")

    def _on_error(self, msg):
        self.process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class RegionDocTab(BaseTab):
    """功能4: 地区化文档归纳系统"""

    def __init__(self, parent=None):
        super().__init__("地区文档归纳", parent)
        self.system = RegionDocSystem()
        self._init_ui()

    def _init_ui(self):
        title = QLabel("🗺️ 地区化文档归纳系统")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        self.drop_area = DropArea(accept_types="documents")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_area)

        self.file_list = FileListWidget()
        self.main_layout.addWidget(self.file_list)

        options = QGroupBox("选项")
        opt_layout = QFormLayout(options)
        self.scheme_combo = QComboBox()
        self.scheme_combo.addItems(["ocean-海洋蓝", "sunset-夕阳橙", "nature-自然绿", "elegant-优雅紫", "warm-暖色红"])
        opt_layout.addRow("宣传图风格:", self.scheme_combo)

        ref_layout = QHBoxLayout()
        self.ref_img_edit = QLineEdit()
        self.ref_img_edit.setReadOnly(True)
        ref_layout.addWidget(self.ref_img_edit)
        ref_btn = QPushButton("浏览...")
        ref_btn.clicked.connect(self._select_ref)
        ref_layout.addWidget(ref_btn)
        opt_layout.addRow("参考图片:", ref_layout)
        self.main_layout.addWidget(options)

        btn_layout = QHBoxLayout()
        self.process_btn = QPushButton("🗺️ 开始归纳")
        self.process_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 12px 24px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.process_btn.clicked.connect(self._process)
        btn_layout.addStretch()
        btn_layout.addWidget(self.process_btn)
        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)
        self.status = StatusLabel("请上传 Word/PDF 文档")
        self.main_layout.addWidget(self.status)
        self.main_layout.addStretch()

    def _on_files_dropped(self, files: List[str]):
        docs = [f for f in files if Path(f).suffix.lower() in ['.docx', '.pdf']]
        self.file_list.add_files(docs)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 个文档")

    def _select_ref(self):
        path = self.open_file_dialog("选择参考图片", "图片 (*.png *.jpg *.jpeg)")
        if path:
            self.ref_img_edit.setText(path)

    def _process(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传文档", "warning")
            return

        self.process_btn.setEnabled(False)
        scheme = self.scheme_combo.currentText().split("-")[0]
        ref = self.ref_img_edit.text() or None

        def do_work():
            return self.system.process_document(files[0], reference_image=ref, scheme=scheme)

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, result: dict):
        self.process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        regions = list(result.get("regions", {}).keys())
        self.status.set_success(f"已按地区归纳: {', '.join(regions)}")
        msg = f"整合文档: {result.get('combined_doc')}\n\n地区: {', '.join(regions)}"
        self.show_message(msg, "success")

    def _on_error(self, msg):
        self.process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class ItineraryTab(BaseTab):
    """功能5: 模板化行程输出 + 客户信息管理"""

    def __init__(self, parent=None):
        super().__init__("行程模板", parent)
        self.manager = ItineraryManager()
        self._init_ui()

    def _init_ui(self):
        title = QLabel("📋 模板化行程输出 + 客户信息管理")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        # 分为左右两部分
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧: 行程模板
        left = QWidget()
        left_layout = QVBoxLayout(left)

        self.drop_area = DropArea(accept_types="documents")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        left_layout.addWidget(self.drop_area)

        self.file_list = FileListWidget()
        left_layout.addWidget(self.file_list)

        form = QGroupBox("行程模板信息")
        form_layout = QFormLayout(form)

        self.departure_msg = QLineEdit()
        self.departure_msg.setPlaceholderText("祝大家旅途愉快！")
        form_layout.addRow("出发语:", self.departure_msg)

        self.agency_combo = QComboBox()
        self.agency_combo.setEditable(True)
        self.agency_combo.addItems(self.manager.DEFAULT_AGENCIES)
        form_layout.addRow("地接社:", self.agency_combo)

        self.guide_name = QLineEdit()
        form_layout.addRow("导游姓名:", self.guide_name)
        self.guide_phone = QLineEdit()
        form_layout.addRow("导游电话:", self.guide_phone)

        self.escort_name = QLineEdit()
        form_layout.addRow("全陪姓名:", self.escort_name)
        self.escort_phone = QLineEdit()
        form_layout.addRow("全陪电话:", self.escort_phone)

        self.include_escort = QCheckBox("添加全陪信息")
        form_layout.addRow("", self.include_escort)

        self.flag_color = QComboBox()
        self.flag_color.addItems(FLAG_COLORS)
        form_layout.addRow("旗帜颜色:", self.flag_color)

        self.pickup_info = QLineEdit()
        self.pickup_info.setPlaceholderText("例如: 在到达出口处等候，提前30分钟到达")
        form_layout.addRow("接机信息:", self.pickup_info)

        self.weather = QComboBox()
        self.weather.addItems(WEATHER_OPTIONS)
        form_layout.addRow("天气:", self.weather)

        left_layout.addWidget(form)

        self.gen_itinerary_btn = QPushButton("📋 生成标准行程")
        self.gen_itinerary_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.gen_itinerary_btn.clicked.connect(self._generate_itinerary)
        left_layout.addWidget(self.gen_itinerary_btn)
        left_layout.addStretch()

        # 右侧: 客户证件管理
        right = QWidget()
        right_layout = QVBoxLayout(right)

        id_title = QLabel("🆔 客户证件信息识别")
        id_title.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {TEXT_PRIMARY};")
        right_layout.addWidget(id_title)

        # 产品关联信息（可添加选项）
        product_group = QGroupBox("线路产品信息（用于归纳查询）")
        product_layout = QFormLayout(product_group)

        self.product_name_edit = QLineEdit()
        self.product_name_edit.setPlaceholderText("例如：云南大理丽江6日游")
        product_layout.addRow("产品名称:", self.product_name_edit)

        self.product_date_edit = QLineEdit()
        self.product_date_edit.setPlaceholderText("例如：2025-05-01")
        product_layout.addRow("出团日期:", self.product_date_edit)

        self.operator_name_edit = QLineEdit()
        self.operator_name_edit.setPlaceholderText("计调人员姓名")
        product_layout.addRow("计调姓名:", self.operator_name_edit)

        right_layout.addWidget(product_group)

        self.id_drop = DropArea(accept_types="images")
        self.id_drop.filesDropped.connect(self._on_id_dropped)
        right_layout.addWidget(self.id_drop)

        self.id_file_list = FileListWidget()
        right_layout.addWidget(self.id_file_list)

        self.id_table = EditableTable(["产品名称", "出团日期", "计调", "类型", "姓名", "证件号", "出生日期", "有效期", "电话", "状态"])
        right_layout.addWidget(self.id_table)

        self.id_process_btn = QPushButton("🔍 识别证件")
        self.id_process_btn.clicked.connect(self._process_ids)
        right_layout.addWidget(self.id_process_btn)

        self.id_export_btn = QPushButton("📊 导出证件信息")
        self.id_export_btn.clicked.connect(self._export_ids)
        self.id_export_btn.setEnabled(False)
        right_layout.addWidget(self.id_export_btn)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([600, 600])
        self.main_layout.addWidget(splitter)

        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)
        self.status = StatusLabel("上传行程文档和证件照片")
        self.main_layout.addWidget(self.status)

    def _on_files_dropped(self, files: List[str]):
        docs = [f for f in files if Path(f).suffix.lower() == '.docx']
        self.file_list.add_files(docs)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 个行程文档")

    def _on_id_dropped(self, files: List[str]):
        images = [f for f in files if Path(f).suffix.lower() in ['.png', '.jpg', '.jpeg']]
        self.id_file_list.add_files(images)
        self.status.set_info(f"已选择 {len(self.id_file_list.get_files())} 张证件照片")

    def _generate_itinerary(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传行程文档", "warning")
            return

        self.gen_itinerary_btn.setEnabled(False)
        self.progress.set_progress(20, "生成中...")

        def do_work():
            return self.manager.process_itinerary(
                files[0],
                departure_msg=self.departure_msg.text(),
                agency=self.agency_combo.currentText(),
                guide_name=self.guide_name.text(),
                guide_phone=self.guide_phone.text(),
                escort_name=self.escort_name.text(),
                escort_phone=self.escort_phone.text(),
                include_escort=self.include_escort.isChecked(),
                flag_color=self.flag_color.currentText(),
                pickup_info=self.pickup_info.text(),
                weather=self.weather.currentText(),
            )

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_itinerary_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_itinerary_finished(self, path: str):
        self.gen_itinerary_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        self.status.set_success(f"标准行程已生成: {path}")
        self.show_message(f"行程文档已保存:\n{path}", "success")

    def _process_ids(self):
        files = self.id_file_list.get_files()
        if not files:
            self.show_message("请先上传证件照片", "warning")
            return

        self.id_process_btn.setEnabled(False)
        self.progress.set_progress(10, "识别中...")

        def do_work():
            return self.manager.process_id_cards(
                files,
                product_name=self.product_name_edit.text(),
                product_date=self.product_date_edit.text(),
                operator_name=self.operator_name_edit.text(),
            )

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_id_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_id_finished(self, result):
        self.id_process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        excel_path, data = result
        rows = [list(d.values()) for d in data]
        self.id_table.set_data(rows)
        self.status.set_success(f"识别完成，共 {len(data)} 条记录")
        self.id_export_btn.setEnabled(True)
        self.id_excel_path = excel_path

    def _export_ids(self):
        if hasattr(self, 'id_excel_path') and self.id_excel_path:
            self.status.set_success(f"证件信息已导出: {self.id_excel_path}")
            self.show_message(f"已导出:\n{self.id_excel_path}", "success")

    def _on_error(self, msg):
        self.gen_itinerary_btn.setEnabled(True)
        self.id_process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class QuoteTab(BaseTab):
    """功能6: 自动报价核算系统"""

    def __init__(self, parent=None):
        super().__init__("自动报价", parent)
        self.system = QuoteSystem()
        self._init_ui()

    def _init_ui(self):
        title = QLabel("💰 自动报价核算系统")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        # 加价比例设置
        markup_group = QGroupBox("加价比例设置")
        markup_layout = QFormLayout(markup_group)

        self.flight_markup = QDoubleSpinBox()
        self.flight_markup.setRange(0, 100)
        self.flight_markup.setValue(10)
        self.flight_markup.setSuffix("%")
        markup_layout.addRow("机票加价:", self.flight_markup)

        self.hotel_markup = QDoubleSpinBox()
        self.hotel_markup.setRange(0, 100)
        self.hotel_markup.setValue(15)
        self.hotel_markup.setSuffix("%")
        markup_layout.addRow("酒店加价:", self.hotel_markup)

        self.vehicle_markup = QDoubleSpinBox()
        self.vehicle_markup.setRange(0, 100)
        self.vehicle_markup.setValue(10)
        self.vehicle_markup.setSuffix("%")
        markup_layout.addRow("用车加价:", self.vehicle_markup)

        self.ticket_markup = QDoubleSpinBox()
        self.ticket_markup.setRange(0, 100)
        self.ticket_markup.setValue(10)
        self.ticket_markup.setSuffix("%")
        markup_layout.addRow("门票加价:", self.ticket_markup)

        self.team_size = QSpinBox()
        self.team_size.setRange(1, 1000)
        self.team_size.setValue(20)
        markup_layout.addRow("团队人数:", self.team_size)

        self.main_layout.addWidget(markup_group)

        # 成本数据输入
        data_group = QGroupBox("成本数据")
        data_layout = QVBoxLayout(data_group)

        self.data_table = EditableTable(["类别", "项目", "成本价", "加价比例", "报价"])
        data_layout.addWidget(self.data_table)

        add_btn = QPushButton("➕ 添加项目")
        add_btn.clicked.connect(self._add_row)
        data_layout.addWidget(add_btn)

        self.main_layout.addWidget(data_group)

        # 按钮
        btn_layout = QHBoxLayout()
        self.calc_btn = QPushButton("🧮 计算报价")
        self.calc_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.calc_btn.clicked.connect(self._calculate)
        btn_layout.addWidget(self.calc_btn)

        self.export_excel_btn = QPushButton("📊 导出 Excel")
        self.export_excel_btn.clicked.connect(self._export_excel)
        self.export_excel_btn.setEnabled(False)
        btn_layout.addWidget(self.export_excel_btn)

        self.save_template_btn = QPushButton("💾 保存模板")
        self.save_template_btn.clicked.connect(self._save_template)
        btn_layout.addWidget(self.save_template_btn)

        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        # 汇总显示
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setPlaceholderText("报价汇总将显示在这里...")
        self.summary_text.setMaximumHeight(150)
        self.main_layout.addWidget(self.summary_text)

        self.status = StatusLabel("输入成本数据并计算报价")
        self.main_layout.addWidget(self.status)
        self.main_layout.addStretch()

        self.current_quote = None

    def _add_row(self):
        row_data = ["机票", "", "0", "10%", "0"]
        current = self.data_table.get_data()
        current.append(row_data)
        self.data_table.set_data(current)

    def _calculate(self):
        rows = self.data_table.get_data()
        flights, hotels, vehicles, tickets = [], [], [], []

        for row in rows:
            if len(row) >= 3:
                item = {"name": row[1], "price": row[2]}
                cat = row[0]
                if "机" in cat or "航" in cat:
                    flights.append(item)
                elif "酒" in cat or "住" in cat:
                    hotels.append(item)
                elif "车" in cat:
                    vehicles.append(item)
                elif "票" in cat or "门" in cat:
                    tickets.append(item)

        markups = {
            "flight": self.flight_markup.value() / 100,
            "hotel": self.hotel_markup.value() / 100,
            "vehicle": self.vehicle_markup.value() / 100,
            "ticket": self.ticket_markup.value() / 100,
        }

        self.current_quote = self.system.calculate_quote(
            flights=flights, hotels=hotels, vehicles=vehicles, tickets=tickets,
            team_size=self.team_size.value(), markups=markups
        )

        summary = self.current_quote["summary"]
        text = f"""团队人数: {summary['团队人数']}
单人成本: ¥{summary['单人成本']}
单人报价: ¥{summary['单人报价']}
团队总成本: ¥{summary['团队总成本']}
团队总报价: ¥{summary['团队总报价']}
利润: ¥{summary['利润']} ({summary['利润率']})
"""
        self.summary_text.setText(text)
        self.status.set_success("报价计算完成")
        self.export_excel_btn.setEnabled(True)

    def _export_excel(self):
        if not self.current_quote:
            return
        path = self.save_file_dialog("导出报价单", "Excel (*.xlsx)")
        if path:
            if not path.endswith('.xlsx'):
                path += '.xlsx'
            self.system.export_quote_excel(self.current_quote, path)
            self.status.set_success(f"已导出: {path}")

    def _save_template(self):
        name = "默认模板"
        markups = {
            "flight": self.flight_markup.value() / 100,
            "hotel": self.hotel_markup.value() / 100,
            "vehicle": self.vehicle_markup.value() / 100,
            "ticket": self.ticket_markup.value() / 100,
        }
        path = self.system.save_template(name, markups, self.team_size.value())
        self.status.set_success(f"模板已保存: {path}")


class ReceiptSplitterTab(BaseTab):
    """功能9: 混贴票据自动切分"""

    def __init__(self, parent=None):
        super().__init__("票据切分", parent)
        self.service = ReceiptSplitterService()
        self._init_ui()

    def _init_ui(self):
        title = QLabel("✂️ 混贴票据自动切分")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        desc = QLabel("上传一张包含多个票据的混贴截图，自动切分并识别每张票据")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        self.main_layout.addWidget(desc)

        self.drop_area = DropArea(accept_types="images")
        self.drop_area.filesDropped.connect(self._on_files_dropped)
        self.main_layout.addWidget(self.drop_area)

        self.file_list = FileListWidget()
        self.main_layout.addWidget(self.file_list)

        self.auto_recognize = QCheckBox("切分后自动识别内容")
        self.auto_recognize.setChecked(True)
        self.main_layout.addWidget(self.auto_recognize)

        btn_layout = QHBoxLayout()
        self.process_btn = QPushButton("✂️ 开始切分")
        self.process_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 12px 24px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {PRIMARY_DARK}; }}
        """)
        self.process_btn.clicked.connect(self._process)
        btn_layout.addStretch()
        btn_layout.addWidget(self.process_btn)
        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

        self.progress = ProgressWidget()
        self.main_layout.addWidget(self.progress)

        self.result_tabs = QTabWidget()
        self.main_layout.addWidget(self.result_tabs)

        self.status = StatusLabel("请上传混贴票据截图")
        self.main_layout.addWidget(self.status)
        self.main_layout.addStretch()

    def _on_files_dropped(self, files: List[str]):
        images = [f for f in files if Path(f).suffix.lower() in ['.png', '.jpg', '.jpeg']]
        self.file_list.add_files(images)
        self.status.set_info(f"已选择 {len(self.file_list.get_files())} 张图片")

    def _process(self):
        files = self.file_list.get_files()
        if not files:
            self.show_message("请先上传图片", "warning")
            return

        self.process_btn.setEnabled(False)
        self.progress.set_progress(10, "切分中...")

        def do_work():
            return self.service.process(files[0], auto_recognize=self.auto_recognize.isChecked())

        self.worker = WorkerThread(do_work)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_finished(self, results: List[dict]):
        self.process_btn.setEnabled(True)
        self.progress.set_progress(100, "完成")
        self.status.set_success(f"切分出 {len(results)} 张票据")

        self.result_tabs.clear()
        for i, r in enumerate(results):
            widget = QWidget()
            layout = QVBoxLayout(widget)
            layout.addWidget(QLabel(f"图片: {r['image']}"))
            layout.addWidget(QLabel(f"类型: {r['category']}"))
            text = QTextEdit()
            text.setText(r.get("text", ""))
            text.setReadOnly(True)
            layout.addWidget(text)
            self.result_tabs.addTab(widget, f"票据 {i+1}")

    def _on_error(self, msg):
        self.process_btn.setEnabled(True)
        self.progress.reset()
        self.status.set_error(msg)
        self.show_message(msg, "error")


class HistoryTab(BaseTab):
    """历史记录管理"""

    def __init__(self, parent=None):
        super().__init__("历史记录", parent)
        self._init_ui()
        self._load_records()

    def _init_ui(self):
        title = QLabel("📚 历史记录管理")
        title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};")
        self.main_layout.addWidget(title)

        search_layout = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索历史记录...")
        search_layout.addWidget(self.search_edit)

        self.type_filter = QComboBox()
        self.type_filter.addItems(["全部", "img_to_word", "word_to_poster", "ocr_assistant", "region_doc", "itinerary", "quote"])
        search_layout.addWidget(self.type_filter)

        search_btn = QPushButton("🔍 搜索")
        search_btn.clicked.connect(self._load_records)
        search_layout.addWidget(search_btn)

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self._load_records)
        search_layout.addWidget(refresh_btn)

        self.main_layout.addLayout(search_layout)

        self.table = EditableTable(["ID", "类型", "标题", "输入文件", "输出文件", "时间"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.main_layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        clear_btn = QPushButton("🗑️ 清空记录")
        clear_btn.clicked.connect(self._clear_all)
        btn_layout.addWidget(clear_btn)
        btn_layout.addStretch()
        self.main_layout.addLayout(btn_layout)

    def _load_records(self):
        rec_type = self.type_filter.currentText()
        if rec_type == "全部":
            rec_type = None
        keyword = self.search_edit.text()
        records = self.history.get_records(record_type=rec_type, keyword=keyword)

        rows = []
        for r in records:
            in_files = ", ".join(r.get("input_files", [])[:2])
            out_files = ", ".join(r.get("output_files", [])[:2])
            rows.append([r["id"], r["type"], r["title"], in_files, out_files, r["created_at"]])

        self.table.set_data(rows)

    def _clear_all(self):
        reply = QMessageBox.question(self, "确认", "确定要清空所有历史记录吗？")
        if reply == QMessageBox.StandardButton.Yes:
            self.history.clear_all()
            self._load_records()
