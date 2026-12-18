from types import SimpleNamespace
import json

import pytest

from app.services import lecture_pipeline as pipeline, paddleocr
from app.services.pdf_parser import extract_note_passages, ExtractionError
from app.services.study_text import clean_source_text, has_study_content, section_chunks


def row(identifier, page, text):
    return SimpleNamespace(id=identifier, page_number=page, text_content=text)


def test_cleanup_keeps_math_code_and_table_values():
    raw = (r'<div style="text-align:center;"></div>' + '\n' +
           r'<div style="text-align:center;">Path P</div>' + '\n' +
           r'$$d(u,v)=d(u,x)+1$$' + '\n' +
           '<table><tr><td>Node</td><td>Distance</td></tr><tr><td>x</td><td>2</td></tr></table>\n'
           '    if x < y:\n        queue.push(x)\n'
           '```html\n<div>Actual HTML example</div>\n```')
    clean = clean_source_text(raw)
    assert 'text-align' not in clean and '<table>' not in clean
    assert 'Path P' in clean and '$$d(u,v)=d(u,x)+1$$' in clean
    assert 'Node | Distance' in clean and 'x | 2' in clean
    assert '    if x < y:\n        queue.push(x)' in clean
    assert '<div>Actual HTML example</div>' in clean
    assert clean_source_text(clean) == clean


def test_exact_duplicate_equation_is_collapsed_but_distinct_math_is_not():
    raw = 'd\n(\ns\n,\ny\n)\n=\ni\n+\n1\nd(s,y)=i+1.'
    assert clean_source_text(raw) == 'd(s,y)=i+1.'
    assert clean_source_text(raw.replace('i+1.', 'i+2.')).startswith('d\n(')


def test_only_markup_notes_rejected_and_remote_page_is_empty():
    markup = '<div style="text-align:center;"></div>' * 10
    assert not has_study_content(markup)
    assert section_chunks(markup) == []
    payload = json.dumps({'result': {'layoutParsingResults': [{'markdown': {'text': markup}}]}})
    assert paddleocr.parse_pages(payload, 1) == ['']
    with pytest.raises(ExtractionError):
        extract_note_passages(markup)


def test_bfs_sections_keep_proof_continuation_and_algorithm_subsections(monkeypatch):
    pages = {
        7: '## 3 Breadth First Search (BFS)\nBFS visits nodes by distance.\n<div></div>',
        8: ('Algorithm 5: BFS(s)\nSet vis[v] ← false.\n    Push s into the queue.\n'
            '### 3.1 Runtime Analysis\nEach edge is scanned once. Runtime is $O(m+n)$.\n'
            '### 3.2 Correctness\nProve the layer property by induction.'),
        9: ('By the induction hypothesis, the path prefix has length $i$.\n'
            '### 3.3 BFS versus DFS\nBFS uses a queue and DFS uses a stack.\n'
            'Algorithm 6: DFS(s)\nPush unvisited neighbors onto the stack.\n'
            '## Algorithm 7: BFS(s)\nPush unvisited neighbors into the queue.'),
    }
    rows = [row(f'{page}-{i:03}', page, paddleocr.PADDLE_LABEL+'\n\n'+chunk)
            for page, text in pages.items() for i, chunk in enumerate(section_chunks(text))]
    rows.append(row('junk', 10, paddleocr.PADDLE_LABEL+'\n<div></div>'))
    job = pipeline.new_job([], 'paddleocr', single_call=True)
    job['phase'] = 'map'
    monkeypatch.setattr(pipeline, 'get_provider', lambda: pytest.fail('Explicit headings need no provider'))
    saved = []
    state = pipeline.advance(job, rows, None, None, lambda *args: saved.append(args))
    assert state['phase'] == 'complete' and state['mapping_result'] == 'local'
    assert state['ignored_ids'] == ['junk']
    assert len(saved) == 5
    proof = next(item for item in saved if 'Correctness' in item[0])
    assert {r.page_number for r in proof[2]} == {8, 9}
    assert 'induction hypothesis' in proof[1]
    comparison = next(item for item in saved if 'versus DFS' in item[0])
    assert 'Algorithm 6' in comparison[1] and 'Algorithm 7' in comparison[1]
    assert {r.id for _, _, sources in saved for r in sources} == {r.id for r in rows if r.id != 'junk'}
    assert all('<div' not in notes for _, notes, _ in saved)


def test_invalid_provider_topic_title_recovers_without_additional_call(monkeypatch):
    rows = [row('one', 1, '<div></div>\nGradient descent updates the parameters using the gradient.'),
            row('bad', 2, '<div style="text-align:center"></div>')]
    calls = []
    class Provider:
        def complete(self, messages, **kwargs):
            calls.append(messages)
            payload = json.loads(messages[1]['content'])
            assert len(payload['sources']) == 1 and 'div' not in payload['sources'][0]['excerpt']
            return json.dumps({'topics': [{'title': '<div></div>', 'source_ids': [1]}]})
    job = pipeline.new_job([], single_call=True)
    job['phase'] = 'map'
    saved = []
    state = pipeline.advance(job, rows, None, None, lambda *args: saved.append(args), Provider())
    assert state['phase'] == 'complete' and len(calls) == len(saved) == 1
    assert saved[0][0] == 'Lecture material — page 1'
    assert '<div' not in saved[0][1]


def test_empty_remote_page_uses_saved_native_text(monkeypatch):
    job = pipeline.new_job([1], 'paddleocr', single_call=True)
    job['paddle_job_id'] = 'job'
    monkeypatch.setattr(paddleocr, 'status', lambda _: {'state': 'done'})
    monkeypatch.setattr(paddleocr, 'fetch', lambda *_: ['<div></div>'])
    native = row('native', 1, 'BFS uses a queue to explore nodes in increasing distance.')
    state = pipeline.advance(job, [native], None, lambda *_: pytest.fail('Empty page'), None)
    assert state['phase'] == 'map' and state['vision_empty'] == [1]
    saved = []
    state = pipeline.advance(state, [native], None, None, lambda *args: saved.append(args), local_topics=True)
    assert state['phase'] == 'complete' and 'BFS uses a queue' in saved[0][1]


def test_equation_and_code_chunks_stay_intact():
    equation = '$$' + 'x + y ' * 100 + '= z$$'
    code = '```python\n' + '    queue.append(x)\n' * 25 + '```'
    parts = section_chunks('A definition.\n\n' + equation + '\n\n' + code, 100)
    assert any(equation in part for part in parts)
    assert any(code in part for part in parts)


def test_heading_only_topic_is_not_published(monkeypatch):
    rows = [row('heading', 1, '## 3 BFS'), row('real', 2, '### 3.1 Runtime\nBFS visits each vertex once.')]
    job = pipeline.new_job([], single_call=True)
    job['phase'] = 'map'
    saved = []
    monkeypatch.setattr(pipeline, 'get_provider', lambda: pytest.fail('No API call'))
    state = pipeline.advance(job, rows, None, None, lambda *args: saved.append(args))
    assert state['phase'] == 'complete' and len(saved) == 1
    assert 'Runtime' in saved[0][0] and len(saved[0][2]) == 2


def test_split_number_and_title_is_recovered_without_changing_equations():
    text = '2\nLongest Common Subsequence\n\nA sequence can be a subsequence.\n\n2.1\nOptimal Substructure\n\nThe table has $x=2$.'
    chunks = section_chunks(text)
    assert chunks[0].startswith('2 Longest Common Subsequence')
    assert chunks[1].startswith('2.1 Optimal Substructure')
    assert '$x=2$' in chunks[1]


COVER = ("# Lecture 12 – Neural Networks\n\n"
         "Compiled from Andrew Ng's lectures and youtube videos\n\n"
         "Compiled and discussed by Noha A Yousri")


@pytest.mark.parametrize('text', [
    COVER, paddleocr.PADDLE_LABEL + '\n\n' + COVER,
    'Lecture 12\nNeural Networks\nCompiled by Jane Doe',
    'Lecture 12 — Neural Networks',
    'Compiled and discussed by Jane Doe',
    'CS 161 (University, Winter 2026)\nLecture 12\nAdapted from lecture notes.',
])
def test_cover_metadata_is_not_a_study_topic(text):
    from app.services.study_text import metadata_only, has_topic_body
    assert metadata_only(text)
    assert not has_topic_body(text)


@pytest.mark.parametrize('text', [
    COVER + '\n\nA neuron combines weighted inputs and applies an activation function.',
    'Lecture 12 — Neural Networks\nReLU outputs zero for a negative input.',
    '## Introduction\nA stack follows LIFO order.',
    'ReLU(x) = max(0, x)',
    'BFS uses a queue.',
    'Compiled by Jane Doe\nA compiler transforms source code into machine code.',
])
def test_real_teaching_survives_cover_filter(text):
    from app.services.study_text import metadata_only
    assert not metadata_only(text)


@pytest.mark.parametrize('mode', ['local', 'ai', 'stale'])
def test_cover_never_published_even_if_a_previous_plan_named_it(mode):
    sources = [row('cover', 1, paddleocr.PADDLE_LABEL + '\n\n' + COVER),
               row('lesson', 2, '## Neurons\nA neuron combines weighted inputs and applies an activation function.')]
    job = pipeline.new_job([], 'local', single_call=True, quality_review=True)
    job['phase'] = 'map'
    calls = []
    class Provider:
        def complete(self, messages, **kwargs):
            data = json.loads(messages[1]['content'])
            calls.append(data)
            if 'sources' in data:
                assert len(data['sources']) == 1
                assert 'Compiled from' not in data['sources'][0]['excerpt']
                return json.dumps({'topics': [{'title':'Neurons', 'source_ids':[1]}]})
            assert len(data['topics']) == 1
            return json.dumps({'groups': [{'title':'Neurons', 'topic_ids':[1]}]})
    saved = []
    if mode == 'stale':
        job['phase'] = 'write'
        job['plan'] = [{'title':'Neural Networks', 'ids':['cover']},
                       {'title':'Neurons', 'ids':['lesson']}]
        result = pipeline.advance(job, sources, None, None, lambda *a: saved.append(a), Provider())
    else:
        result = pipeline.advance(job, sources, None, None, lambda *a: saved.append(a), Provider(), local_topics=mode=='local')
        if result['phase'] == 'review':
            result = pipeline.advance(result, sources, None, None, lambda *a: saved.append(a), Provider())
    assert result['phase'] == 'complete'
    assert [x[0] for x in saved] == ['Neurons']
    assert result['ignored_ids'] == ['cover']
    assert [p.id for p in saved[0][2]] == ['lesson']
    assert len(calls) == (2 if mode == 'ai' else 0)
