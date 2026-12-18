"""Conservative math/OCR risk signals, not a claim that a transcription is true.

No formula is reconstructed from flattened fractions. Original text remains
available; the flags guide evidence selection and independent review.
"""
import re

_OCR = re.compile(r'^\[(?:PaddleOCR page transcription|OCR.space page transcription|Local backup OCR transcription|OCR transcription|AI page transcription|AI visual description)', re.I)
_MATH = re.compile(r'\b(?:formula|equation|fraction|speedup|derivative|integral|matrix|recurrence|probability|gradient|theorem|calculation)\b|[∑∫√∂∇≤≥]|\\(?:frac|sum|int|sqrt)\b|\d\s*%|[\w)\]]\s*=\s*[\w(\\\d-]', re.I)
# Both private-use glyphs and replacement characters can hide operators.
_BAD_GLYPH = re.compile(r'[\ufffd\ue000-\uf8ff]')


def mathematical(text: str) -> bool:
    return bool(_MATH.search(text))


def suspect_math_transcription(text: str) -> bool:
    # Rendered MathML copied as a vertical stream (including split words).
    # A handful of standalone variables or normal code lines is not enough.
    run = 0
    for line in text.splitlines():
        line = line.strip()
        if len(line) == 1:
            run += 1
            if run >= 7:
                return True
        elif line:
            run = 0
    if _BAD_GLYPH.search(text):
        return True
    return bool(_OCR.match(text.strip()) and mathematical(text))


def review_required(passages, setup=None):
    if any(suspect_math_transcription(p.text_content) or mathematical(p.text_content)
           for p in passages):
        return True
    if setup is not None:
        return any(mathematical(value) for value in (
            setup.suspect_a_initial_claim, setup.suspect_b_initial_claim,
            setup.application_question, setup.misconception_logic))
    return False


def source_risks(passages):
    return [{'passage_id': p.passage_id, 'page': p.page_number,
             'warning': 'Possible lost mathematical layout or OCR operators. Do not use as sole proof; cross-check intact prose and other pages.'}
            for p in passages if suspect_math_transcription(p.text_content)]


def arithmetic_contradiction(text: str) -> bool:
    """Reject demonstrably false *literal* integer arithmetic in correct claims.

    Only parse explicitly written, standalone numeric equations. Do not infer
    missing variables, operator precedence from OCR, approximate equality, or
    quantities with units. No eval, functions, powers, or arbitrary execution.
    """
    import ast
    from fractions import Fraction
    from operator import add, sub, mul, truediv

    operations = {ast.Add: add, ast.Sub: sub, ast.Mult: mul, ast.Div: truediv}

    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) <= 10**8:
            return Fraction(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in operations:
            return operations[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return value(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        raise ValueError('Not supported literal arithmetic')

    # Match whole math lines or an equation surrounded by inline math delimiters.
    # Conservative: avoid a partial match inside a larger formula or decimal.
    equations = re.findall(r'(?m)^\s*([0-9()+*/ -]{1,90})\s*=\s*(-?\d{1,9})\s*\.?\s*$', text)
    equations += re.findall(r'\$([0-9()+*/ -]{1,90})\s*=\s*(-?\d{1,9})\$', text)
    for expression, expected in equations:
        try:
            if value(ast.parse(expression.strip(), mode='eval').body) != int(expected):
                return True
        except (SyntaxError, ValueError, ZeroDivisionError, RecursionError):
            continue
    return False
