import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
def configured(name: str) -> str:
    return os.environ.get(name, '').strip()
