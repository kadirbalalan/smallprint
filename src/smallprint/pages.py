"""The test pages: one awkward piece of HTML each, and what a reader sees there."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from importlib.resources import files

MUST = "must"            # a reader sees it and there is no good reason to drop it
DEBATABLE = "debatable"  # a reader can see it, but a sensible tool may leave it out; both arguments are recorded
HIDDEN = "hidden"        # no reader sees it on the page
GROUPS = (MUST, DEBATABLE, HIDDEN)

_MARKED = re.compile(r"<!--\[-->(.*?)<!--\]-->", re.S)
_DIR = files("smallprint") / "pages"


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

    @property
    def html(self) -> str:
        """The page as the tool gets it."""
        return _MARKED.sub(lambda m: m.group(1), self._source())

    @property
    def plain_html(self) -> str:
        """The same page with the same words in an ordinary paragraph. If a tool loses the phrase here as well, the
        awkward HTML is not the reason."""
        twin = _DIR / f"{self.id}.plain.html"
        if twin.is_file():
            return twin.read_text(encoding="utf-8")
        return _MARKED.sub(lambda m: f"    <p>{self.phrase}</p>", self._source())

    def _source(self) -> str:
        return (_DIR / f"{self.id}.html").read_text(encoding="utf-8")


@cache
def all_pages() -> tuple[Page, ...]:
    return tuple(Page(**entry) for entry in json.loads((_DIR / "pages.json").read_text(encoding="utf-8")))


def select(ids: list[str] | None = None) -> tuple[Page, ...]:
    if not ids:
        return all_pages()
    known = {p.id: p for p in all_pages()}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise KeyError(", ".join(unknown))
    return tuple(known[i] for i in dict.fromkeys(ids))
