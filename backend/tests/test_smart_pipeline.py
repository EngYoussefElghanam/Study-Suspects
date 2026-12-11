import json
from pathlib import Path
import fitz
import pytest
from app.ai import interface
from app.ai.providers import AIInvalidResponse, AIConfigurationError, get_provider
from app.ai.schemas import PassageInput
from app.services.pdf_parser import extract_pdf, extract_note_passages, ExtractionError, OCR_LABEL


def test_real_showcase_pdf(monkeypatch):
    monkeypatch.setenv('PDF_EXTRACTION_MODE','hybrid')
    report=extract_pdf((Path(__file__).parents[2]/'demo/Networks_Lecture_Showcase.pdf').read_bytes())
    assert report.page_count==4
    text=' '.join(p.text_content for p in report.passages)
    assert 'A SYN consumes one sequence number' in text
    assert 'Congestion control protects the network' in text
    if fitz.get_tessdata() is None:
        pytest.skip('Tesseract data not installed')
    assert report.ocr_pages==[4]
    assert any(p.page_number==4 and p.text_content.startswith(OCR_LABEL) and 'congestion window' in p.text_content.lower() for p in report.passages)


def test_page_limit():
    with fitz.open() as pdf:
        for _ in range(81): pdf.new_page()
        with pytest.raises(ExtractionError,match='80 pages'):
            extract_pdf(pdf.tobytes())


def test_bounded_chunks():
    rows=extract_note_passages('A meaningful explanation of networking concepts. '*500)
    assert len(rows)>1 and all(len(p.text_content)<=2400 for p in rows)
    assert len({p.passage_id for p in rows})==len(rows)


def test_bad_quote_retried_then_rejected(monkeypatch,sample_passages):
    class Provider:
        calls=0
        def generate(self,schema,system,user):
            self.calls+=1
            return schema.model_validate({'concepts':[{'title':'TCP','summary':'A fabricated fact','evidence':[{'passage_id':'p-1','quote':'this quote never appears in the source'}]}]})
    provider=Provider(); monkeypatch.setattr(interface,'get_provider',lambda:provider)
    with pytest.raises(AIInvalidResponse): interface.extract_concepts(sample_passages, resilient=False)
    assert provider.calls==2


def test_batching_dedup_and_coverage(monkeypatch):
    monkeypatch.setattr(interface,'BATCH_CHARS',230)
    passages=[PassageInput(passage_id=f'p{i}',page_number=i,text_content='TCP sequence numbers identify the bytes in the stream.') for i in range(1,4)]
    class Provider:
        calls=0
        def generate(self,schema,system,user):
            self.calls+=1; p=json.loads(user)['passages'][0]
            return schema.model_validate({'concepts':[{'title':'TCP sequence numbers','summary':'Sequence numbers identify bytes.','evidence':[{'passage_id':p['passage_id'],'quote':p['text_content']}]}]})
    provider=Provider(); monkeypatch.setattr(interface,'get_provider',lambda:provider)
    result=interface.extract_concepts(passages)
    assert provider.calls==3 and len(result.concepts)==1
    assert result.concepts[0].page_numbers==[1,2,3]


def test_provider_config_lazy(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER','groq'); monkeypatch.setenv('AI_MODEL','test-model'); monkeypatch.setenv('AI_API_KEY','test-key'); monkeypatch.setenv('AI_BASE_URL',''); monkeypatch.setenv('AI_TRANSPORT','compatible')
    assert get_provider().url=='https://api.groq.com/openai/v1'
    monkeypatch.setenv('AI_MODEL','')
    with pytest.raises(AIConfigurationError): get_provider()
