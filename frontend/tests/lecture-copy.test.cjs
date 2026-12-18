const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = fs.readFileSync(path.join(__dirname, '../src/lib/lecture-copy.ts'), 'utf8');
const compiled = ts.transpileModule(source, {compilerOptions: {module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020}});
const exports_ = {};
new Function('exports', compiled.outputText)(exports_);
const { lectureSteps, friendlyLectureNotice } = exports_;
const base = {phase:'vision', single_call:true, quality_review:true, extraction_provider:'paddleocr',
    ai_provider:'Groq', remote_state:'running', visual_done:3, visual_total:10, topics_done:0, topics_total:0};

test('student-facing progress omits implementation names and retains real page counts', () => {
    for (const remote_state of ['running','pending','retrying','failed','done']) {
        const view = lectureSteps({...base, remote_state});
        assert.match(view.steps[0].title, /Looking into your lecture/);
        assert.doesNotMatch(JSON.stringify(view), /PaddleOCR|Groq|OCR|provider|parsing/i);
    }
    assert.match(lectureSteps(base).steps[0].detail, /3 of 10/);
});
test('review fallback remains honest and reviewable', () => {
    const view = lectureSteps({...base, phase:'complete', topics_done:5, review_result:'fallback'});
    assert.equal(view.complete,true);
    assert.equal(view.needsReview,true);
    assert.match(view.steps[2].detail,/check the topics/i);
});
test('older provider notices keep safety and page context', () => {
    assert.equal(friendlyLectureNotice('PaddleOCR returned no text on page 7; inspect the original PDF.'),
        'Page 7 could not be read reliably. Check it in the original PDF.');
    assert.doesNotMatch(friendlyLectureNotice('PaddleOCR was unavailable or incomplete. Backup extraction uses native PDF text or text-only OCR; verify equations, diagrams and tables against the original.'), /PaddleOCR|OCR/);
});
