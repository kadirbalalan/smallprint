"""Ask a real browser what a reader sees on each test page, alone and inside each full page, and compare that with what
pages.json claims.

    uv run --with playwright python tools/verify_in_browser.py [--channel chrome]

The text is read from the layout, not from the HTML. A run of text counts only if it takes up space inside the page,
stands out from the colour behind it and has not been clipped away, and two runs count as one word only if they touch on
the same line. So "N" + "ever" is one word here, and "under 12" + "9 euros" in two table cells is not one number.

The check does not look at pixels: text under an opaque box, or on a picture of its own colour, would pass. No page does
that, and one that did would need a better check first.

Two answers are decisions by a person, which a browser cannot confirm: a raised footnote number is not part of the
number before it, although the two touch, and alt text stands for its picture, although nobody sees it. Both pages are
debatable.
"""
import argparse
import json
import re
import sys

from make_layouts import FURNITURE
from playwright.sync_api import sync_playwright

from smallprint import match
from smallprint.pages import HIDDEN, LAYOUTS, all_pages

SEEN = r"""
() => {
  const runs = [];
  // What is left of a box after every ancestor that cuts off its content has done so.
  const clip = (box, el) => {
    let {left, top, right, bottom} = box;
    for (; el; el = el.parentElement || (el.getRootNode() instanceof ShadowRoot ? el.getRootNode().host : null)) {
      const s = getComputedStyle(el), b = el.getBoundingClientRect();
      if (s.clipPath !== 'none') return null;
      if (s.overflow !== 'visible') {
        [left, top] = [Math.max(left, b.left), Math.max(top, b.top)];
        [right, bottom] = [Math.min(right, b.right), Math.min(bottom, b.bottom)];
      }
    }
    // Beyond the left or the top edge nobody can scroll. Beyond the right edge nobody does.
    [left, top] = [Math.max(left, 0), Math.max(top, -scrollY)];
    right = Math.min(right, document.documentElement.clientWidth);
    return right - left > 1 && bottom - top > 1;
  };
  const transparent = (colour) => /^rgba\(.*, 0\)$/.test(colour);
  const light = (colour) => {
    const part = (v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    const [r, g, b] = colour.match(/[\d.]+/g).map(Number);
    return 0.2126 * part(r) + 0.7152 * part(g) + 0.0722 * part(b);
  };
  const contrast = (a, b) => (Math.max(light(a), light(b)) + 0.05) / (Math.min(light(a), light(b)) + 0.05);
  const opacity = (el) => el ? getComputedStyle(el).opacity * opacity(el.parentElement) : 1;
  const background = (el) => {
    for (; el; el = el.parentElement) {
      const c = getComputedStyle(el).backgroundColor;
      if (!transparent(c)) return c;
    }
    return 'rgb(255, 255, 255)';
  };
  const read = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      const el = node.parentElement || node.getRootNode().host;
      if (!node.data.trim() || !el.checkVisibility({opacityProperty: true, visibilityProperty: true})) return;
      const s = getComputedStyle(el), range = document.createRange();
      range.selectNodeContents(node);
      const boxes = [...range.getClientRects()].filter(r => clip(r, el));
      if (!boxes.length || parseFloat(s.fontSize) < 2 || opacity(el) < 0.2) return;
      const colour = s.webkitTextFillColor;
      if (transparent(colour) || contrast(colour, background(el)) < 1.3) return;
      const first = boxes[0], last = boxes[boxes.length - 1];
      const raised = ['super', 'sub'].includes(s.verticalAlign);
      const before = runs[runs.length - 1];
      const touches = before && !raised && !before.raised && Math.abs(first.left - before.right) < 2
        && Math.min(first.bottom, before.bottom) - Math.max(first.top, before.top) > 0;
      runs.push({text: (touches ? '' : ' ') + node.data.replace(/\u00ad/g, ''), right: last.right, top: last.top,
                 bottom: last.bottom, raised});
      return;
    }
    if (node.shadowRoot) node.shadowRoot.childNodes.forEach(read);
    else node.childNodes.forEach(read);
  };
  read(document.body);
  return runs.map(r => r.text).join('');
}
"""
PIXEL = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")


def seen(tab, html):
    tab.set_content(html, wait_until="load")
    return re.sub(r"\s+", " ", tab.evaluate(SEEN))


def verify(tab, page):
    """Return a list of complaints about one page."""
    text = seen(tab, page.html)
    if match.find(page.control, text).outcome != match.KEPT:
        return ["the control sentence is not visible"]
    outcome = match.find(page.phrase, text).outcome
    if page.id == "image-alt":  # the reader sees the picture, and the words only if it does not load
        if not tab.evaluate("[...document.images].some(i => i.alt && i.naturalWidth)"):
            return ["the picture has not loaded, so its alt text is on the screen"]
        return [] if outcome == match.LOST else ["the alt text is on the screen"]
    if page.id == "details":
        if outcome == match.KEPT:
            return ["the answer is visible before the reader opens it"]
        tab.locator("summary").click()
        outcome = match.find(page.phrase, tab.evaluate(SEEN)).outcome
    if page.group == HIDDEN:
        return [] if outcome in (match.LOST, match.CHANGED) else [f"hidden text is visible ({outcome})"]
    complaints = [] if outcome == match.KEPT else [f"a reader does not see the phrase like this ({outcome})"]
    plain = match.find(page.phrase, seen(tab, page.plain_html)).outcome
    return complaints + ([] if plain == match.KEPT else [f"the plain twin does not show the phrase ({plain})"])


def verify_layout(tab, layout):
    """The parts around the article have to be visible, or leaving them out would be no achievement."""
    text = seen(tab, all_pages(layout)[0].html)
    return [f"the {place} is not visible" for place, sentence in FURNITURE[layout].items()
            if match.find(sentence, text).outcome != match.KEPT]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", help="use an installed browser, for example chrome")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        tab = browser.new_page()
        # An address, or the pictures would have none and would not load.
        tab.route("http://smallprint.test/**", lambda route: route.fulfill(body=PIXEL, content_type="image/gif")
                  if route.request.resource_type == "image" else route.fulfill(body="", content_type="text/html"))
        tab.goto("http://smallprint.test/")
        pages = [page for layout in ("", *LAYOUTS) for page in all_pages(layout)]
        complaints = {f"{page.layout or 'alone'}/{page.id}": found for page in pages if (found := verify(tab, page))}
        wrong = len(complaints)
        complaints |= {layout: found for layout in LAYOUTS if (found := verify_layout(tab, layout))}
        version = browser.version
        browser.close()
    if args.json:
        print(json.dumps({"browser": version, "complaints": complaints}, indent=2))
    else:
        for name, found in complaints.items():
            print(f"{name}: {'; '.join(found)}")
        print(f"{len(pages) - wrong} of {len(pages)} pages confirmed in Chromium {version}: "
              f"{len(all_pages())} cases, each alone and in {len(LAYOUTS)} full pages")
    return 1 if complaints else 0


if __name__ == "__main__":
    sys.exit(main())
