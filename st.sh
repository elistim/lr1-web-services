#!/bin/sh
set -eu
export SECRET_KEY="${SECRET_KEY:-ci-secret}"
export RECAPTCHA_PUBLIC_KEY="${RECAPTCHA_PUBLIC_KEY:-test-public}"
export RECAPTCHA_PRIVATE_KEY="${RECAPTCHA_PRIVATE_KEY:-test-private}"
gunicorn --bind 127.0.0.1:5000 wsgi:app &
APP_PID=$!
sleep 3
python - <<'PY'
import urllib.request
try:
    response = urllib.request.urlopen('http://127.0.0.1:5000/captcha', timeout=5)
    assert response.status == 200
    print('HTTP status:', response.status)
finally:
    pass
PY
kill -TERM "$APP_PID"
