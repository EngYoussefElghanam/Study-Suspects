from types import SimpleNamespace
import json
import pytest
import fitz
from app.services import lecture_pipeline as p
from app.services.pdf_parser import extract_pdf, VISION_TRANSCRIPT_LABEL, OCR_LABEL
from app.ai.providers import AIInvalidResponse


def test_mixed_page_with_native_text_and_large_image_selected(monkeypatch):
    monkeypatch.setenv('PDF_EXTRACTION_MODE','smart')
    with fitz.open() as src:
        page=src.new_page(width=500,height=400)
        page.insert_text((30,50),'A diagram shows an important educational relationship.')
        pix=page.get_pixmap()
        with fitz.open() as doc:
            mixed=doc.new_page(width=500,height=400)
            mixed.insert_text((30,50),'This native paragraph is long enough that the legacy OCR threshold would not detect missing content. '*3)
            mixed.insert_image(fitz.Rect(30,150,470,360),pixmap=pix)
            data=doc.tobytes()
    result=extract_pdf(data)
    assert result.visual_candidates==[1]
    assert result.passages and 'native paragraph' in result.passages[0].text_content


def test_preserve_native_text_when_visual_transcription_exists():
    job=p.new_job([1]);job['visual_done']=[1]
    rows=[SimpleNamespace(id='n',page_number=1,text_content='Native content'),
          SimpleNamespace(id='o',page_number=1,text_content=OCR_LABEL+'\nOCR text'),
          SimpleNamespace(id='v',page_number=1,text_content=VISION_TRANSCRIPT_LABEL+'\nFormula')]
    assert [r.id for r in p.active_sources(rows,job)]==['n','v']


def test_topic_consolidation_rejects_lost_or_duplicate_topics():
    topics=[{'title':'Loss','pages':[1],'ids':['p1']},{'title':'Squared error','pages':[2],'ids':['p2']}]
    class Provider:
        def generate(self,*args):return {'groups':[{'title':'Loss','topic_ids':[1]}]}
    with pytest.raises(AIInvalidResponse):p._merge(Provider(),topics)
    class Correct:
        def generate(self,*args):return {'groups':[{'title':'Squared error loss','topic_ids':[1,2]}]}
    assert p._merge(Correct(),topics)==[{'title':'Squared error loss','ids':['p1','p2']}]


def test_multiple_note_chunks_keep_all_source_details():
    job=p.new_job([]);job['phase']='write';job['plan']=[{'title':'Regression','ids':['a','b']}]
    rows=[SimpleNamespace(id='a',page_number=1,text_content='A '*1800),SimpleNamespace(id='b',page_number=2,text_content='B '*1800)]
    saved=[]
    class Provider:
        def complete(self,messages):
            payload=json.loads(messages[1]['content'])
            return 'Detailed notes from page '+str(payload['sources'][0]['page'])+' including a specific example.'
    def save(title,notes,sources):saved.append((title,notes,sources))
    def unused(*args):raise AssertionError('unexpected page work')
    state=p.advance(job,rows,unused,unused,save,Provider())
    assert state['note_offset']==1 and not saved
    state=p.advance(state,rows,unused,unused,save,Provider())
    assert state['phase']=='complete' and state['written']==1
    assert 'page 1' in saved[0][1] and 'page 2' in saved[0][1]
    assert [s.id for s in saved[0][2]]==['a','b']


def test_source_first_finishes_paused_old_write_without_provider(monkeypatch):
    rows=[SimpleNamespace(id=f'p{i}',page_number=i,text_content=f'Full evidence from page {i}. $x_{i}$') for i in range(1,7)]
    job=p.new_job([1,2,3,4,5,6], 'paddleocr', source_first=True)
    job.update(phase='write', written=3, plan=[{'title':f'Topic {i}', 'ids':[f'p{i}']} for i in range(1,7)],
               visual_done=list(range(1,7)), note_offset=1, note_parts=['Unfinished AI text'], error='failed')
    monkeypatch.setattr(p,'get_provider',lambda:pytest.fail('No text or vision provider needed'))
    saved=[]
    def unused(*args):pytest.fail('No PDF reads or parsing needed')
    state=p.advance(job,rows,unused,unused,lambda *args:saved.append(args))
    assert state['phase']=='complete' and state['written']==6 and not state['error']
    assert [x[0] for x in saved]==['Topic 4','Topic 5','Topic 6']
    assert all('Full evidence' in x[1] and 'Unfinished' not in x[1] for x in saved)
    assert state['note_offset']==0 and state['note_parts']==[]


def test_source_first_invalid_map_uses_explicit_local_grouping():
    rows=[SimpleNamespace(id='one',page_number=1,text_content='Gradient descent\nUpdate parameters against the gradient.')]
    job=p.new_job([],source_first=True);job['phase']='map'
    class Bad:
        def generate(self,*args):return {'topics':[{'title':'Invalid','source_ids':[999]}], 'non_teaching_ids':[]}
    def unused(*args):pytest.fail('Unexpected writes')
    state=p.advance(job,rows,unused,unused,unused,Bad())
    assert state['local_grouping'] and state['mapped_ids']==['one']
    assert state['topics'][0]['title']=='Gradient descent'
    state=p.advance(state,rows,unused,unused,unused,Bad())
    state=p.advance(state,rows,unused,unused,unused,Bad())
    assert state['phase']=='write' and state['plan'][0]['ids']==['one']


def test_source_first_invalid_global_merge_preserves_all_topics():
    job=p.new_job([],source_first=True);job['phase']='organize'
    job['topics']=[{'title':'Loss','ids':['a'],'pages':[1]}, {'title':'loss','ids':['b'],'pages':[2]}, {'title':'Regression','ids':['c'],'pages':[3]}]
    class Bad:
        def generate(self,*args):return {'groups':[{'title':'Wrong','topic_ids':[99]}]}
    state=p.advance(job,[],None,None,None,Bad())
    assert state['local_grouping'] and state['phase']=='write'
    assert state['plan']==[{'title':'Loss','ids':['a','b']},{'title':'Regression','ids':['c']}]


def test_auto_extract_selects_mixed_math_but_not_plain_native(monkeypatch):
    monkeypatch.setenv('PDF_EXTRACTION_MODE','smart')
    monkeypatch.setenv('PDF_EXTRACTION_PROVIDER','auto')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    with fitz.open() as doc:
        doc.new_page().insert_text((30,50),'A queue stores items in first in first out order. This is a simple data structure.')
        doc.new_page().insert_text((30,50),'The gradient descent update follows the derivative of the loss function.')
        data=doc.tobytes()
    result=extract_pdf(data)
    assert result.visual_candidates==[2]
    assert {r.page_number for r in result.passages}=={1,2}


def test_auto_subset_keeps_original_page_numbers(monkeypatch):
    from app.services import paddleocr
    with fitz.open() as doc:
        for i in range(1,5):doc.new_page().insert_text((40,50),f'Page {i}')
        original=doc.tobytes()
    submitted=[];saved=[]
    def submit(data):
        with fitz.open(stream=data,filetype='pdf') as doc:
            assert len(doc)==2
            assert [page.get_text().strip() for page in doc]==['Page 2','Page 4']
        submitted.append(data)
        return 'job'
    monkeypatch.setattr(paddleocr,'submit',submit)
    monkeypatch.setattr(paddleocr,'status',lambda id:{'state':'done'})
    monkeypatch.setattr(paddleocr,'fetch',lambda data,n:['First formula','Second formula'])
    monkeypatch.setattr(p,'get_provider',lambda:pytest.fail('No Groq for extraction'))
    state=p.advance(p.new_job([2,4],'auto',True),[],lambda:original,lambda *a:saved.append(a),None)
    state['poll_at']=None
    state=p.advance(state,[],lambda:original,lambda *a:saved.append(a),None)
    assert state['phase']=='map' and state['visual_done']==[2,4]
    assert [x[0] for x in saved]==[2,4] and len(submitted)==1


def test_auto_plain_scan_heuristic():
    from app.services.pdf_parser import prose_scan
    prose=('This paragraph explains how ordinary text can be read by an optical character recognition engine. '*8)
    assert prose_scan(prose)
    assert not prose_scan(prose+' gradient equation x = 4')
    assert not prose_scan('short text')


def test_fast_oversized_lecture_preserves_all_sources_without_provider(monkeypatch):
    rows=[SimpleNamespace(id=f'p{i}',page_number=i,text_content=f'Heading {i}\n'+('Complete content and formulas. '*70)) for i in range(1,102)]
    job=p.new_job([], 'local', single_call=True);job['phase']='map'
    monkeypatch.setattr(p,'get_provider',lambda:pytest.fail('Oversized mapping must not send a request'))
    saved=[]
    state=p.advance(job,rows,None,None,lambda *a:saved.append(a))
    assert state['phase']=='complete' and state['mapping_result']=='local'
    assert {s.id for _,_,sources in saved for s in sources}=={r.id for r in rows}
    assert all('Complete content' in note for _,note,_ in saved)


def test_fast_existing_partial_mapping_publishes_without_provider(monkeypatch):
    rows=[SimpleNamespace(id='a',page_number=1,text_content='Linear regression\nComplete evidence.'),SimpleNamespace(id='b',page_number=2,text_content='Gradient descent\nMore evidence.')]
    job=p.new_job([], 'local', single_call=True)
    job.update(phase='map',topics=[{'title':'Regression','ids':['a'],'pages':[1]}],mapped_ids=['a'])
    monkeypatch.setattr(p,'get_provider',lambda:pytest.fail('Existing AI mapping should be reused'))
    saved=[]
    state=p.advance(job,rows,None,None,lambda *a:saved.append(a))
    assert state['phase']=='complete' and state['mapping_result']=='partial'
    assert {s.id for _,_,sources in saved for s in sources}=={'a','b'}


def test_fast_local_pdf_never_schedules_remote_visual_calls(monkeypatch):
    monkeypatch.setenv('PDF_EXTRACTION_MODE','smart')
    monkeypatch.setenv('PDF_EXTRACTION_PROVIDER','local')
    monkeypatch.setenv('CONCEPT_EXTRACTION_MODE','ai')
    with fitz.open() as doc:
        doc.new_page().insert_text((30,50),'Gradient descent follows the derivative of the loss function. Learning rate determines the step size.')
        data=doc.tobytes()
    report=extract_pdf(data)
    assert not report.visual_candidates and report.passages
    assert any('local mode' in w for w in report.warnings)
