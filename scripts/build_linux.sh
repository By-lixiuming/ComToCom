#!/usr/bin/env bash
set -euo pipefail

echo ">>> 安装项目依赖..."
python -m pip install -e .[dev]

echo ">>> 安装 PyInstaller..."
python -m pip install pyinstaller

echo ">>> 构建 Linux 可执行文件..."
pyinstaller --name ComToCom --windowed --paths src src/comtocom/app.py

echo ">>> 构建完成，输出位于 dist/ComToCom"
