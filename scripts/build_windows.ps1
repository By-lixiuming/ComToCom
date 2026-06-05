$ErrorActionPreference = "Stop"

Write-Host ">>> 安装项目依赖..."
python -m pip install -e ".[dev]"

Write-Host ">>> 安装 Nuitka..."
python -m pip install nuitka ordered-set

Write-Host ">>> 构建 Windows 可执行文件 (Nuitka)..."
python -m nuitka `
  --standalone `
  --onefile `
  --enable-plugin=pyqt6 `
  --windows-console-mode=disable `
  --include-package=comtocom `
  --assume-yes-for-downloads `
  --output-dir=dist `
  --output-filename=ComToCom.exe `
  src/comtocom/app.py

Write-Host ">>> 构建完成，输出位于 dist\ComToCom.exe"
