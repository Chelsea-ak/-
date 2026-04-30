#!/bin/bash
echo "=========================================="
echo "  易旅调 - 依赖安装脚本"
echo "=========================================="
echo ""

if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到 Python3，请先安装 Python 3.8+"
    exit 1
fi

echo "[1/3] 正在升级 pip..."
python3 -m pip install --upgrade pip

echo "[2/3] 正在安装依赖包（这可能需要几分钟）..."
pip3 install -r requirements.txt

echo "[3/3] 安装完成！"
echo ""
echo "启动方式:"
echo "  python3 main.py"
echo ""
