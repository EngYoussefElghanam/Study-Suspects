"""Private file persistence: local dev or Supabase private bucket (server-only credentials)."""
import os
from pathlib import Path
import httpx


def store_pdf(data: bytes, storage_path: str) -> str:
    mode = os.getenv('STORAGE_BACKEND', 'local').lower()
    if mode == 'supabase':
        url = os.getenv('SUPABASE_URL', '').rstrip('/')
        secret = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
        bucket = os.getenv('SUPABASE_STORAGE_BUCKET', 'lecture-documents')
        if not url or not secret:
            raise RuntimeError('Private Supabase Storage is not configured')
        # Object names are UUID-derived and paths are server-generated; bucket must be private.
        endpoint = f'{url}/storage/v1/object/{bucket}/{storage_path}'
        with httpx.Client(timeout=25.0) as client:
            response = client.post(endpoint, content=data, headers={
                'apikey': secret, 'Authorization': f'Bearer {secret}',
                'Content-Type': 'application/pdf', 'x-upsert': 'false',
            })
        if response.status_code not in (200, 201):
            raise RuntimeError(f'Private storage upload failed ({response.status_code})')
        return f'supabase:{bucket}/{storage_path}'
    if mode == 'local' and os.getenv('APP_ENV', 'development') != 'production':
        root = Path(os.getenv('PRIVATE_UPLOAD_DIR', './private_uploads')).resolve()
        path = (root / storage_path).resolve()
        if not path.is_relative_to(root):
            raise RuntimeError('Invalid upload destination')
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with path.open('xb') as stream:
            stream.write(data)
        path.chmod(0o600)
        return f'local:{path}'
    raise RuntimeError('Production requires STORAGE_BACKEND=supabase with a private bucket')


def _local_path(storage_path):
    root = Path(os.getenv('PRIVATE_UPLOAD_DIR', './private_uploads')).resolve()
    path = Path(storage_path.removeprefix('local:')).resolve()
    if not path.is_relative_to(root) or os.getenv('APP_ENV') == 'production':
        raise RuntimeError('Invalid local storage path')
    return path


def _remote(storage_path, method):
    from urllib.parse import quote
    url = os.getenv('SUPABASE_URL', '').rstrip('/')
    secret = os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
    bucket = os.getenv('SUPABASE_STORAGE_BUCKET', 'lecture-documents')
    name = storage_path.removeprefix('supabase:')
    if not url or not secret or not name.startswith(bucket + '/'):
        raise RuntimeError('Storage configuration is invalid')
    with httpx.Client(timeout=25) as client:
        res = client.request(method, f'{url}/storage/v1/object/{quote(name, safe="/")}',
            headers={'apikey': secret, 'Authorization': f'Bearer {secret}'})
        # Deletion is safe to retry if the object has already disappeared.
        if method == "DELETE" and res.status_code == 404:
            return b""
        res.raise_for_status()
        return res.content


def read_pdf(storage_path):
    if storage_path.startswith('local:'):
        return _local_path(storage_path).read_bytes()
    if storage_path.startswith('supabase:'):
        return _remote(storage_path, 'GET')
    raise RuntimeError('Unknown storage backend')


def delete_pdf(storage_path):
    if storage_path.startswith('local:'):
        _local_path(storage_path).unlink(missing_ok=True)
    elif storage_path.startswith('supabase:'):
        _remote(storage_path, 'DELETE')
    else:
        raise RuntimeError('Unknown storage backend')
