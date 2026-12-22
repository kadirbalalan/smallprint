"""The pages must be able to show what they claim to show, whatever extractor is used."""
import re
import runpy
from html.parser import HTMLParser
from pathlib import Path

import pytest

import smallprint
from smallprint import check, match
from smallprint.pages import DEBATABLE, GROUPS, HIDDEN, LAYOUTS, NEWS, _part, all_pages

PAGES = all_pages()
by_id = pytest.mark.parametrize("page", PAGES, ids=lambda p: p.id)
by_layout = pytest.mark.parametrize("layout", LAYOUTS)


class Reader(HTMLParser):
    """Knows these pages by heart, to prove that a perfect score is possible. Not an extractor for real use."""
    INLINE = {"span", "strong", "a", "code", "em"}
    UNSEEN = {"head", "script", "noscript", "dialog", "svg"}

    def __init__(self):
        super().__init__()
        self.out, self.unseen = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("meta", "img", "br", "input", "link"):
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


@pytest.mark.parametrize("layout", ["", *LAYOUTS])
def test_a_perfect_score_is_possible(layout):
    report = check(read, layout=layout)
    assert [(r.page.id, r.outcome, r.said) for r in report.results if not r.good] == []


@by_id
def test_page_is_complete(page):
    assert page.group in GROUPS
    assert page.what and page.why and page.related.startswith("https://")
    assert (page.phrase + page.control + page.control_after).isascii()  # or folding accents would look like a loss
    assert bool(page.control_after) == (page.group == HIDDEN)
    assert bool(page.keep and page.drop) == (page.group == DEBATABLE)
    assert "<!--[" not in page.html and "]-->" not in page.html


@by_id
def test_the_phrase_is_on_the_page_once_and_nowhere_else(page):
    """Take the awkward part out: no trace of the phrase may be left, or a tool could lose it unnoticed."""
    without = re.sub(r"<!--\[-->.*?<!--\]-->", " ", page._source(), flags=re.S)
    assert without != page._source()
    assert match.find(page.phrase, read(without)).outcome == match.LOST
    assert match.find(page.control, read(without)).outcome == match.KEPT


@by_id
def test_the_phrase_is_in_the_awkward_part(page):
    """Also when it is hidden, in a comment or in an attribute. Otherwise every tool would "keep it out"."""
    awkward = "".join(re.findall(r"<!--\[-->(.*?)<!--\]-->", page._source(), flags=re.S))
    awkward = awkward.replace("&shy;", "").replace("<!--", "").replace('alt="', ">").replace("</td><td>", " ")
    awkward = re.sub(r"</?(?:strong|span|a)\b[^>]*>|<sup>.*?</sup>", "", awkward)
    words = " ".join(re.sub(r"<[^>]*>", " ", awkward).split())
    assert page.phrase in words, words


@by_id
def test_the_second_control_comes_after_the_awkward_part(page):
    if page.control_after:
        before, after = page._source().split("<!--]-->")
        assert page.control_after in after and page.control in before


@by_id
def test_the_plain_twin_differs_only_in_its_html(page):
    if page.group == HIDDEN:
        return
    assert page.plain_html != page.html
    assert match.find(page.phrase, read(page.plain_html)).outcome == match.KEPT
    assert match.find(page.control, read(page.plain_html)).outcome == match.KEPT


def test_ids_are_unique():
    assert len({p.id for p in PAGES}) == len(PAGES)


@by_layout
def test_the_layout_holds_nothing_of_the_test_pages(layout):
    """A phrase or a control that also stands in the menu or in the ordinary text would hide a loss."""
    text = " ".join(read(_part(layout, name)) for name in ("page", "before", "after"))
    source = " ".join(_part(layout, name) for name in ("page", "before", "after"))
    for page in PAGES:
        for sentence in filter(None, (page.phrase, page.control, page.control_after)):
            assert match.find(sentence, text).outcome == match.LOST, sentence
            assert match.find(sentence, source).outcome == match.LOST, sentence


@by_layout
def test_full_pages_have_the_size_of_real_ones(layout):
    for page in all_pages(layout):
        assert 80_000 < len(page.html.encode()) < 120_000
        assert 1_000 < len(read(page.html).split()) < 2_000
        assert "{{" not in page.html and page.html.count("<h1>") == 1


@by_layout
def test_the_article_goes_on_around_the_awkward_part(layout):
    before, after = (read(_part(layout, name)).split()[-8:] for name in ("before", "after"))
    for page in all_pages(layout):
        text = " ".join(read(page.html).split())
        places = [text.index(" ".join(words)) for words in (before, after)]
        control = text.index(" ".join(page.control.split()))
        assert places[0] < control
        if page.id in ("short-last-line", "article-footer"):  # these are about the end of an article
            assert places[1] < control
        else:
            assert control < places[1]
            assert not page.control_after or text.index(page.control_after) < places[1]


def test_a_page_without_paragraph_elements_gets_none_from_the_layout():
    page = next(p for p in all_pages(NEWS) if p.id == "bare-div")
    article = re.search(r'<article class="story">(.*?)</article>', page.html, re.S)[1]
    assert not re.search(r"<p\b", article) and "<p>" in page.plain_html


def test_an_unknown_layout_is_named():
    with pytest.raises(ValueError, match="blog"):
        check(read, layout="blog")


def test_the_layout_files_are_what_the_script_writes():
    script = Path(__file__).parent.parent / "tools" / "make_layouts.py"
    if not script.is_file():
        pytest.skip("the tools folder is not part of the package")
    written = Path(smallprint.__file__).parent / "layouts"
    for path, text in runpy.run_path(str(script))["build"]().items():
        assert (written / path).read_text(encoding="utf-8") == text, f"run tools/make_layouts.py ({path})"
