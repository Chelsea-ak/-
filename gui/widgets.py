"""
GUI 自定义组件
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QMessageBox, QScrollArea, QFrame, QLineEdit,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QTextEdit,
    QSplitter, QGroupBox, QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QFont, QColor, QPalette, QDragEnterEvent, QDropEvent
from pathlib import Path
from typing import List, Callable, Optional
import logging

from config import (
    PRIMARY_COLOR, PRIMARY_DARK, PRIMARY_LIGHT, BG_COLOR,
    CARD_BG, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR,
    SUCCESS_COLOR, WARNING_COLOR, ERROR_COLOR, INFO_COLOR
)

logger = logging.getLogger(__name__)


class DropArea(QFrame):
    """拖拽上传区域"""

    filesDropped = pyqtSignal(list)

    def __init__(self, accept_types: str = "all", parent=None):
        super().__init__(parent)
        self.accept_types = accept_types  # "images", "documents", "all"
        self.setAcceptDrops(True)
        self._setup_ui()

    def _setup_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(f"""
            DropArea {{
                border: 2px dashed {PRIMARY_COLOR};
                border-radius: 8px;
                background-color: {PRIMARY_LIGHT};
                min-height: 120px;
            }}
            DropArea:hover {{
                background-color: #E3F2FD;
                border-color: {PRIMARY_DARK};
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.label = QLabel("📎 拖拽文件到此处上传\n或点击选择文件")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 14px;")
        layout.addWidget(self.label)

        self.btn = QPushButton("选择文件")
        self.btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {PRIMARY_COLOR};
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 20px;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {PRIMARY_DARK};
            }}
        """)
        self.btn.clicked.connect(self._on_click)
        layout.addWidget(self.btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def _on_click(self):
        filters = {
            "images": "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif);;所有文件 (*)",
            "documents": "文档文件 (*.docx *.pdf *.txt);;所有文件 (*)",
            "all": "所有文件 (*);;图片文件 (*.png *.jpg *.jpeg);;文档文件 (*.docx *.pdf)"
        }
        files, _ = QFileDialog.getOpenFileNames(self, "选择文件", "", filters.get(self.accept_types, "所有文件 (*)"))
        if files:
            self.filesDropped.emit(files)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(f"""
                DropArea {{
                    border: 2px solid {PRIMARY_DARK};
                    border-radius: 8px;
                    background-color: #E3F2FD;
                    min-height: 120px;
                }}
            """)

    def dragLeaveEvent(self, event):
        self.setStyleSheet(f"""
            DropArea {{
                border: 2px dashed {PRIMARY_COLOR};
                border-radius: 8px;
                background-color: {PRIMARY_LIGHT};
                min-height: 120px;
            }}
        """)

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet(f"""
            DropArea {{
                border: 2px dashed {PRIMARY_COLOR};
                border-radius: 8px;
                background-color: {PRIMARY_LIGHT};
                min-height: 120px;
            }}
        """)
        urls = event.mimeData().urls()
        files = [url.toLocalFile() for url in urls if url.isLocalFile()]
        if files:
            self.filesDropped.emit(files)


class StatusLabel(QLabel):
    """状态标签，支持成功/警告/错误样式"""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"padding: 6px 12px; border-radius: 4px; font-size: 12px;")
        self.set_info(text)

    def set_success(self, text: str):
        self.setText(f"✅ {text}")
        self.setStyleSheet(f"padding: 6px 12px; border-radius: 4px; font-size: 12px; background-color: #E8F5E9; color: {SUCCESS_COLOR};")

    def set_warning(self, text: str):
        self.setText(f"⚠️ {text}")
        self.setStyleSheet(f"padding: 6px 12px; border-radius: 4px; font-size: 12px; background-color: #FFF3E0; color: {WARNING_COLOR};")

    def set_error(self, text: str):
        self.setText(f"❌ {text}")
        self.setStyleSheet(f"padding: 6px 12px; border-radius: 4px; font-size: 12px; background-color: #FFEBEE; color: {ERROR_COLOR};")

    def set_info(self, text: str):
        self.setText(text)
        self.setStyleSheet(f"padding: 6px 12px; border-radius: 4px; font-size: 12px; background-color: {PRIMARY_LIGHT}; color: {PRIMARY_DARK};")


class EditableTable(QTableWidget):
    """可编辑表格，支持复制粘贴"""

    def __init__(self, headers: List[str], parent=None):
        super().__init__(parent)
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setAlternatingRowColors(True)
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {CARD_BG};
                border: 1px solid {BORDER_COLOR};
                gridline-color: {BORDER_COLOR};
            }}
            QHeaderView::section {{
                background-color: {PRIMARY_COLOR};
                color: white;
                padding: 8px;
                font-weight: bold;
                border: none;
            }}
        """)

    def set_data(self, rows: List[List]):
        self.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                self.setItem(r, c, item)

    def get_data(self) -> List[List]:
        rows = []
        for r in range(self.rowCount()):
            row = []
            for c in range(self.columnCount()):
                item = self.item(r, c)
                row.append(item.text() if item else "")
            rows.append(row)
        return rows

    def get_data_as_dict(self) -> List[dict]:
        headers = [self.horizontalHeaderItem(c).text() for c in range(self.columnCount())]
        rows = self.get_data()
        return [dict(zip(headers, row)) for row in rows]

    def keyPressEvent(self, event):
        # 支持 Ctrl+C 复制
        if event.key() == Qt.Key.Key_C and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            selected = self.selectedItems()
            if selected:
                text = '\t'.join(item.text() for item in selected)
                from PyQt6.QtWidgets import QApplication
                QApplication.clipboard().setText(text)
        else:
            super().keyPressEvent(event)


class ProgressWidget(QWidget):
    """进度条组件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(True)
        self.progress.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {BORDER_COLOR};
                border-radius: 4px;
                text-align: center;
                height: 20px;
            }}
            QProgressBar::chunk {{
                background-color: {PRIMARY_COLOR};
                border-radius: 4px;
            }}
        """)
        layout.addWidget(self.progress)

        self.label = QLabel("")
        layout.addWidget(self.label)

    def set_progress(self, value: int, text: str = ""):
        self.progress.setValue(value)
        if text:
            self.label.setText(text)

    def reset(self):
        self.progress.setValue(0)
        self.label.setText("")


class FileListWidget(QFrame):
    """文件列表组件，显示已选择的文件"""

    removed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.files = []
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet(f"""
            FileListWidget {{
                border: 1px solid {BORDER_COLOR};
                border-radius: 4px;
                background-color: {CARD_BG};
            }}
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)

    def add_files(self, files: List[str]):
        for f in files:
            if f not in self.files:
                self.files.append(f)
                self._add_file_item(f)

    def _add_file_item(self, filepath: str):
        row = QHBoxLayout()
        name_label = QLabel(Path(filepath).name)
        name_label.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 12px;")
        name_label.setToolTip(filepath)
        row.addWidget(name_label)

        remove_btn = QPushButton("×")
        remove_btn.setFixedSize(24, 24)
        remove_btn.setStyleSheet(f"""
            QPushButton {{
                color: {ERROR_COLOR};
                border: none;
                font-weight: bold;
                font-size: 16px;
            }}
            QPushButton:hover {{
                background-color: #FFEBEE;
                border-radius: 4px;
            }}
        """)
        remove_btn.clicked.connect(lambda: self._remove_file(filepath, row_widget))
        row.addWidget(remove_btn)

        row_widget = QWidget()
        row_widget.setLayout(row)
        self.layout.addWidget(row_widget)

    def _remove_file(self, filepath: str, widget: QWidget):
        if filepath in self.files:
            self.files.remove(filepath)
        widget.deleteLater()

    def get_files(self) -> List[str]:
        return self.files.copy()

    def clear(self):
        self.files.clear()
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
