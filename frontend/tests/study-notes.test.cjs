const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
function load(name) {
  const source = fs.readFileSync(path.join(__dirname, '../src/components', name + '.tsx'), 'utf8');
  const compiled = ts.transpileModule(source, {compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020,
    jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true
  }});
  const exports = {};
  new Function('require', 'exports', compiled.outputText)(id => id === './MathNotes' ? load('MathNotes') : require(id), exports);
  return exports;
}
const { StudyNotes } = load('StudyNotes');
const render = text => renderToStaticMarkup(React.createElement(StudyNotes, {text}));

test('renders saved markdown and equations as a readable document', () => {
  const html = render('**Longest Common Subsequence**\n\n*Source: pages 2–3*\n\n---\n\n### Sub-problems\n- **Goal**: find LCS\n  - use prefixes\n- recurrence\n\n1. Match\n2. Mismatch\n\n$$C[m,n]=C[m-1,n-1]+1$$');
  assert.match(html, /<h3>.*Longest Common Subsequence/);
  assert.match(html, /<em>.*Source/);
  assert.match(html, /<strong>.*Goal/);
  assert.match(html, /<ul>.*<li>.*<ul>/);
  assert.match(html, /<ol start="1">/);
  assert.match(html, /<hr\/>/);
  assert.match(html, /class="katex"/);
  assert.doesNotMatch(html, /\*\*Goal|### Sub-problems/);
});
test('code is literal, tables are accessible, and HTML cannot execute', () => {
  const html = render('| Key | Meaning |\n| --- | --- |\n| x | **value** |\n\n```python\nx = a ** 2\n```\n\n<script>alert(1)</script>\n<img src=x onerror=alert(1)>');
  assert.match(html, /<table>/);
  assert.match(html, /<th scope="col">/);
  assert.match(html, /<pre><code>x = a \*\* 2<\/code><\/pre>/);
  assert.doesNotMatch(html, /<script>|<img /);
  assert.match(html, /&lt;script&gt;/);
});
