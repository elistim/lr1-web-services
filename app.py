"""Flask web application for laboratory work 1, variant 9."""
from __future__ import annotations

import os
import uuid
from io import BytesIO
from pathlib import Path

from flask import Flask, redirect, render_template, send_file, session, url_for
from flask_wtf import FlaskForm, RecaptchaField
from flask_wtf.file import FileAllowed, FileField
from wtforms import FloatField, SelectField, SubmitField
from wtforms.validators import InputRequired, NumberRange, Optional
from werkzeug.utils import secure_filename

from image_processing import change_channel_intensity, load_rgb_image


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


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "lr1-variant9-development-key",
        ),
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        WTF_CSRF_ENABLED=True,
        RECAPTCHA_PUBLIC_KEY=os.environ.get("RECAPTCHA_PUBLIC_KEY"),
        RECAPTCHA_PRIVATE_KEY=os.environ.get("RECAPTCHA_PRIVATE_KEY"),
    )

    if test_config:
        app.config.update(test_config)

    if not app.config.get("TESTING"):
        if not app.config.get("RECAPTCHA_PUBLIC_KEY"):
            raise RuntimeError("Не задан RECAPTCHA_PUBLIC_KEY")
        if not app.config.get("RECAPTCHA_PRIVATE_KEY"):
            raise RuntimeError("Не задан RECAPTCHA_PRIVATE_KEY")

    class CaptchaForm(FlaskForm):
        recaptcha = RecaptchaField()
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

    @app.route("/captcha", methods=["GET", "POST"])
    def captcha():
        # CAPTCHA выполняется один раз за текущую сессию браузера.
        if session.get("captcha_ok"):
            return redirect(url_for("index"))

        form = CaptchaForm()

        if form.validate_on_submit():
            session["captcha_ok"] = True
            return redirect(url_for("index"))

        return render_template("captcha.html", form=form)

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
