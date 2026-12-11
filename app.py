"""Flask web application for laboratory work 1, variant 9."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
import time
import uuid
from datetime import date
from io import BytesIO
from pathlib import Path

from flask import Flask, make_response, redirect, render_template, send_file, session, url_for
from flask_wtf import FlaskForm, RecaptchaField
from flask_wtf.file import FileAllowed, FileField
from PIL import Image, ImageDraw, ImageFont
from wtforms import FloatField, SelectField, StringField, SubmitField
from wtforms.validators import InputRequired, NumberRange, Optional
from werkzeug.utils import secure_filename

from image_processing import change_channel_intensity, load_rgb_image


VERIFY_TOKEN = 'TUSUR-TIMOSHENKO-20261106-E781D95B'
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

EXPORT_FORMATS = {
    "png": {
        "extension": "png",
        "pillow_format": "PNG",
        "mimetype": "image/png",
        "save_kwargs": {"optimize": True},
    },
    "jpeg": {
        "extension": "jpg",
        "pillow_format": "JPEG",
        "mimetype": "image/jpeg",
        "save_kwargs": {"quality": 95, "optimize": True},
    },
    "webp": {
        "extension": "webp",
        "pillow_format": "WEBP",
        "mimetype": "image/webp",
        "save_kwargs": {"quality": 95},
    },
}


def normalize_html(html: str) -> str:
    """Canonical form used by the TUSUR verification checker."""
    lines = (line.strip() for line in html.splitlines())
    return "\n".join(re.sub(r"\s+", " ", line) for line in lines if line)


def captcha_image(code: str) -> str:
    """Draw a short challenge in memory, without uploading it to a service."""
    image = Image.new("RGB", (184, 58), "#f3f5f7")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=32)
    for i, char in enumerate(code):
        draw.text((10 + 33 * i, 5 + secrets.randbelow(10)), char,
                  font=font, fill="#16385a")
    for _ in range(4):
        draw.line((0, secrets.randbelow(58), 184, secrets.randbelow(58)),
                  fill="#79a1bd")
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        WTF_CSRF_ENABLED=True,
        RECAPTCHA_PUBLIC_KEY=os.environ.get("RECAPTCHA_PUBLIC_KEY"),
        RECAPTCHA_PRIVATE_KEY=os.environ.get("RECAPTCHA_PRIVATE_KEY"),
    )

    if test_config:
        app.config.update(test_config)

    use_google = bool(app.config.get("RECAPTCHA_PUBLIC_KEY"))
    if use_google != bool(app.config.get("RECAPTCHA_PRIVATE_KEY")):
        raise RuntimeError("Для reCAPTCHA требуются оба ключа")

    class CaptchaForm(FlaskForm):
        if use_google:
            recaptcha = RecaptchaField()
        else:
            answer = StringField("Код с картинки", validators=[InputRequired()])
        submit = SubmitField("Продолжить")

    class ImageForm(FlaskForm):
        image = FileField(
            "Изображение",
            validators=[
                Optional(),
                FileAllowed(
                    ["jpg", "jpeg", "png"],
                    "Допустимы только изображения JPG и PNG.",
                ),
            ],
        )

        red_factor = FloatField(
            "Коэффициент R",
            default=1.0,
            validators=[InputRequired(), NumberRange(min=0.0, max=2.0)],
        )
        green_factor = FloatField(
            "Коэффициент G",
            default=1.0,
            validators=[InputRequired(), NumberRange(min=0.0, max=2.0)],
        )
        blue_factor = FloatField(
            "Коэффициент B",
            default=1.0,
            validators=[InputRequired(), NumberRange(min=0.0, max=2.0)],
        )

        output_format = SelectField(
            "Формат сохранения",
            choices=[
                ("png", "PNG"),
                ("jpeg", "JPEG"),
                ("webp", "WEBP"),
            ],
            default="png",
        )

        submit = SubmitField("Сохранить изображение")

    def get_current_source() -> tuple[str | None, Path | None]:
        """Return current uploaded image name and path if it still exists."""
        source_name = session.get("source_name")

        if not source_name:
            return None, None

        source_path = UPLOAD_DIR / source_name

        if not source_path.exists():
            session.pop("source_name", None)
            session.pop("source_original_name", None)
            return None, None

        return source_name, source_path

    @app.get("/verify")
    def verify():
        html = render_template(
            "verify.html",
            token=VERIFY_TOKEN,
            today=date.today().isoformat(),
        )
        normalized = normalize_html(html).encode("utf-8")
        response = make_response(html)
        response.headers["X-Verify-Hash"] = hashlib.sha256(normalized).hexdigest()
        response.cache_control.no_store = True
        return response

    @app.route("/captcha", methods=["GET", "POST"])
    def captcha():
        # CAPTCHA выполняется один раз за текущую сессию браузера.
        if session.get("captcha_ok"):
            return redirect(url_for("index"))

        form = CaptchaForm()

        def signature(nonce: str, text: str) -> str:
            message = f"{nonce}:{text}".encode("utf-8")
            return hmac.new(app.secret_key.encode(), message, "sha256").hexdigest()

        if form.validate_on_submit():
            challenge = session.pop("challenge", None)
            if use_google or (
                challenge and time.time() < challenge["expires"]
                and hmac.compare_digest(
                    challenge["digest"],
                    signature(challenge["nonce"], form.answer.data.strip().upper()),
                )
            ):
                session["captcha_ok"] = True
                return redirect(url_for("index"))
            form.answer.errors.append("Введите код с новой картинки.")

        picture = None
        if not use_google:
            code = "".join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ")
                           for _ in range(5))
            nonce = secrets.token_hex(16)
            session["challenge"] = dict(nonce=nonce, digest=signature(nonce, code),
                                        expires=time.time() + 300)
            picture = captcha_image(code)
        return render_template("captcha.html", form=form, picture=picture)

    @app.route("/", methods=["GET", "POST"])
    def index():
        if not session.get("captcha_ok"):
            return redirect(url_for("captcha"))

        form = ImageForm()
        source_name, source_path = get_current_source()

        if form.validate_on_submit():
            upload = form.image.data

            # Новый файл заменяет текущий файл пользователя.
            if upload and upload.filename:
                original_name = secure_filename(upload.filename) or "image.png"
                suffix = Path(original_name).suffix.lower() or ".png"
                new_source_name = f"{uuid.uuid4().hex}_source{suffix}"
                new_source_path = UPLOAD_DIR / new_source_name
                upload.save(new_source_path)

                # Удаляем предыдущий исходник этой сессии, если он ещё существует.
                if source_path and source_path.exists() and source_path != new_source_path:
                    try:
                        source_path.unlink()
                    except OSError:
                        pass

                source_name = new_source_name
                source_path = new_source_path
                session["source_name"] = source_name
                session["source_original_name"] = original_name

            if not source_name or not source_path:
                form.image.errors.append("Сначала выберите изображение.")
                return render_template(
                    "index.html",
                    form=form,
                    current_source=None,
                )

            image = load_rgb_image(source_path)
            changed = change_channel_intensity(
                image,
                form.red_factor.data,
                form.green_factor.data,
                form.blue_factor.data,
            )

            settings = EXPORT_FORMATS[form.output_format.data]
            buffer = BytesIO()
            changed.save(
                buffer,
                format=settings["pillow_format"],
                **settings["save_kwargs"],
            )
            buffer.seek(0)

            original_name = session.get("source_original_name", "image.png")
            original_stem = Path(original_name).stem or "image"
            download_name = (
                f"{original_stem}_processed.{settings['extension']}"
            )

            return send_file(
                buffer,
                mimetype=settings["mimetype"],
                as_attachment=True,
                download_name=download_name,
            )

        current_source = None
        if source_name and source_path:
            current_source = f"uploads/{source_name}"

        return render_template(
            "index.html",
            form=form,
            current_source=current_source,
        )

    @app.route("/reset")
    def reset():
        source_name, source_path = get_current_source()
        if source_name and source_path:
            try:
                source_path.unlink()
            except OSError:
                pass

        session.clear()
        return redirect(url_for("captcha"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
