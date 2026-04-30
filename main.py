#!/usr/bin/env python3
"""
易旅调 - 旅游 B2B 计调效率工具
入口文件

运行方式:
    python main.py
或双击运行（Windows）
"""
import sys
import os
import warnings

# 忽略一些不影响运行的警告
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)

# 设置环境变量
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

try:
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont

    from gui.main_window import MainWindow
    from config import APP_NAME

    def main():
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setApplicationVersion("1.0.0")

        # 设置全局字体
        font = QFont("微软雅黑", 10)
        app.setFont(font)

        # 启用高DPI支持
        app.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

        window = MainWindow()
        window.show()

        sys.exit(app.exec())

    if __name__ == "__main__":
        main()

except ImportError as e:
    print(f"启动失败，缺少依赖: {e}")
    print("请先运行安装依赖: pip install -r requirements.txt")
    input("按回车键退出...")
    sys.exit(1)
except Exception as e:
    print(f"启动出错: {e}")
    input("按回车键退出...")
    sys.exit(1)
