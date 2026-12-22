"""Decide what became of one phrase in the text a tool returned.

The tool may return plain text, Markdown or text with some HTML left in it, so the comparison is made on words, after
the markup is taken off. "Lost" is only the last resort: a phrase can also come back glued to its neighbour, split in
the middle of a word, reworded, or carrying invisible characters, and each of those breaks something different later.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

KEPT = "kept"
GLUED = "glued"          # words that were apart are joined: "under 12" + "9 euros" -> "under 129 euros"
SPLIT = "split"          # one word came apart: "Never" -> "N ever"
INVISIBLE = "invisible"  # every word is there, with soft hyphens or zero-width characters inside
CHANGED = "changed"      # most of the phrase is there, but not all of it
LOST = "lost"

_INVISIBLE_CHARS = re.compile("[\u00ad\u200b\u200c\u200d\u2060\ufeff]")
_SUPERSCRIPT = {ord(c): " " + d for c, d in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789", strict=True)}
# A point, comma or hyphen between two digits makes one number of them: "12,9" is not "12" and "9".
_WORD = re.compile(r"\d+(?:[.,-]\d+)+(?!\w)|\w+")
# Tags that sit inside a word or a line. Every other tag separates what is before it from what is after it.
_INLINE = "a|abbr|b|bdi|bdo|big|cite|code|del|dfn|em|font|i|ins|kbd|mark|q|s|samp|small|span|strong|strike|tt|u|var|wbr"

# At least this share of the phrase's words, in order, must turn up close together to call it "changed" and not "lost".
_CHANGED_SHARE = 0.75


@dataclass(frozen=True)
class Match:
    outcome: str
    said: str = ""  # what the output says in that place, when it is not simply kept or lost


def plain(text: str) -> str:
    """The words of an output without JSON, Markdown or leftover HTML. What the markup keeps apart stays apart."""
    text = _json_strings(text)
    text = re.sub(rf"</?(?:{_INLINE})(?:\s[^<>]*)?/?>", "", text, flags=re.I)
    text = re.sub(r"</?[a-zA-Z][^<>]*>", " ", text)
    text = re.sub(r"\]\((?:[^()\s]|\([^()\s]*\))*(?:\s+\"[^\"]*\")?\)", "]", text)  # [text](url "title") -> [text]
    text = re.sub(r"\[([^\[\]]*)\]\{[^{}]*\}", r"\1", text)                             # [text]{.class} -> text
    text = re.sub(r"\\([^\w\s])", r"\1", text)                                       # \- -> -
    text = re.sub(r"[*`]+|~~", "", text)
    text = re.sub(r"(?<!\w)_+|_+(?!\w)", "", text)
    return unicodedata.normalize("NFKC", html.unescape(text).translate(_SUPERSCRIPT))


def _json_strings(text: str) -> str:
    """If the output is JSON, the text is in its strings. Otherwise return the output as it is."""
    if text.lstrip()[:1] not in ("{", "["):
        return text
    try:
        data = json.loads(text)
    except ValueError:
        return text
    found: list[str] = []

    def collect(value: object) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, (list, dict)):
            for item in value.values() if isinstance(value, dict) else value:
                collect(item)
    collect(data)
    return "\n".join(found)


def _words(text: str) -> list[tuple[str, int, int]]:
    return [(m.group().casefold(), m.start(), m.end()) for m in _WORD.finditer(text)]


def _find_words(needle: list[str], hay: list[str]) -> bool:
    n = len(needle)
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def find(phrase: str, output: str, exact: bool = False) -> Match:
    """Look for `phrase`, as a reader would read it, in the tool's `output`. With `exact`, every character counts, as in
    a command that somebody will copy."""
    raw = plain(output)
    clean = _INVISIBLE_CHARS.sub("", raw)
    want = [w for w, _, _ in _words(phrase)]
    if not want:
        raise ValueError("the phrase has no words in it")
    spans = _words(clean)
    have = [w for w, _, _ in spans]

    if _find_words(want, have):
        if _find_words(want, [w for w, _, _ in _words(_INVISIBLE_CHARS.sub(" ", raw))]):
            if exact and phrase not in _squeeze(raw):
                return _find_similar(want, have, spans, clean)
            return Match(KEPT)
        return Match(INVISIBLE)

    joined = _find_joined(want, spans, clean)
    if joined:
        return joined
    return _find_similar(want, have, spans, clean)


def _find_joined(want: list[str], spans: list[tuple[str, int, int]], text: str) -> Match | None:
    """The same letters in the same order, with the word boundaries in other places."""
    spans = [(_letters(w), start, end) for w, start, end in spans]
    want = [_letters(w) for w in want]
    letters = "".join(w for w, _, _ in spans)
    needle = "".join(want)
    starts, pos = {}, 0  # offset in `letters` -> index of the word that starts there
    for i, (w, _, _) in enumerate(spans):
        starts[pos] = i
        pos += len(w)
    ends = {s + len(spans[i][0]) for s, i in starts.items()}
    offsets = sorted(starts)

    at = letters.find(needle)
    if at < 0:
        return None
    stop = at + len(needle)
    wanted, p = {at}, at
    for w in want:
        p += len(w)
        wanted.add(p)
    actual = {s for s in set(starts) | ends if at <= s <= stop}
    first = starts[max(o for o in offsets if o <= at)]
    last = starts[max(o for o in offsets if o < stop)]
    said = _squeeze(text[spans[first][1]:spans[last][2]])
    # A missing boundary is the worse fault: it makes a word or a number that is not on the page.
    if wanted - actual:
        return Match(GLUED, said)
    return Match(SPLIT if actual - wanted else CHANGED, said)  # same words, other digits: 3.5 and 35


def _find_similar(want: list[str], have: list[str], spans: list[tuple[str, int, int]], text: str) -> Match:
    best, where = 0.0, None
    size = len(want)
    # Too short to be sure that a partial match is the same sentence and not a coincidence.
    if size >= 4:
        wanted = set(want)
        for i in range(len(have)):
            if have[i] not in wanted:
                continue
            window = have[i:i + size]
            blocks = [b for b in SequenceMatcher(None, want, window, autojunk=False).get_matching_blocks() if b.size]
            share = sum(b.size for b in blocks) / size
            if share > best:
                best, where = share, (i, i + blocks[-1].b + blocks[-1].size - 1)
    if where and best >= _CHANGED_SHARE:
        return Match(CHANGED, _squeeze(text[spans[where[0]][1]:spans[where[1]][2]]))
    return Match(LOST)


def _letters(word: str) -> str:
    return re.sub(r"[.,-]", "", word)


def _squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()
