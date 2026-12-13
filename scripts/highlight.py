"""Colour Python source for the website, using Python's own tokenizer."""

import io
import keyword
import tokenize
from html import escape


def token_class(token, previous: str) -> str | None:
    if token.type == tokenize.COMMENT:
        return "c"
    if tokenize.tok_name[token.type].startswith(("STRING", "FSTRING")):
        return "s"
    if token.type == tokenize.NUMBER:
        return "n"
    if token.type == tokenize.NAME:
        if previous in ("def", "class"):
            return "f"
        if previous == "@":
            return "d"
        if keyword.iskeyword(token.string):
            return "k"
    return None


def python_lines(source: str) -> list[str]:
    """Return one HTML string per line. Every span closes on the line it opened on."""
    lines = source.splitlines()
    painted = [[] for _ in lines]
    previous = ""
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        name = token_class(token, previous)
        if token.string.strip():
            previous = token.string
        if not name:
            continue
        (first, start), (last, end) = token.start, token.end
        for row in range(first, last + 1):
            left = start if row == first else 0
            right = end if row == last else len(lines[row - 1])
            painted[row - 1].append((left, right, name))

    result = []
    for line, spans in zip(lines, painted, strict=True):
        html, position = "", 0
        for left, right, name in spans:
            html += escape(line[position:left], quote=False)
            html += f'<span class="tk-{name}">{escape(line[left:right], quote=False)}</span>'
            position = right
        result.append(html + escape(line[position:], quote=False))
    return result


def plain_lines(source: str) -> list[str]:
    return [
        f'<span class="tk-c">{escape(line, quote=False)}</span>'
        if line.lstrip().startswith("#")
        else escape(line, quote=False)
        for line in source.splitlines()
    ]
