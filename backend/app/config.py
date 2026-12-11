"""Load local development settings once, without overriding deployment environment.

The explicit path works whether the server starts from the monorepo or backend/.
Production should supply environment variables through its hosting platform.
"""
from pathlib import Path
from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / '.env', override=False)
