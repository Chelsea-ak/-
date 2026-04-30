"""
GUI 主窗口
"""
import sys
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QStatusBar, QApplication, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon

from config import (
    APP_NAME, APP_WIDTH, APP_HEIGHT,
    PRIMARY_COLOR, PRIMARY_DARK, BG_COLOR,
    CARD_BG, TEXT_PRIMARY
)
from gui.tabs import (
    ImageToWordTab, WordToPosterTab, OCRAssistantTab,
    RegionDocTab, ItineraryTab, QuoteTab,
    ReceiptSplitterTab, HistoryTab
)


class MainWindow(QMainWindow):
    """易旅调主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1200, 800)
        self.resize(APP_WIDTH, APP_HEIGHT)
        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self):
        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 顶部标题栏
        header = QWidget()
        header.setFixedHeight(60)
        header.setStyleSheet(f"background-color: {PRIMARY_COLOR};")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)

        title = QLabel("🌍 易旅调")
        title.setStyleSheet("color: white; font-size: 22px; font-weight: bold;")
        header_layout.addWidget(title)

        subtitle = QLabel("旅游计调效率工具")
        subtitle.setStyleSheet("color: rgba(255,255,255,0.85); font-size: 13px;")
        header_layout.addWidget(subtitle)
        header_layout.addStretch()

        version = QLabel("v1.0")
        version.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 12px;")
        header_layout.addWidget(version)

        layout.addWidget(header)

        # 标签页
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        self.tabs.setDocumentMode(False)
        self.tabs.setMovable(False)

        # 添加各功能标签页
        self.tabs.addTab(ImageToWordTab(), "📷 图片转Word")
        self.tabs.addTab(WordToPosterTab(), "📄 Word转宣传图")
        self.tabs.addTab(OCRAssistantTab(), "🔍 OCR报价助手")
        self.tabs.addTab(RegionDocTab(), "🗺️ 地区文档归纳")
        self.tabs.addTab(ItineraryTab(), "📋 行程模板")
        self.tabs.addTab(QuoteTab(), "💰 自动报价")
        self.tabs.addTab(ReceiptSplitterTab(), "✂️ 票据切分")
        self.tabs.addTab(HistoryTab(), "📚 历史记录")

        layout.addWidget(self.tabs)

        # 状态栏
        self.status_bar = QStatusBar()
        self.status_bar.showMessage("就绪")
        self.setStatusBar(self.status_bar)

    def _apply_styles(self):
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {BG_COLOR};
            }}
            QTabWidget::pane {{
                border: none;
                background-color: {BG_COLOR};
            }}
            QTabBar::tab {{
                padding: 10px 18px;
                background-color: {CARD_BG};
                border: 1px solid #E0E0E0;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                font-size: 13px;
                color: {TEXT_PRIMARY};
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: {PRIMARY_COLOR};
                color: white;
                font-weight: bold;
            }}
            QTabBar::tab:hover:!selected {{
                background-color: #E3F2FD;
            }}
            QGroupBox {{
                font-weight: bold;
                border: 1px solid {PRIMARY_LIGHT};
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 8px;
                color: {TEXT_PRIMARY};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
            }}
            QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
                padding: 6px 10px;
                border: 1px solid #BDBDBD;
                border-radius: 4px;
                background-color: white;
                font-size: 13px;
            }}
            QLineEdit:focus, QTextEdit:focus {{
                border: 1px solid {PRIMARY_COLOR};
            }}
            QComboBox::drop-down {{
                border: none;
                padding-right: 8px;
            }}
            QScrollArea {{
                border: none;
            }}
        """)

    def closeEvent(self, event):
        reply = QMessageBox.question(
            self, "确认退出",
            "确定要退出易旅调吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            event.accept()
        else:
            event.ignore()
