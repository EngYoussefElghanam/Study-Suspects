import json
from app.ai import interface
from app.ai.schemas import PassageInput
from app.ai.providers import AIInvalidResponse


def response(schema, source, title, notes):
    return schema.model_validate({'concepts': [{'title': title, 'summary': notes,
        'evidence': [{'passage_id': source['passage_id'], 'quote': source['text_content'][:60]}]}]})


def test_topic_continuation_preserves_details_and_sources(monkeypatch):
    monkeypatch.setattr(interface, 'BATCH_CHARS', 230)
    rows = [PassageInput(passage_id='p1', page_number=1, text_content='Gradient descent updates parameters using the negative gradient.'),
            PassageInput(passage_id='p2', page_number=2, text_content='A learning rate of 0.1 with gradient 0.6 changes 2 to 1.94.')]
    class Provider:
        def generate(self, schema, system, user):
            data = json.loads(user)
            source = data['passages'][0]
            assert 'complete set of study notes' in system
            if source['passage_id'] == 'p1':
                return response(schema, source, 'Gradient descent', 'Update parameters in the negative gradient direction.')
            assert data['existing_topics'] == ['Gradient descent']
            return response(schema, source, 'Gradient descent', 'Update parameters in the negative gradient direction.\n- Example: 2 - 0.1 × 0.6 = 1.94.')
    monkeypatch.setattr(interface, 'get_provider', Provider)
    result = interface.extract_concepts(rows).concepts[0]
    assert result.summary.count('Update parameters') == 1
    assert '1.94' in result.summary and result.page_numbers == [1, 2]
    assert result.source_passage_ids == ['p1','p2']


def test_brief_notes_get_focused_expansion(monkeypatch):
    text = 'Gradient descent updates parameters using the negative gradient. ' * 12
    p = PassageInput(passage_id='p1', page_number=1, text_content=text)
    class Provider:
        calls = 0
        def generate(self, schema, system, user):
            self.calls += 1
            data = json.loads(user)
            if self.calls == 1:
                return response(schema, data['passages'][0], 'Gradient descent', 'Update weights.')
            assert data['topics_to_expand'][0]['title'] == 'Gradient descent'
            return response(schema, data['passages'][0], 'Gradient descent', 'Parameters are updated in the direction opposite to the gradient.')
    provider = Provider()
    monkeypatch.setattr(interface, 'get_provider', lambda: provider)
    result = interface.extract_concepts([p]).concepts[0]
    assert provider.calls == 2 and 'opposite to the gradient' in result.summary


def test_failed_expansion_keeps_valid_notes(monkeypatch):
    p = PassageInput(passage_id='p1', page_number=1, text_content='Gradient descent updates parameters using the negative gradient. ' * 12)
    class Provider:
        def generate(self, schema, system, user):
            data = json.loads(user)
            if 'topics_to_expand' in data:
                raise AIInvalidResponse('bad output')
            return response(schema, data['passages'][0], 'Gradient descent', 'Update weights.')
    monkeypatch.setattr(interface, 'get_provider', Provider)
    result = interface.extract_concepts([p])
    assert result.concepts[0].summary == 'Update weights.' and result.warnings


def test_merge_preserves_case_sensitive_math():
    assert interface._merge_notes('Use x for input.', 'Use X for input.') == 'Use x for input.\n\nUse X for input.'


def test_expansion_with_fabricated_quote_does_not_replace_notes(monkeypatch):
    p = PassageInput(passage_id='p1', page_number=1, text_content='Gradient descent updates parameters using the negative gradient. ' * 12)
    class Provider:
        def generate(self, schema, system, user):
            data = json.loads(user)
            if 'topics_to_expand' in data:
                return schema.model_validate({'concepts': [{'title':'Gradient descent', 'summary':'An invented explanation with unsupported numerical values.', 'evidence':[{'passage_id':'p1','quote':'This statement is not in the original lecture.'}]}]})
            return response(schema, data['passages'][0], 'Gradient descent', 'Update weights.')
    monkeypatch.setattr(interface, 'get_provider', Provider)
    result = interface.extract_concepts([p])
    assert result.concepts[0].summary == 'Update weights.' and result.warnings


def test_topic_keeps_more_than_eight_source_passages(monkeypatch):
    monkeypatch.setattr(interface, 'BATCH_CHARS', 230)
    rows = [PassageInput(passage_id=f'p{i}', page_number=i, text_content=f'Gradient descent worked example number {i}.') for i in range(1, 11)]
    class Provider:
        def generate(self, schema, system, user):
            source = json.loads(user)['passages'][0]
            return response(schema, source, 'Gradient descent', source['text_content'])
    monkeypatch.setattr(interface, 'get_provider', Provider)
    item = interface.extract_concepts(rows).concepts[0]
    assert len(item.source_passage_ids) == 10
    assert item.page_numbers == list(range(1, 11))
    assert 'example number 10.' in item.summary


def test_uncited_substantial_source_is_retryable(monkeypatch):
    rows = [PassageInput(passage_id='p1', page_number=1, text_content='Gradient descent updates parameters using the negative gradient.'),
            PassageInput(passage_id='p2', page_number=2, text_content='Momentum accumulates past gradients to smooth the update. ' * 6)]
    class Provider:
        def generate(self, schema, system, user):
            return response(schema, json.loads(user)['passages'][0], 'Gradient descent', 'Update weights.')
    monkeypatch.setattr(interface, 'get_provider', Provider)
    result = interface.extract_concepts(rows)
    assert result.review_passage_ids == ['p2'] and result.warnings
