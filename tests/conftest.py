import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# The module-level WSGI app reads the environment during import.
os.environ.setdefault("RECAPTCHA_PUBLIC_KEY", "test-public")
os.environ.setdefault("RECAPTCHA_PRIVATE_KEY", "test-private")
os.environ.setdefault("SECRET_KEY", "test-secret")
