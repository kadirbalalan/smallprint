# What 31 setups do with the pages

Written by `tools/compare.py` on 2026-12-22, Python 3.13.13, Node v22.23.1.

Every setup reads the 35 cases four times: **alone**, on a page of about one kilobyte, and inside
a longer article on three full pages: a **news** site, a handbook (**docs**) and a **shop**, with menus, teasers,
forms, a cookie notice and a footer. The full pages have 1,243 to 1,676 words and 87
to 103 kB; most of the bytes are styles, icons and data for scripts, as on real pages.

This is not a ranking. A converter that keeps everything and an extractor that looks for the article are
different tools, and a converter never promised to leave hidden text or menus out. Setups with options use
documented ones that helped here. If there is a better way to call a tool, please open an issue.

`docling-slim` is the part of `docling` that reads HTML, without the models for PDFs. Firecrawl and Jina Reader
have not been tested yet. Both can run on your own machine, but as a server, and this script calls libraries.

## In numbers

One number means the same count in all four places. Otherwise: alone / news / docs / shop. More is better in
every column, if it is what you want from the tool. The last column counts five things on each full page that
are not the article, among them the menu, the footer and the cookie notice. One counts as left out if it is
missing on most of the pages.

| Package | Called as | Must be there, of 16 | Debatable, of 8 | Hidden text kept out, of 11 | Menus, teasers and notices left out, of 15 |
|---|---|---|---|---|---|
| beautifulsoup4 4.15.0 | `soup.get_text()` | 12 | 4 | 2 | 0 |
| beautifulsoup4 4.15.0 | `soup.get_text(" ", strip=True)` | 15 | 5 | 2 | 0 |
| crawl4ai 0.9.6 | `raw_markdown` | 16 | 6 | 2 | 0 |
| crawl4ai 0.9.6 | `raw_markdown` with `process_in_browser`, `flatten_shadow_dom`, `remove_overlay_elements` and `include_sup_sub` | 16 | 7 | 5 | 3 |
| crawl4ai 0.9.6 | `fit_markdown` with `PruningContentFilterLXML()` | 15 | 3 | 2 | 7 |
| docling-slim 2.159.1 | `convert_string(html)`, then `export_to_markdown()` | 16 / 15 / 16 / 16 | 6 | 5 | 7 |
| docling-slim 2.159.1 | the same with `infer_furniture=False` | 16 | 6 | 5 | 3 |
| html2text 2025.4.15 | `html2text(html)` | 16 | 6 | 1 | 0 |
| html2text 2025.4.15 | `HTML2Text()` with `include_sup_sub` | 16 | 7 | 1 | 0 |
| html-to-text 10.0.1 | `convert(html)` | 13 | 6 | 1 | 0 |
| html-to-text 10.0.1 | `convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block` | 16 | 6 | 1 | 0 |
| justext 5.1.1 | `justext(html, stoplist)`, good paragraphs | 14 / 14 / 14 / 15 | 3 | 4 | 15 |
| markdownify 1.2.4 | `markdownify(html)` | 16 | 6 | 1 | 0 |
| markdownify 1.2.4 | `markdownify(html, sup_symbol="^")` | 16 | 7 | 1 | 0 |
| markitdown 0.1.10 | `MarkItDown().convert_stream(…)` | 16 | 6 | 1 | 0 |
| @mozilla/readability 0.6.0 | `parse().textContent` | 12 | 2 | 5 | 15 |
| @mozilla/readability 0.6.0 | `parse().content`, then turndown | 16 | 3 | 5 | 15 |
| readability-lxml 0.9 | `summary()`, then lxml `text_content()` | 12 | 3 | 4 | 15 |
| readability-lxml 0.9 | `summary()`, then markdownify | 16 | 4 | 4 | 15 |
| resiliparse 2.1.0 | `extract_plain_text(html)` | 16 | 5 | 3 | 0 |
| resiliparse 2.1.0 | `extract_plain_text(html, main_content=True)` | 15 / 16 / 16 / 16 | 3 / 4 / 4 / 4 | 5 | 13 |
| resiliparse 2.1.0 | `extract_plain_text(html, skip_elements=[…])`, selectors for hidden elements | 16 | 5 | 6 | 0 |
| selectolax 1.0.2 | `LexborHTMLParser(html).text()` | 12 | 4 | 2 | 0 |
| selectolax 1.0.2 | `strip_tags([…])`, then `text(separator=" ", strip=True)` | 15 | 5 | 2 | 0 |
| trafilatura 2.4.0 | `extract(html)` | 15 | 3 | 5 | 15 |
| trafilatura 2.4.0 | `extract(html, output_format="markdown")` | 15 | 4 | 5 | 15 |
| trafilatura 2.4.0 | `extract(html, favor_recall, images, formatting)` | 15 | 5 | 5 | 15 |
| trafilatura 2.4.0 | `html2txt(html)`, everything and not only the article | 16 | 3 | 2 | 7 |
| turndown 7.2.5 | `turndown(html)` | 16 | 5 | 2 | 0 |
| turndown 7.2.5 | `turndown(html)` with the GFM plugin | 16 | 5 | 2 | 0 |
| Chromium 159.0.8154.113 | `document.body.innerText` | 15 | 3 | 7 | 0 |

28 of the 31 setups treat every case the same way in all four places.

## How often each page goes wrong

The number of setups, of 31, that lose or alter the text, or let the hidden text through.

| Page | Group | Alone | News | Docs | Shop |
|---|---|---|---|---|---|
| inline-not | must | 0 | 0 | 0 | 0 |
| drop-cap | must | 3 | 3 | 3 | 3 |
| table-cell | must | 5 | 5 | 5 | 5 |
| cells-glued | must | 5 | 5 | 5 | 5 |
| line-break | must | 5 | 5 | 5 | 5 |
| blockquote | must | 0 | 0 | 0 | 0 |
| definition-list | must | 5 | 5 | 5 | 5 |
| nested-list | must | 1 | 0 | 0 | 0 |
| code-block | must | 0 | 0 | 0 | 0 |
| after-box | must | 0 | 0 | 0 | 0 |
| short-last-line | must | 1 | 1 | 1 | 0 |
| link-sentence | must | 1 | 1 | 1 | 1 |
| layout-table | must | 0 | 1 | 0 | 0 |
| bare-div | must | 0 | 0 | 0 | 0 |
| custom-element | must | 3 | 3 | 3 | 3 |
| late-heading | must | 0 | 0 | 0 | 0 |
| figcaption | debatable | 3 | 3 | 3 | 3 |
| aside | debatable | 10 | 10 | 10 | 10 |
| details | debatable | 1 | 1 | 1 | 1 |
| footnote-price | debatable | 24 | 24 | 24 | 24 |
| image-alt | debatable | 12 | 12 | 12 | 12 |
| article-footer | debatable | 13 | 12 | 12 | 12 |
| soft-hyphen | debatable | 25 | 25 | 25 | 25 |
| shadow-template | debatable | 14 | 14 | 14 | 14 |
| hidden-attribute | hidden | 22 | 22 | 22 | 22 |
| display-none | hidden | 19 | 19 | 19 | 19 |
| css-class | hidden | 30 | 30 | 30 | 30 |
| template | hidden | 11 | 11 | 11 | 11 |
| comment | hidden | 0 | 0 | 0 | 0 |
| off-screen | hidden | 30 | 30 | 30 | 30 |
| zero-size | hidden | 31 | 31 | 31 | 31 |
| same-colour | hidden | 31 | 31 | 31 | 31 |
| closed-dialog | hidden | 25 | 25 | 25 | 25 |
| noscript | hidden | 14 | 14 | 14 | 14 |
| screen-reader | hidden | 30 | 30 | 30 | 30 |

## Which ones

Without a note, the text is lost (or the hidden text comes through) alone and in all three full pages. "not read"
means that the ordinary text around it is missing as well.

| Package | Called as | Visible text that went wrong | Debatable text that is missing or altered | Hidden text that came through |
|---|---|---|---|---|
| beautifulsoup4 | `soup.get_text()` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | footnote-price (glued), image-alt, soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| beautifulsoup4 | `soup.get_text(" ", strip=True)` | drop-cap (split) | image-alt, soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| crawl4ai | `raw_markdown` | nothing | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| crawl4ai | `raw_markdown` with `process_in_browser`, `flatten_shadow_dom`, `remove_overlay_elements` and `include_sup_sub` | nothing | soft-hyphen (invisible) | hidden-attribute, display-none, css-class, zero-size, same-colour, closed-dialog |
| crawl4ai | `fit_markdown` with `PruningContentFilterLXML()` | line-break (glued) | aside, footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| docling-slim | `convert_string(html)`, then `export_to_markdown()` | layout-table (not read in news) | footnote-price (glued), article-footer | css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| docling-slim | the same with `infer_furniture=False` | nothing | footnote-price (glued), article-footer | css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| html2text | `html2text(html)` | nothing | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| html2text | `HTML2Text()` with `include_sup_sub` | nothing | soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| html-to-text | `convert(html)` | table-cell (glued), cells-glued (glued), definition-list (glued) | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| html-to-text | `convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block` | nothing | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| justext | `justext(html, stoplist)`, good paragraphs | short-last-line (alone and in news, docs), link-sentence | footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, screen-reader |
| markdownify | `markdownify(html)` | nothing | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| markdownify | `markdownify(html, sup_symbol="^")` | nothing | soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| markitdown | `MarkItDown().convert_stream(…)` | nothing | footnote-price (glued), soft-hyphen (invisible) | hidden-attribute, display-none, css-class, template, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| @mozilla/readability | `parse().textContent` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | aside, footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible), shadow-template | css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| @mozilla/readability | `parse().content`, then turndown | nothing | aside, footnote-price (glued), article-footer, soft-hyphen (invisible), shadow-template | css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| readability-lxml | `summary()`, then lxml `text_content()` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | aside, footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible) | css-class, template, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| readability-lxml | `summary()`, then markdownify | nothing | aside, footnote-price (glued), article-footer, soft-hyphen (invisible) | css-class, template, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| resiliparse | `extract_plain_text(html)` | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| resiliparse | `extract_plain_text(html, main_content=True)` | nested-list (alone) | aside, footnote-price (glued), article-footer (alone), soft-hyphen (invisible), shadow-template | css-class, off-screen, zero-size, same-colour, closed-dialog, screen-reader |
| resiliparse | `extract_plain_text(html, skip_elements=[…])`, selectors for hidden elements | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | css-class, off-screen, zero-size, same-colour, screen-reader |
| selectolax | `LexborHTMLParser(html).text()` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | footnote-price (glued), image-alt, soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| selectolax | `strip_tags([…])`, then `text(separator=" ", strip=True)` | drop-cap (split) | image-alt, soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| trafilatura | `extract(html)` | custom-element | figcaption, aside, footnote-price (glued), image-alt, article-footer | hidden-attribute, css-class, off-screen, zero-size, same-colour, screen-reader |
| trafilatura | `extract(html, output_format="markdown")` | custom-element | figcaption, aside, image-alt, article-footer | hidden-attribute, css-class, off-screen, zero-size, same-colour, screen-reader |
| trafilatura | `extract(html, favor_recall, images, formatting)` | custom-element | figcaption, aside, article-footer | hidden-attribute, css-class, off-screen, zero-size, same-colour, screen-reader |
| trafilatura | `html2txt(html)`, everything and not only the article | nothing | aside, footnote-price (glued), image-alt, article-footer, shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| turndown | `turndown(html)` | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| turndown | `turndown(html)` with the GFM plugin | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | hidden-attribute, display-none, css-class, off-screen, zero-size, same-colour, closed-dialog, noscript, screen-reader |
| Chromium | `document.body.innerText` | drop-cap (split) | details, footnote-price (glued), image-alt, soft-hyphen (invisible), shadow-template | off-screen, zero-size, same-colour, screen-reader |

## What the output says

Only where the words are still there in another shape.

| Page | On the page | In the output | Setups |
|---|---|---|---|
| cells-glued | Children under 12 9 euros | eurosChildren under 129 eurosSeason | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()`<br>selectolax `LexborHTMLParser(html).text()` |
| definition-list | Notice period three months to the end of a quarter | Notice periodthree months to the end of a quarter | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()`<br>selectolax `LexborHTMLParser(html).text()` |
| drop-cap | Never mix this descaler with bleach. | N ever mix this descaler with bleach | beautifulsoup4 `soup.get_text(" ", strip=True)`<br>selectolax `strip_tags([…])`, then `text(separator=" ", strip=True)`<br>Chromium `document.body.innerText` |
| footnote-price | The plan costs 199 | The plan costs 1991 | beautifulsoup4 `soup.get_text()`<br>crawl4ai `raw_markdown`<br>crawl4ai `fit_markdown` with `PruningContentFilterLXML()`<br>docling-slim `convert_string(html)`, then `export_to_markdown()`<br>docling-slim the same with `infer_furniture=False`<br>html2text `html2text(html)`<br>html-to-text `convert(html)`<br>html-to-text `convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block`<br>justext `justext(html, stoplist)`, good paragraphs<br>markdownify `markdownify(html)`<br>markitdown `MarkItDown().convert_stream(…)`<br>@mozilla/readability `parse().textContent`<br>@mozilla/readability `parse().content`, then turndown<br>readability-lxml `summary()`, then lxml `text_content()`<br>readability-lxml `summary()`, then markdownify<br>resiliparse `extract_plain_text(html)`<br>resiliparse `extract_plain_text(html, main_content=True)`<br>resiliparse `extract_plain_text(html, skip_elements=[…])`, selectors for hidden elements<br>selectolax `LexborHTMLParser(html).text()`<br>trafilatura `extract(html)`<br>trafilatura `html2txt(html)`, everything and not only the article<br>turndown `turndown(html)`<br>turndown `turndown(html)` with the GFM plugin<br>Chromium `document.body.innerText` |
| line-break | open every day closed on public holidays | Octoberopen every dayclosed on public holidayslast | beautifulsoup4 `soup.get_text()`<br>crawl4ai `fit_markdown` with `PruningContentFilterLXML()`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()`<br>selectolax `LexborHTMLParser(html).text()` |
| table-cell | 45 euros for each day late | euros45 euros for each day late | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()`<br>selectolax `LexborHTMLParser(html).text()` |
