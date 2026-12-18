"""Conservative normalization for extracted lecture text, without model calls.

Keep equations, code, captions and table contents. Treat layout markup as
formatting only. The uploaded PDF remains the source of truth.
"""
import html
import re

PADDLE_LABEL = '[PaddleOCR page transcription — verify against original PDF]'
_SOURCE_LABEL = re.compile(
    r'^\[(?:PaddleOCR page transcription|OCR.space page transcription|Local backup OCR transcription|OCR transcription|AI page transcription|AI visual description)[^\]\n]*\]\s*',
    re.I,
)
# Known document markup only, so ordinary inequalities and unknown symbols
# aren't interpreted as HTML tags. Code fences and TeX are protected separately.
_TAG = re.compile(r'</?(?:div|span|p|br|center|img|figure|figcaption|table|thead|tbody|tfoot|tr|td|th|caption|h[1-6]|ul|ol|li|strong|em|b|i|u|sup|sub|pre|code|hr|a|font|section|article|html|body)\b(?:[^<>\n"\']|"[^"]*"|\'[^\']*\')*/?>', re.I)
_PROTECTED = re.compile(
    r'(```[^\n]*\n[\s\S]*?(?:\n```|\Z)|~~~[^\n]*\n[\s\S]*?(?:\n~~~|\Z)|'
    r'\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|(?<!\\)\$[^\n$]+?\$|`[^`\n]+`)', re.M,
)
_HEADING = re.compile(r'^\s*(?:(#{1,6})\s+)?((?:\d+(?:\.\d+)*\s+)?[^\n]+?)\s*$')
_ALGORITHM = re.compile(r'^algorithm\s+\d+\s*:\s*(.{2,100})$', re.I)
_NUMBERED = re.compile(r'^(\d+(?:\.\d+)*)\s+([^\d\W][^\n]*)$', re.UNICODE)
_CAPTION = re.compile(r'^(?:figure|fig\.?|diagram|image|table|chart|page|slide)(?:\s*\d+(?:[.:\s-].*)?)?$', re.I)


def body_text(text):
    """Remove provenance for classification only."""
    return _SOURCE_LABEL.sub('', text.strip()).strip()


def _plain_markup(text):
    text = html.unescape(text)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    text = re.sub(r'<(script|style)\b[^>]*>.*?</\1\s*>', '', text, flags=re.S | re.I)
    text = re.sub(r'!\[([^\]]*)\]\([^\n)]*\)', r'\1', text)

    def replace(match):
        token = match.group()
        name = re.match(r'</?(\w+)', token)[1].lower()
        closing = token.startswith('</')
        if name in ('td', 'th'):
            return ' | ' if closing else ''
        if name in ('tr', 'br', 'hr', 'table', 'div', 'p', 'center', 'figure', 'figcaption', 'pre', 'section', 'article', 'caption'):
            return '\n'
        if name == 'li':
            return '\n' if closing else '\n- '
        if name in ('sup', 'sub'):
            return ')' if closing else ('^(' if name == 'sup' else '_(')
        if name in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            return '\n' if closing else '\n' + '#' * int(name[1]) + ' '
        return ''

    return _TAG.sub(replace, text)


def _collapse_copied_equations(text):
    # A copied rendered equation may have one symbol per line immediately
    # followed by its compact duplicate. Only remove when the two spellings
    # match exactly. Never infer symbols or repair uncertain OCR.
    lines = text.splitlines(keepends=True)
    out = []
    i = 0
    while i < len(lines):
        if len(lines[i].strip()) == 1:
            j = i
            while j < len(lines) and len(lines[j].strip()) == 1 and j-i < 120:
                j += 1
            if j-i >= 3 and j < len(lines):
                expanded = ''.join(line.strip() for line in lines[i:j])
                compact = ''.join(lines[j].split())
                if compact.rstrip('.,;:') == expanded and re.search(r'[=+*/^<>≤≥∈∑∫(){}]', expanded):
                    i = j
                    continue
            out.extend(lines[i:j])
            i = j
        else:
            out.append(lines[i])
            i += 1
    return ''.join(out)


def clean_source_text(text):
    """Do not guess missing math or OCR symbols. Preserve delimited math verbatim."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\u00ad', '')
    parts = _PROTECTED.split(text)
    text = ''.join(part if i % 2 else _collapse_copied_equations(_plain_markup(part)) for i, part in enumerate(parts))
    # Keep indentation and line boundaries, including pseudocode.
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(line.rstrip() for line in text.split('\n'))).strip()


def has_study_content(text):
    body = body_text(clean_source_text(text))
    if not body or body.upper() in ('NONE', '[UNCLEAR]', 'N/A') or re.fullmatch(r'(?:figure|fig\.?|diagram|image|table|chart|page|slide)\s*\d*', body, re.I):
        return False
    # Formula-only passages and short genuine definitions are valid.
    # Formatting punctuation and page-number-only blocks are not.
    return any(c.isalpha() for c in body) or (
        any(c.isdigit() for c in body) and bool(re.search(r'[=+*/^<>≤≥∑∫√]', body))
    )


def valid_topic_title(title):
    title = title.strip()
    if not 2 <= len(title) <= 250 or _TAG.search(title) or not has_study_content(title):
        return False
    if title.startswith(('[', '```', '![')) or _CAPTION.fullmatch(title) or re.fullmatch(r'(?:div|span|img|p|table)\s+(?:style|class|id|src)\s*=.*', title, re.I):
        return False
    return title.casefold() not in ('div', 'span', 'html', 'image', 'table', 'figure', 'layout', 'none', 'untitled')


def generic_topic_title(title):
    """Document navigation and generic labels are not learning objectives."""
    name = re.sub(r'^\s*#{1,6}\s*', '', title.strip())
    name = re.sub(r'^\s*\d+(?:\.\d+)*[.)]?\s+', '', name).strip(' .:—–-')
    if re.fullmatch(r'(?:lecture|chapter|week|unit|section)\s*\d+\s*[:—–-]\s*(?:overview|introduction|summary|notes|recap)', name, re.I):
        return True
    return bool(re.fullmatch(
        r'(?:overview|introduction|summary|conclusion|recap|outline|agenda|contents|'
        r'table of contents|learning objectives|objectives|references|bibliography|'
        r'acknowledg(?:e)?ments|credits|notes|lecture notes|course (?:notes|overview)|'
        r'lecture|chapter|section|unit|week|lesson|module|part|page|slide|'
        r'(?:lecture|chapter|section|unit|week|lesson|module|part|page|slide)\s*\d+(?:\.\d+)*|'
        r'lecture material(?:\s*[—–:-]\s*page\s*\d+)?|'
        r'(?:example|exercise|problem|step|algorithm|proof|definition)\s*\d*(?:\.\d+)*)',
        name, re.I))


def teachable_title(title):
    return valid_topic_title(title) and not generic_topic_title(title)


def metadata_only(text):
    """Only confidently administrative passages; never classify mixed prose."""
    text = body_text(clean_source_text(text))
    paragraphs = re.split(r'\n\s*\n', text)
    return bool(text) and all(
        generic_topic_title(p) or
        bool(re.fullmatch(r'(?:[A-Za-z]{2,8}\s+\d+[A-Za-z]?\s*\([^\n]+\)\s*)?(?:lecture|week|chapter)\s*\d+', p.strip(), re.I)) or
        (len(p) <= 350 and bool(re.match(r'^(?:adapted from|additional credits|please direct all typos|copyright|all rights reserved|prepared by|instructor:)', p.strip(), re.I)))
        for p in paragraphs if p.strip())


def repair_numbered_heading(block):
    """A native PDF text block may put the number on its own extracted line."""
    match = re.fullmatch(r'(\d{1,3}(?:\.\d{1,3})*)\s*\n\s*([A-Z][^\n]*(?:\n[^\n]+){0,2})', block.strip())
    if not match:
        return block
    number, lines = match.groups()
    title = ' '.join(lines.split())
    if len(title) > 125 or re.search(r'[=←≤≥∑∫{}$]', title):
        return block
    # A title block contains only its heading, not paragraph text.
    if len(title.split()) > 19 or not valid_topic_title(title):
        return block
    return f'{number} {title}'



def section_heading(line):
    """Explicit headings only, not prose, captions, formulas or numbered list items."""
    match = _HEADING.fullmatch(line)
    if not match:
        return None
    markdown, title = match.groups()
    title = title.strip().rstrip('#').strip()
    numbered = _NUMBERED.fullmatch(title)
    if match := _ALGORITHM.fullmatch(title):
        return title
    if not (markdown or numbered) or len(title) > 120 or (not markdown and title.endswith(('.', '!', '?')) and not (numbered and '.' in numbered.group(1))) or not valid_topic_title(title):
        return None
    if re.match(r'^(?:proof\.|proposition\s+\d+|theorem\s+\d+)', title, re.I):
        return None
    return title


def section_chunks(text, limit=2400):
    """Split before explicit headings, then at safe paragraph/line/word boundaries.

    A single equation or fenced code block is kept whole even if oversized.
    Numbered headings retain their numbering so continuation chunks can be grouped.
    """
    text = clean_source_text(text)
    parts = _PROTECTED.split(text)
    text = ''.join(part if i % 2 else '\n\n'.join(repair_numbered_heading(b) for b in part.split('\n\n')) for i, part in enumerate(parts))
    if not has_study_content(text):
        return []
    protected = list(_PROTECTED.finditer(text))
    boundaries = [0]
    pos = 0
    for line in re.finditer(r'(?m)^.+$', text):
        while pos < len(protected) and protected[pos].end() <= line.start():
            pos += 1
        in_math = pos < len(protected) and protected[pos].start() <= line.start()
        if line.start() and not in_math and section_heading(line.group()):
            boundaries.append(line.start())
    boundaries.append(len(text))
    result = []
    for start, end in zip(boundaries, boundaries[1:]):
        while start < end:
            if end - start <= limit:
                cut = end
            else:
                cap = start + limit
                candidates = [text.rfind(sep, start + limit // 2, cap) for sep in ('\n\n', '\n', ' ')]
                cut = next((i for i in candidates if i > start), cap)
                for item in protected:
                    if item.start() < cut < item.end():
                        cut = item.start() if item.start() > start else item.end()
                        break
            part = text[start:cut].strip()
            if has_study_content(part):
                result.append(part)
            start = cut
    return result


def fallback_title(text, page):
    lines = [line.strip() for line in body_text(clean_source_text(text)).splitlines() if line.strip()]
    if lines:
        if heading := section_heading(lines[0]):
            return heading
        # A short standalone heading is useful; avoid using whole prose
        # sentences, equations or caption fragments as concept titles.
        first = lines[0].lstrip('# ').strip()
        if len(lines) > 1 and len(first) <= 100 and valid_topic_title(first) and not re.search(r'[.!?=←]|\$', first):
            return first
    return f'Lecture material — page {page}'


def has_topic_body(text):
    text = body_text(clean_source_text(text))
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return any(has_study_content(line) and not section_heading(line) and not _CAPTION.fullmatch(line)
               for line in lines)
