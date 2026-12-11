"""Hosted PaddleOCR document jobs (no PaddlePaddle runtime needed).

API contract: official PaddleOCR SDK _http, _core and _poller modules.
Only the original PDF is submitted; signed result URLs never receive credentials.
"""
import json
import os
import re
from urllib.parse import urlsplit

import httpx

from app.ai.providers import AIConfigurationError, AIInvalidResponse, AIProviderError

JOBS_URL = 'https://paddleocr.aistudio-app.com/api/v2/ocr/jobs'
DEFAULT_MODEL = 'PaddleOCR-VL-1.6'
MAX_RESULT_BYTES = 32 * 1024 * 1024
MAX_MARKDOWN_CHARS = 600_000
PADDLE_LABEL = '[PaddleOCR page transcription — verify against original PDF]'


class PaddleError(AIProviderError):
    @property
    def public_reason(self):
        return {401:'PaddleOCR authentication failed; check the access token.',
                403:'PaddleOCR access denied; check your account and model access.',
                429:'PaddleOCR quota or rate limit reached.',
                400:'PaddleOCR rejected the PDF or model options.',
                404:'PaddleOCR job or result no longer available.'}.get(self.status,
                'PaddleOCR temporarily unavailable; your lecture is saved.')


def _check(response):
    if not response.is_success:
        try:
            delay = float(response.headers.get('Retry-After', '0'))
            delay = delay if 0 < delay < 604800 else None
        except ValueError:
            delay = None
        raise PaddleError('PaddleOCR request failed.', status=response.status_code, retry_after=delay)


def _data(response):
    _check(response)
    try:
        payload = response.json()
        if payload.get('code', 0) not in (0, None):
            raise PaddleError('PaddleOCR rejected the operation.')
        if not isinstance(payload['data'], dict):
            raise TypeError()
        return payload['data']
    except (ValueError, KeyError, AttributeError, TypeError) as exc:
        raise AIInvalidResponse('Unexpected PaddleOCR response.') from exc


def _headers():
    token = os.getenv('PADDLEOCR_ACCESS_TOKEN', '').strip()
    if not token:
        raise AIConfigurationError('Set PADDLEOCR_ACCESS_TOKEN in backend/.env.')
    return {'Authorization': f'Bearer {token}'}


def submit(pdf):
    model = os.getenv('PADDLEOCR_MODEL', DEFAULT_MODEL).strip()
    if model not in ('PaddleOCR-VL', 'PaddleOCR-VL-1.5', 'PaddleOCR-VL-1.6', 'PaddleOCR-VL-1.8'):
        raise AIConfigurationError('Choose a supported PaddleOCR-VL model.')
    headers = _headers()
    # No pageRanges: parse the complete file. Disable page restructuring so
    # source references retain their original page numbering.
    options = {'useChartRecognition': os.getenv('PADDLEOCR_CHART_RECOGNITION', 'true').strip().lower() != 'false', 'restructurePages': False, 'visualize': False}
    try:
        with httpx.Client(timeout=90, follow_redirects=False) as client:
            data = _data(client.post(JOBS_URL, headers=headers,
                data={'model': model, 'optionalPayload': json.dumps(options)},
                files={'file': ('lecture.pdf', pdf, 'application/pdf')}))
    except httpx.RequestError as exc:
        raise PaddleError('PaddleOCR submission connection failed.') from exc
    job = data.get('jobId')
    if not isinstance(job, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', job):
        raise AIInvalidResponse('PaddleOCR did not return a valid job ID.')
    return job


def status(job):
    if not isinstance(job, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', job):
        raise AIInvalidResponse('Invalid saved PaddleOCR job ID.')
    headers = _headers()
    try:
        with httpx.Client(timeout=30, follow_redirects=False) as client:
            return _data(client.get(f'{JOBS_URL}/{job}', headers=headers))
    except httpx.RequestError as exc:
        raise PaddleError('PaddleOCR status connection failed.') from exc


def _result_url(url):
    # Official API uses signed Baidu object-storage URLs. Restrict the destination
    # and never follow redirects or forward the API token to the result host.
    if not isinstance(url, str):
        raise AIInvalidResponse('PaddleOCR did not return a result URL.')
    parsed = urlsplit(url)
    host = parsed.hostname or ''
    if (parsed.scheme != 'https' or parsed.username or parsed.password or
            parsed.port not in (None, 443) or not any(host == suffix or host.endswith('.'+suffix)
            for suffix in ('bcebos.com', 'baidubce.com', 'aistudio-app.com'))):
        raise AIInvalidResponse('Unexpected PaddleOCR result host.')
    return url


def parse_pages(text, expected_pages):
    """Use the documented ordered JSONL layoutParsingResults, without renumbering missing pages."""
    pages = []
    try:
        for line in text.splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            for page in payload['result']['layoutParsingResults']:
                markdown = page['markdown']['text']
                if not isinstance(markdown, str):
                    raise TypeError()
                # Remove image link syntax/HTML image elements, not formulas or
                # tables. The original PDF remains available to inspect diagrams.
                markdown = re.sub(r'!\[[^\]]*\]\([^\n)]*\)', '', markdown)
                markdown = re.sub(r'<img\b[^>]*>', '', markdown, flags=re.I)
                pages.append(markdown.strip())
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise AIInvalidResponse('Malformed PaddleOCR document result.') from exc
    if len(pages) != expected_pages:
        raise AIInvalidResponse('PaddleOCR returned an incomplete page list; no pages were renumbered.')
    if sum(map(len, pages)) > MAX_MARKDOWN_CHARS:
        raise AIInvalidResponse('PaddleOCR result exceeds the supported lecture text limit.')
    return pages


def fetch(data, expected_pages):
    urls = data.get('resultUrl')
    url = _result_url(urls.get('jsonUrl') if isinstance(urls, dict) else None)
    raw = bytearray()
    try:
        with httpx.Client(timeout=60, follow_redirects=False) as client:
            with client.stream('GET', url) as response:
                _check(response)
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > MAX_RESULT_BYTES:
                        raise AIInvalidResponse('PaddleOCR result is too large.')
    except httpx.RequestError as exc:
        raise PaddleError('PaddleOCR result download failed.') from exc
    try:
        return parse_pages(raw.decode('utf-8-sig'), expected_pages)
    except UnicodeError as exc:
        raise AIInvalidResponse('PaddleOCR result encoding is invalid.') from exc
