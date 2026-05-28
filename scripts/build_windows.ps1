$ErrorActionPreference = "Stop"

Write-Host ">>> 安装项目依赖..."
python -m pip install -e ".[dev]"

Write-Host ">>> 安装 PyInstaller..."
python -m pip install pyinstaller

Write-Host ">>> 构建 Windows 可执行文件..."
pyinstaller --name ComToCom --windowed --paths src src/comtocom/app.py

Write-Host ">>> 构建完成，输出位于 dist\ComToCom"
