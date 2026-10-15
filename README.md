# ЛР №1, вариант 9 — Flask RGB image processing

Веб-приложение изменяет интенсивность каналов R/G/B. Предварительный результат и RGB-гистограммы обновляются в браузере сразу при перемещении ползунков. Кнопка «Сохранить изображение» отправляет коэффициенты Flask-серверу, который повторно обрабатывает исходный файл в полном разрешении и возвращает PNG, JPEG или WEBP.

Перед входом используется Google reCAPTCHA v2. Успешная проверка сохраняется в Flask session и повторно в рамках текущей сессии не запрашивается.

## Запуск

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY="replace-me"
$env:RECAPTCHA_PUBLIC_KEY="SITE_KEY"
$env:RECAPTCHA_PRIVATE_KEY="SECRET_KEY"
python app.py
```

Открыть: `http://localhost:5000/`.

## Подготовительные задания первой главы

```powershell
pip install -r requirements-prep.txt
python prep/chapter1_5_python_basics.py
python prep/chapter1_6_images.py
python prep/chapter1_7_data.py
```

Результаты появятся в `prep/outputs/`.

## Проверка

```powershell
pip install pytest
$env:RECAPTCHA_PUBLIC_KEY="test-public"
$env:RECAPTCHA_PRIVATE_KEY="test-private"
pytest -q
```

В проект также включены `.travis.yml` по методическим указаниям и современный эквивалент `.github/workflows/tests.yml`.
