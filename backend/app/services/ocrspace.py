"""Optional OCR.space text-only backup (free plan: single image <= 1 MB)."""
import os
import time
from threading import Lock
import httpx

from app.ai.providers import AIConfigurationError, AIInvalidResponse, AIProviderError
from app.services.study_text import clean_source_text

URL = 'https://api.ocr.space/parse/image'
MAX_IMAGE_BYTES = 950_000
MAX_TEXT_CHARS = 32_000
_cooldown_lock = Lock()
_cooldown_until = 0.0


def configured():
    return bool(os.getenv('OCRSPACE_API_KEY', '').strip())


def recognize(image):
    global _cooldown_until
    key = os.getenv('OCRSPACE_API_KEY', '').strip()
    if not key:
        raise AIConfigurationError('OCR.space backup is not configured.')
    if not image or len(image) > MAX_IMAGE_BYTES:
        raise AIInvalidResponse('Backup OCR image exceeds the free plan size limit.')
    with _cooldown_lock:
        if time.monotonic() < _cooldown_until:
            raise AIProviderError('Backup OCR rate-limit cooldown.', status=429)
    try:
        with httpx.Client(timeout=25, follow_redirects=False) as client:
            response = client.post(URL, headers={'apikey': key},
                files={'file': ('page.jpg', image, 'image/jpeg')},
                data={'OCREngine': '2', 'language': 'eng', 'isOverlayRequired': 'false',
                      'isCreateSearchablePdf': 'false'})
        if response.status_code == 429:
            try:
                delay = float(response.headers.get('Retry-After', '600'))
                if not 0 < delay <= 604800:
                    delay = 600
            except ValueError:
                delay = 600
            with _cooldown_lock:
                _cooldown_until = max(_cooldown_until, time.monotonic() + delay)
        if not response.is_success:
            raise AIProviderError('Backup OCR request failed.', status=response.status_code)
        data = response.json()
        if not isinstance(data, dict) or data.get('IsErroredOnProcessing') is not False:
            raise AIInvalidResponse('Backup OCR could not read the page.')
        results = data.get('ParsedResults')
        if data.get('OCRExitCode') != 1 or not isinstance(results, list) or len(results) != 1:
            raise AIInvalidResponse('Backup OCR did not return a complete page.')
        page = results[0]
        if page.get('FileParseExitCode') != 1 or not isinstance(page.get('ParsedText'), str):
            raise AIInvalidResponse('Backup OCR did not return readable text.')
        text = page['ParsedText']
        if len(text) > MAX_TEXT_CHARS:
            raise AIInvalidResponse('Backup OCR result exceeds the supported page length.')
        return clean_source_text(text)
    except httpx.RequestError as exc:
        raise AIProviderError('Backup OCR connection failed.') from exc
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise AIInvalidResponse('Invalid backup OCR response.') from exc
