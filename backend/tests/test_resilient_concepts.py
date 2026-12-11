"""Regression tests for partial recovery without inventing source references."""
import json
import pytest
from app.ai import interface
from app.ai.providers import AIInvalidResponse, AIProviderError
from app.ai.schemas import PassageInput
from app.services.pdf_parser import OCR_LABEL


def row(n=1, text='Gradient descent subtracts the learning rate times the gradient.'):
    return PassageInput(passage_id=f'p-{n}', page_number=n, text_content=text)


def candidate(p, quote=None, title='Gradient descent'):
    return {'title': title, 'summary': 'Subtract the scaled gradient.',
            'evidence': [{'passage_id': p.passage_id, 'quote': quote or p.text_content}]}


def test_ocr_whitespace_is_safe_but_changed_numbers_are_not(monkeypatch):
    p = row(text=OCR_LABEL+'\n\nA weight of 2 becomes 1.94\n after the update.')
    class Provider:
        def generate(self, schema, system, user):
            return schema.model_validate({'concepts': [candidate(p, 'A weight of 2 becomes 1.94 after the update.'),
                candidate(p, 'A weight of 2 becomes 1.95 after the update.', 'Incorrect numerical answer')]})
    monkeypatch.setattr(interface, 'get_provider', lambda: Provider())
    result = interface.extract_concepts([p])
    assert len(result.concepts) == 1
    assert result.concepts[0].title == 'Gradient descent'
    assert result.warnings and not result.draft_titles


def test_failed_batch_reference_recovery_is_unapproved(monkeypatch):
    p = row()
    class Provider:
        calls = []
        def generate(self, schema, system, user):
            self.calls.append(schema.__name__)
            if schema is interface.Candidates:
                raise AIInvalidResponse('Simulated malformed JSON')
            assert json.loads(user)['sources'][0]['source_id'] == 1
            return schema.model_validate({'concepts': [
                {'title': 'Gradient descent', 'summary': 'Subtract the scaled gradient.', 'source_id': 1},
                {'title': 'Unknown reference', 'summary': 'Invalid source.', 'source_id': 99}]})
    provider = Provider(); monkeypatch.setattr(interface, 'get_provider', lambda: provider)
    result = interface.extract_concepts([p])
    assert provider.calls == ['Candidates', 'Candidates', 'ReferenceCandidates']
    assert result.draft_titles == ['Gradient descent']
    assert len(result.concepts) == 1 and result.concepts[0].source_passage_ids == ['p-1']


def test_failed_middle_batch_does_not_discard_other_pages(monkeypatch):
    monkeypatch.setattr(interface, 'BATCH_CHARS', 200)
    pages = [row(i) for i in range(1,4)]
    class Provider:
        def generate(self, schema, system, user):
            if schema is interface.ReferenceCandidates:
                raise AIInvalidResponse('bad recovery')
            pid = json.loads(user)['passages'][0]['passage_id']
            if pid == 'p-2':
                raise AIInvalidResponse('bad batch')
            p = next(p for p in pages if p.passage_id == pid)
            return schema.model_validate({'concepts':[candidate(p, title=f'Concept {p.page_number}')]})
    monkeypatch.setattr(interface, 'get_provider', lambda: Provider())
    result = interface.extract_concepts(pages)
    assert [c.page_numbers for c in result.concepts] == [[1], [3]]
    assert result.review_passage_ids == ['p-2']
    assert result.warnings


def test_provider_failure_stops_remaining_requests(monkeypatch):
    monkeypatch.setattr(interface, 'BATCH_CHARS', 200)
    pages = [row(i) for i in range(1,4)]
    class Provider:
        calls = 0
        def generate(self, schema, system, user):
            self.calls += 1
            if self.calls > 1:
                raise AIProviderError('rate limited')
            return schema.model_validate({'concepts':[candidate(pages[0])]})
    provider = Provider(); monkeypatch.setattr(interface, 'get_provider', lambda: provider)
    result = interface.extract_concepts(pages)
    assert provider.calls == 2
    assert result.review_passage_ids == ['p-2', 'p-3']
    assert len(result.concepts) == 1


def test_failed_multisource_batch_recovers_individual_sources(monkeypatch):
    pages=[row(1),row(2)]
    class Provider:
        def generate(self,schema,system,user):
            if schema is interface.Candidates:
                raise AIInvalidResponse('bad candidate JSON')
            sources=json.loads(user)['sources']
            if len(sources)>1:
                raise AIInvalidResponse('bad batch')
            return schema.model_validate({'concepts':[{'title':f'Concept {len(calls)}','summary':'Scaled gradient update.','source_id':1}]})
    provider=Provider(); calls=[]
    original=provider.generate
    def track(*args):
        calls.append(args[0].__name__)
        return original(*args)
    provider.generate=track
    monkeypatch.setattr(interface,'get_provider',lambda:provider)
    result=interface.extract_concepts(pages)
    assert len(result.concepts)==2 and len(result.draft_titles)==2
    assert result.review_passage_ids==[]
    assert [c.page_numbers for c in result.concepts]==[[1],[2]]


def test_long_database_ids_are_replaced_by_short_aliases(monkeypatch):
    p=PassageInput(passage_id='pas_'+'a'*32+'_0000',page_number=1,text_content='Gradient descent subtracts the learning rate times the gradient.')
    class Provider:
        def generate(self,schema,system,user):
            source=json.loads(user)['passages'][0]
            assert source['passage_id'] != p.passage_id
            assert len(source['passage_id']) < len(p.passage_id)
            return schema.model_validate({'concepts':[{'title':'Gradient descent','summary':'Subtract a scaled gradient.','evidence':[{'passage_id':source['passage_id'],'quote':p.text_content}]}]})
    monkeypatch.setattr(interface,'get_provider',lambda:Provider())
    result=interface.extract_concepts([p])
    assert result.concepts[0].source_passage_ids == [p.passage_id]
