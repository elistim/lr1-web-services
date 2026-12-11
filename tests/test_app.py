import re
from io import BytesIO

from PIL import Image

import app as application
from app import create_app


def test_captcha_page_is_available():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
    client = app.test_client()
    response = client.get("/captcha")
    assert response.status_code == 200
    assert "Проверка на робота" in response.get_data(as_text=True)


def test_index_redirects_to_captcha_without_session():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 302
    assert "/captcha" in response.headers["Location"]


def test_image_challenge_and_export(monkeypatch, tmp_path):
    config = {"TESTING": True, "RECAPTCHA_PUBLIC_KEY": None,
              "RECAPTCHA_PRIVATE_KEY": None}
    client = create_app(config).test_client()
    monkeypatch.setattr(application, "UPLOAD_DIR", tmp_path)
    expected = []
    draw = application.captcha_image

    def render_challenge(code):
        expected.append(code)
        return draw(code)

    monkeypatch.setattr(application, "captcha_image", render_challenge)

    def csrf(response):
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"',
                         response.get_data(as_text=True))[1]

    page = client.get("/captcha")
    assert b"data:image/png;base64," in page.data
    retry = client.post("/captcha", data={"answer": "?", "csrf_token": csrf(page)})
    assert len(expected) == 2 and retry.status_code == 200
    index = client.post("/captcha", data={"answer": expected[-1],
                        "csrf_token": csrf(retry)}, follow_redirects=True)
    assert index.request.path == "/"

    source = BytesIO()
    Image.new("RGB", (1, 1), (100, 120, 200)).save(source, format="PNG")
    source.seek(0)
    result = client.post("/", data={
        "image": (source, "pixel.png"), "red_factor": "1.5",
        "green_factor": "0.5", "blue_factor": "2.0", "output_format": "png",
        "csrf_token": csrf(index),
    })
    assert result.mimetype == "image/png"
    with Image.open(BytesIO(result.data)) as output:
        assert output.getpixel((0, 0)) == (150, 60, 255)
