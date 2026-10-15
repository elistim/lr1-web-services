import os

os.environ.setdefault("RECAPTCHA_PUBLIC_KEY", "test-public")
os.environ.setdefault("RECAPTCHA_PRIVATE_KEY", "test-private")
os.environ.setdefault("SECRET_KEY", "test-secret")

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
