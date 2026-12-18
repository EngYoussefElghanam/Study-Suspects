"""Run from backend: python -m app.check_notebook --live"""
import argparse
import os
from types import SimpleNamespace

from app import config  # noqa: F401
from app.ai.providers import AIConfigurationError, PooledGroqProvider, get_provider
from app.services import lecture_pipeline as pipeline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true', help='Send two synthetic notebook prompts to Groq')
    args = parser.parse_args()
    errors = []
    for key, expected, default in [
        ('AI_MODE', 'live', 'disabled'), ('AI_PROVIDER', 'groq', 'openai'),
        ('CONCEPT_EXTRACTION_MODE', 'ai', 'ai'), ('PDF_EXTRACTION_MODE', 'smart', 'hybrid'),
        ('LECTURE_SINGLE_CALL', 'true', 'true'), ('LECTURE_QUALITY_REVIEW', 'true', 'true')]:
        if os.getenv(key, default).strip().lower() != expected:
            errors.append(f'Set {key}={expected}')
    try:
        provider = get_provider()
        if not isinstance(provider, PooledGroqProvider):
            errors.append('Check AI_PROVIDER and AI_BASE_URL. This check requires the official Groq endpoint.')
        else:
            print('Groq credentials configured:', len(provider.pool.keys))
            if os.getenv('AI_MODEL') and os.getenv('GROQ_MODEL') and os.getenv('AI_MODEL') != os.getenv('GROQ_MODEL'):
                print('AI_MODEL overrides GROQ_MODEL. Confirm this is intentional.')
    except AIConfigurationError:
        errors.append('Check AI_TRANSPORT, AI_REQUEST_TIMEOUT, model and server credentials.')
    if os.getenv('PDF_EXTRACTION_PROVIDER', '').strip().lower() in ('auto','paddleocr') and not os.getenv('PADDLEOCR_ACCESS_TOKEN','').strip():
        print('PaddleOCR token missing. Check OCR fallback settings.')
    if os.getenv('APP_ENV') == 'production':
        if not os.getenv('DATABASE_URL','').startswith(('postgresql://','postgresql+psycopg://')):
            errors.append('Configure production PostgreSQL.')
        if os.getenv('STORAGE_BACKEND','').lower() != 'supabase' or not os.getenv('SUPABASE_SERVICE_ROLE_KEY'):
            errors.append('Configure private Supabase storage and server credentials.')
        for name in ('SUPABASE_URL','SUPABASE_PUBLISHABLE_KEY','FRONTEND_ORIGIN'):
            if not os.getenv(name,'').strip():
                errors.append('Missing ' + name)
    if errors:
        for message in errors:
            print(message)
        return 1
    print('Notebook settings OK. This does not verify storage, authentication or database connectivity.')
    if not args.live:
        return 0
    rows = [SimpleNamespace(id=str(i), page_number=i, text_content=text) for i,text in enumerate([
        'Stacks use last-in, first-out order. Push adds an element and pop removes the newest element.',
        'Queues use first-in, first-out order. Enqueue adds an element and dequeue removes the oldest element.'], 1)]
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    saved = []
    for stage in ('map', 'review'):
        job = pipeline.advance(job, rows, None, None, lambda *a: saved.append(a), provider)
        print(stage, job.get('mapping_result' if stage == 'map' else 'review_result'), job.get(stage+'_issue') or '')
    ok = job['mapping_result'] == 'ai' and job['review_result'] == 'reviewed' and bool(saved)
    print('PASS' if ok else 'FAIL — inspect the stage and issue above')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
