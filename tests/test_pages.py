"""The pages must be able to show what they claim to show, whatever extractor is used."""
import re
from html.parser import HTMLParser

import pytest

from smallprint import check, match
from smallprint.pages import DEBATABLE, GROUPS, HIDDEN, all_pages

PAGES = all_pages()
by_id = pytest.mark.parametrize("page", PAGES, ids=lambda p: p.id)


class Reader(HTMLParser):
    """Knows these pages by heart, to prove that a perfect score is possible. Not an extractor for real use."""
    INLINE = {"span", "strong", "a", "code", "em"}
    UNSEEN = {"head", "script", "noscript", "dialog"}

    def __init__(self):
        super().__init__()
        self.out, self.unseen = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("meta", "img", "br", "input"):
            self.out.append(" " + (attrs.get("alt") or ""))
            return
        style = attrs.get("style") or ""
        hidden = (tag in self.UNSEEN or "hidden" in attrs or attrs.get("class") in ("winter-text", "sr-only")
                  or (tag == "template" and "shadowrootmode" not in attrs)
                  or re.search(r"display: none|-9999px|font-size: 0|color: #ffffff", style))
        self.unseen.append(bool(hidden))
        if tag not in self.INLINE:
            self.out.append(" ")

    def handle_endtag(self, tag):
        self.unseen.pop()
        if tag not in self.INLINE:
            self.out.append(" ")

    def handle_data(self, data):
        if not any(self.unseen):
            self.out.append(data.replace("\u00ad", ""))


def read(html):
    reader = Reader()
    reader.feed(html)
    return "".join(reader.out)


def test_a_perfect_score_is_possible():
    report = check(read)
    assert [(r.page.id, r.outcome, r.said) for r in report.results if not r.good] == []


@by_id
def test_page_is_complete(page):
    assert page.group in GROUPS
    assert page.what and page.why and page.origin.startswith("https://")
    assert bool(page.keep and page.drop) == (page.group == DEBATABLE)
    assert "<!--[" not in page.html and "]-->" not in page.html


@by_id
def test_the_phrase_is_on_the_page_once_and_nowhere_else(page):
    """Take the awkward part out: no trace of the phrase may be left, or a tool could lose it unnoticed."""
    without = re.sub(r"<!--\[-->.*?<!--\]-->", " ", page._source(), flags=re.S)
    assert without != page._source()
    assert match.find(page.phrase, read(without)).outcome in (match.LOST, *([match.CHANGED] if page.group == HIDDEN
                                                                             else []))
    assert match.find(page.control, read(without)).outcome == match.KEPT


@by_id
def test_the_plain_twin_differs_only_in_its_html(page):
    if page.group == HIDDEN:
        return
    assert page.plain_html != page.html
    assert match.find(page.phrase, read(page.plain_html)).outcome == match.KEPT
    assert match.find(page.control, read(page.plain_html)).outcome == match.KEPT


def test_ids_are_unique():
    assert len({p.id for p in PAGES}) == len(PAGES)
