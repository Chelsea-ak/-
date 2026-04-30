@echo off
chcp 65001 >nul
echo ==========================================
echo  易旅调 - 依赖安装脚本
echo ==========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 正在升级 pip...
python -m pip install --upgrade pip

echo [2/3] 正在安装依赖包（这可能需要几分钟）...
pip install -r requirements.txt

echo [3/3] 安装完成！
echo.
echo 启动方式:
echo   python main.py
echo.
pause
