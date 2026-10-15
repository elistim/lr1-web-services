$ErrorActionPreference = "Stop"

Write-Host "[1/3] Раздел 1.5 — Python / NumPy / графики"
python prep/chapter1_5_python_basics.py

Write-Host "[2/3] Раздел 1.6 — обработка изображений"
python prep/chapter1_6_images.py

Write-Host "[3/3] Раздел 1.7 — обработка данных / XML / HDF5"
python prep/chapter1_7_data.py

Write-Host "Готово. Результаты: prep/outputs/"
