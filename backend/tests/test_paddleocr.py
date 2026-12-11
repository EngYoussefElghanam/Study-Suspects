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


def test_failed_job_requires_explicit_resume(monkeypatch):
    job=p.new_job([1], 'paddleocr');job['paddle_job_id']='job-1'
    monkeypatch.setattr(ocr,'status',lambda id:{'state':'failed'})
    def unused(*a):pytest.fail('unexpected submission or writes')
    state=p.advance(job,[],unused,unused,unused)
    assert state['error'] and state['paddle_job_id'] is None and state['phase']=='vision'
