import json
from types import SimpleNamespace
import httpx
import pytest
from app.services import paddleocr as ocr, lecture_pipeline as p
from app.ai.providers import AIInvalidResponse, AIConfigurationError


def result(*pages):
    return '\n'.join(json.dumps({'result': {'layoutParsingResults': [{'markdown': {'text': text}}]}}) for text in pages)


def test_parse_preserves_math_tables_and_page_order():
    pages = ocr.parse_pages(result(r'$$X^TX\theta=X^Ty$$', '|x|y|\n|-|-|\n|1|2|', '![](figure.png)'), 3)
    assert pages == [r'$$X^TX\theta=X^Ty$$', '|x|y|\n|-|-|\n|1|2|', '']
    with pytest.raises(AIInvalidResponse, match='incomplete'):
        ocr.parse_pages(result('One page'), 2)


def test_submit_poll_download_http_contract(monkeypatch):
    monkeypatch.setenv('PADDLEOCR_ACCESS_TOKEN', 'test-secret')
    monkeypatch.setenv('PADDLEOCR_MODEL', 'PaddleOCR-VL-1.6')
    calls = []
    def handle(req):
        calls.append(req)
        if req.method == 'POST':
            assert req.url == ocr.JOBS_URL
            assert req.headers['Authorization'] == 'Bearer test-secret'
            assert b'PaddleOCR-VL-1.6' in req.content and b'%PDF-fake' in req.content
            assert b'pageRanges' not in req.content
            return httpx.Response(200, json={'code':0,'data':{'jobId':'job-1'}})
        if req.url.host == 'paddleocr.aistudio-app.com':
            return httpx.Response(200,json={'code':0,'data':{'state':'done','resultUrl':{'jsonUrl':'https://test.bcebos.com/result.jsonl?signature=x'}}})
        assert 'Authorization' not in req.headers
        return httpx.Response(200,text=result('Text page','Math page'))
    real = httpx.Client
    monkeypatch.setattr(ocr.httpx, 'Client', lambda **kw: real(transport=httpx.MockTransport(handle), **kw))
    job=ocr.submit(b'%PDF-fake')
    assert ocr.fetch(ocr.status(job),2)==['Text page','Math page']
    assert len(calls)==3


def test_missing_token_and_untrusted_result_host(monkeypatch):
    monkeypatch.delenv('PADDLEOCR_ACCESS_TOKEN', raising=False)
    with pytest.raises(AIConfigurationError):ocr.submit(b'%PDF')
    with pytest.raises(AIInvalidResponse):ocr.fetch({'resultUrl':{'jsonUrl':'https://localhost/private'}},1)


def test_quota_preserves_provider_identity(monkeypatch):
    response=httpx.Response(429,headers={'Retry-After':'120'})
    with pytest.raises(ocr.PaddleError) as err:ocr._check(response)
    assert err.value.retry_after==120 and 'PaddleOCR' in err.value.public_reason


def test_checkpoint_does_not_resubmit_and_does_not_call_groq(monkeypatch):
    calls=[]; passages=[]
    monkeypatch.setattr(ocr,'submit',lambda data:calls.append(data) or 'job-1')
    monkeypatch.setattr(ocr,'status',lambda id:{'state':'running','extractProgress':{'extractedPages':1}})
    monkeypatch.setattr(p,'get_provider',lambda:pytest.fail('Groq must not initialize during extraction'))
    def advance(job):return p.advance(job,[],lambda:b'pdf',lambda page,text:passages.append((page,text)),lambda *a:None)
    job=advance(p.new_job([1,2], 'paddleocr'))
    assert job['paddle_job_id']=='job-1' and calls==[b'pdf']
    # A poll before its due time makes no external request.
    assert advance(job)['paddle_progress']==0
    job['poll_at']=None; job=advance(job)
    assert p.public_progress(job)['visual_done']==1
    monkeypatch.setattr(ocr,'status',lambda id:{'state':'done'})
    monkeypatch.setattr(ocr,'fetch',lambda data,count:['Page one content',r'$x^2$'])
    job['poll_at']=None; job=advance(job)
    assert job['phase']=='map' and len(passages)==2 and calls==[b'pdf']
    rows=[SimpleNamespace(id='native',page_number=1,text_content='Native'),SimpleNamespace(id='parsed',page_number=1,text_content=passages[0][1])]
    assert [r.id for r in p.active_sources(rows,job)]==['parsed']


def test_failed_job_requires_explicit_resume_when_recovery_disabled(monkeypatch):
    monkeypatch.setenv('PADDLEOCR_AUTO_FALLBACK', 'false')
    job=p.new_job([1], 'paddleocr');job['paddle_job_id']='job-1'
    monkeypatch.setattr(ocr,'status',lambda id:{'state':'failed'})
    def unused(*a):pytest.fail('unexpected submission or writes')
    state=p.advance(job,[],unused,unused,unused)
    assert state['error'] and state['paddle_job_id'] is None and state['phase']=='vision'


def _advance(job, rows=(), add=lambda *_: None):
    job['poll_at'] = None
    return p.advance(job, list(rows), lambda: b'PDF', add, lambda *_: None)


def test_confirmed_failed_job_gets_one_automatic_resubmission(monkeypatch):
    monkeypatch.setenv('PADDLEOCR_AUTO_FALLBACK', 'true')
    submissions = []
    monkeypatch.setattr(ocr, 'submit', lambda pdf: submissions.append(pdf) or 'second-job')
    monkeypatch.setattr(ocr, 'status', lambda job: {'state':'failed'})
    job = p.new_job([1], 'paddleocr')
    job['paddle_job_id'] = 'first-job'
    job = _advance(job)
    assert job['remote_state'] == 'retrying' and not job['error']
    assert job['paddle_job_id'] is None and job['poll_at']
    job = _advance(job)
    assert job['paddle_job_id'] == 'second-job' and len(submissions) == 1
    job = _advance(job)
    assert job['ocr_fallback'] and job['remote_state'] == 'fallback'
    assert len(submissions) == 1


def test_transient_poll_retries_same_job_then_success(monkeypatch):
    monkeypatch.setenv('PADDLEOCR_AUTO_FALLBACK', 'true')
    calls = []
    def status(job):
        calls.append(job)
        if len(calls) == 1:
            raise ocr.PaddleError('down', status=503)
        return {'state':'done'}
    monkeypatch.setattr(ocr, 'status', status)
    monkeypatch.setattr(ocr, 'submit', lambda _: pytest.fail('Do not resubmit'))
    monkeypatch.setattr(ocr, 'fetch', lambda *_: ['Gradient descent takes a step along the negative gradient.'])
    job = p.new_job([1], 'paddleocr')
    job['paddle_job_id'] = 'existing'
    job = _advance(job)
    assert job['remote_state'] == 'retrying' and job['paddle_job_id'] == 'existing'
    saved = []
    job = _advance(job, add=lambda page,text: saved.append((page,text)))
    assert job['phase'] == 'map' and len(saved)==1 and calls == ['existing','existing']


def test_quota_fallback_uses_native_remote_and_local_without_groq(monkeypatch):
    from app.ai.providers import AIProviderError
    monkeypatch.setenv('PADDLEOCR_AUTO_FALLBACK', 'true')
    monkeypatch.setenv('OCRSPACE_API_KEY', 'backup')
    monkeypatch.setattr(ocr, 'submit', lambda _: (_ for _ in ()).throw(ocr.PaddleError('quota',status=429)))
    monkeypatch.setattr(p, 'get_provider', lambda: pytest.fail('No Groq OCR'))
    calls = []
    monkeypatch.setattr(p, 'render_backup_image', lambda data,page: str(page).encode())
    def remote(image):
        calls.append(image)
        if image == b'3':
            raise AIProviderError('unavailable',status=429)
        return 'Breadth first search visits every reachable node.'
    monkeypatch.setattr(p.ocrspace, 'recognize', remote)
    monkeypatch.setattr(p, 'local_ocr_page', lambda data,page: f'Local OCR for page {page} explains graph traversal.')
    rows = [SimpleNamespace(id='native',page_number=1,text_content='This page has readable native lecture text and does not need another network request. ' * 3)]
    saved = []
    job = _advance(p.new_job([1,2,3,4], 'paddleocr'), rows)
    assert job['ocr_fallback'] and not job['error']
    for _ in range(4):
        job = _advance(job, rows, lambda page,text: saved.append((page,text)))
    assert job['phase'] == 'map'
    assert job['fallback_native'] == [1] and job['fallback_remote'] == [2] and job['fallback_local'] == [3,4]
    assert calls == [b'2',b'3'] and job['paddle_pages'] == []
    assert [page for page,_ in saved] == [2,3,4]
    assert saved[0][1].startswith(p.BACKUP_REMOTE_LABEL)


def test_missing_backup_key_and_missing_tesseract_retains_unreadable_page(monkeypatch):
    monkeypatch.setenv('PADDLEOCR_AUTO_FALLBACK', 'true')
    monkeypatch.delenv('OCRSPACE_API_KEY', raising=False)
    monkeypatch.setattr(ocr, 'submit', lambda _: (_ for _ in ()).throw(AIConfigurationError('no token')))
    monkeypatch.setattr(p.ocrspace, 'recognize', lambda _: pytest.fail('No opt-in key'))
    monkeypatch.setattr(p, 'local_ocr_page', lambda *_: (_ for _ in ()).throw(RuntimeError('No Tesseract')))
    job = _advance(p.new_job([1], 'paddleocr'))
    job = _advance(job, add=lambda *_: pytest.fail('Cannot fabricate source text'))
    assert job['phase'] == 'map' and job['fallback_unreadable'] == [1] and job['vision_empty'] == [1]


def test_ocrspace_contract_and_reject_partial_response(monkeypatch):
    from app.services import ocrspace
    monkeypatch.setenv('OCRSPACE_API_KEY', 'backup-secret')
    responses = iter([{'OCRExitCode':1, 'IsErroredOnProcessing':False,
                       'ParsedResults':[{'FileParseExitCode':1,'ParsedText':'Queue traversal'}]},
                      {'OCRExitCode':2,'IsErroredOnProcessing':False,
                       'ParsedResults':[{'FileParseExitCode':1,'ParsedText':'Partial'}]}])
    def handler(req):
        assert req.url == ocrspace.URL and req.headers['apikey'] == 'backup-secret'
        assert b'page.jpg' in req.content and b'OCREngine' in req.content
        return httpx.Response(200,json=next(responses))
    real = httpx.Client
    monkeypatch.setattr(ocrspace.httpx,'Client',lambda **kw:real(transport=httpx.MockTransport(handler),**kw))
    assert ocrspace.recognize(b'jpeg') == 'Queue traversal'
    with pytest.raises(AIInvalidResponse):
        ocrspace.recognize(b'jpeg')
    with pytest.raises(AIInvalidResponse):
        ocrspace.recognize(b'x' * 1_000_000)


def test_backup_rate_limit_is_shared_in_process(monkeypatch):
    from app.services import ocrspace
    from app.ai.providers import AIProviderError
    monkeypatch.setenv('OCRSPACE_API_KEY', 'backup')
    monkeypatch.setattr(ocrspace, '_cooldown_until', 0.0)
    calls = []
    def handler(req):
        calls.append(req)
        return httpx.Response(429, headers={'Retry-After':'120'})
    real = httpx.Client
    monkeypatch.setattr(ocrspace.httpx,'Client',lambda **kw:real(transport=httpx.MockTransport(handler),**kw))
    for _ in range(2):
        with pytest.raises(AIProviderError) as exc:
            ocrspace.recognize(b'jpeg')
        assert exc.value.status == 429
    assert len(calls) == 1
