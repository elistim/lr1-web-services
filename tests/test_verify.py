import hashlib
import re
from datetime import date

from app import VERIFY_TOKEN, create_app, normalize_html


def test_normalize_html():
    source = "  <p>\tA   B</p>  \r\n \t\r\n  <p>C</p>\n\n"
    expected = "<p> A B</p>\n<p>C</p>"
    assert normalize_html(source) == expected
    assert normalize_html(expected) == expected


def test_verify_public_html_and_hash():
    client = create_app({"TESTING": True}).test_client()
    before = date.today().isoformat()
    response = client.get("/verify")
    after = date.today().isoformat()
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert response.cache_control.no_store
    html = response.get_data(as_text=True)
    assert f"<code>{VERIFY_TOKEN}</code>" in html
    assert any(f"<time>{day}</time>" in html for day in (before, after))

    # Compute the reference independently from the actual response.
    lines = [" ".join(line.split()) for line in html.split("\n") if line.strip()]
    expected = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
    digest = response.headers["X-Verify-Hash"]
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == expected
