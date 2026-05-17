python -m pip install -e .[dev]
python -m pip install pyinstaller
pyinstaller --name ComToCom --windowed --paths src src/comtocom/app.py
