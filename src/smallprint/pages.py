"""The test pages: one awkward piece of HTML each, and what a reader sees there.

A page can stand alone, or in the middle of a long article on a full page with menus, teasers, forms, a cookie notice
and a footer around it. The full pages are written by tools/make_layouts.py."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from functools import cache
from importlib.resources import files

MUST = "must"            # a reader sees it and there is no good reason to drop it
DEBATABLE = "debatable"  # a reader can see it, but a sensible tool may leave it out; both arguments are recorded
HIDDEN = "hidden"        # no reader sees it on the page
GROUPS = (MUST, DEBATABLE, HIDDEN)

NEWS = "news"  # semantic HTML: <main>, <article>, <aside>, a list of comments
DOCS = "docs"  # a handbook: a long menu at the side, the text in a <section> in nested divs
SHOP = "shop"  # a product page: a text with a headline of its own, between the basket, the reviews and other products
LAYOUTS = (NEWS, DOCS, SHOP)

_MARKED = re.compile(r"<!--\[-->(.*?)<!--\]-->", re.S)
_DIR = files("smallprint") / "pages"
_LAYOUTS = files("smallprint") / "layouts"


@dataclass(frozen=True)
class Page:
    id: str
    group: str
    phrase: str   # the words to look for, as a reader reads them
    control: str  # an ordinary sentence before the awkward part: if it is missing, the tool did not read the page
    what: str
    why: str
    related: str        # a bug report in a real tool, or a standard, about this kind of problem
    control_after: str = ""  # an ordinary sentence after it, needed before "kept out" means anything
    keep: str = ""
    drop: str = ""
    needs_css: bool = False
    exact: bool = False  # every character counts
    layout: str = ""     # the full page around it, or nothing

    @property
    def html(self) -> str:
        """The page as the tool gets it."""
        return self._around(_MARKED.sub(lambda m: m.group(1), self._source()))

    @property
    def plain_html(self) -> str:
        """The same page with the same words in an ordinary paragraph. If a tool loses the phrase here as well, the
        awkward HTML is not the reason."""
        twin = _DIR / f"{self.id}.plain.html"
        if twin.is_file():
            return self._around(twin.read_text(encoding="utf-8"))
        return self._around(_MARKED.sub(lambda m: f"    <p>{self.phrase}</p>", self._source()))

    @property
    def line(self) -> int:
        """The line of the page on which the awkward part begins."""
        awkward = _MARKED.search(self._source())[1].strip()
        return self.html[:self.html.index(awkward)].count("\n") + 1

    @property
    def _is_the_end(self) -> bool:
        """The awkward part is the last thing in the article, and has to stay the last thing on a full page."""
        return not re.sub(r"</(?:article|body|html)>", "", self._source().split("<!--]-->")[-1]).strip()

    def _around(self, html: str) -> str:
        return _full_page(html, self.layout, self._is_the_end) if self.layout else html

    def _source(self) -> str:
        return (_DIR / f"{self.id}.html").read_text(encoding="utf-8")


def _full_page(html: str, layout: str, is_the_end: bool) -> str:
    """Put the article of a small page into a layout, with ordinary text before and after it."""
    around, before, after = (_part(layout, name) for name in ("page", "before", "after"))
    title = re.search(r"<title>(.*?)</title>", html)[1]
    style = "".join(re.findall(r"<style>.*?</style>", html, re.S))
    # The layout has its own container for the text, so the <article> goes. A <table> stays, because it is the page.
    article = re.sub(r"</?article>", "", re.search(r"<body>(.*)</body>", html, re.S)[1]).strip()
    if "<p>" not in article.split("</h1>")[1]:  # a site that never writes a <p> does not write one next to it either
        before, after = (re.sub(r"<(/?)p\b", r"<\1div", part) for part in (before, after))
    head, text = article.split("</h1>")
    if is_the_end:
        text = after + text
    else:  # inside whatever holds the last paragraph, so that the text of a layout table stays in its table
        end = max(text.rfind(close) + len(close) for close in ("</p>", "</div>"))
        text = text[:end] + "\n" + after + text[end:]
    parts = {"title": title, "style": style, "article": f"{head}</h1>\n{before}{text}"}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m[1]], around)


@cache
def _part(layout: str, name: str) -> str:
    return (_LAYOUTS / layout / f"{name}.html").read_text(encoding="utf-8")


@cache
def all_pages(layout: str = "") -> tuple[Page, ...]:
    if layout and layout not in LAYOUTS:
        raise ValueError(f"no such layout: {layout} (there are {', '.join(LAYOUTS)})")
    entries = json.loads((_DIR / "pages.json").read_text(encoding="utf-8"))
    return tuple(replace(Page(**entry), layout=layout) for entry in entries)


def select(ids: list[str] | None = None, layout: str = "") -> tuple[Page, ...]:
    if not ids:
        return all_pages(layout)
    known = {p.id: p for p in all_pages(layout)}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise KeyError(", ".join(unknown))
    return tuple(known[i] for i in dict.fromkeys(ids))
