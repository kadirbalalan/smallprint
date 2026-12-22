# What 19 setups do with the pages

Written by `tools/compare.py` on 2026-12-22, Python 3.12.11, Node v22.23.1.

This is not a ranking. A converter that keeps everything and an extractor that looks for the article are different tools, and a converter never promised to leave hidden text out. Setups with options use documented ones that helped here. If there is a better way to call a tool, please open an issue.

| Package | Called as | Visible text that went wrong | Debatable text that is missing or altered | Hidden text kept out |
|---|---|---|---|---|
| beautifulsoup4 4.15.0 | `soup.get_text()` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | footnote-price (glued), image-alt, soft-hyphen (invisible), shadow-template | 2 of 11: template, comment |
| beautifulsoup4 4.15.0 | `soup.get_text(" ", strip=True)` | drop-cap (split) | image-alt, soft-hyphen (invisible), shadow-template | 2 of 11: template, comment |
| html2text 2025.4.15 | `html2text(html)` | nothing | footnote-price (glued), soft-hyphen (invisible) | 1 of 11: comment |
| html-to-text 10.0.1 | `convert(html)` | table-cell (glued), cells-glued (glued), definition-list (glued) | footnote-price (glued), soft-hyphen (invisible) | 1 of 11: comment |
| html-to-text 10.0.1 | `convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block` | nothing | footnote-price (glued), soft-hyphen (invisible) | 1 of 11: comment |
| justext 5.1.1 | `justext(html, stoplist)`, good paragraphs | short-last-line, link-sentence | footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible), shadow-template | 4 of 11: template, comment, closed-dialog, noscript |
| markdownify 1.2.4 | `markdownify(html)` | nothing | footnote-price (glued), soft-hyphen (invisible) | 1 of 11: comment |
| markdownify 1.2.4 | `markdownify(html, sup_symbol="^")` | nothing | soft-hyphen (invisible) | 1 of 11: comment |
| markitdown 0.1.10 | `MarkItDown().convert_stream(…)` | nothing | footnote-price (glued), soft-hyphen (invisible) | 1 of 11: comment |
| @mozilla/readability 0.6.0 | `parse().textContent` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | aside, footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible), shadow-template | 5 of 11: hidden-attribute, display-none, template, comment, noscript |
| @mozilla/readability 0.6.0 | `parse().content`, then turndown | nothing | aside, footnote-price (glued), article-footer, soft-hyphen (invisible), shadow-template | 5 of 11: hidden-attribute, display-none, template, comment, noscript |
| readability-lxml 0.9 | `summary()`, then lxml `text_content()` | table-cell (glued), cells-glued (glued), line-break (glued), definition-list (glued) | aside, footnote-price (glued), image-alt, article-footer, soft-hyphen (invisible) | 4 of 11: hidden-attribute, display-none, comment, noscript |
| readability-lxml 0.9 | `summary()`, then markdownify | nothing | aside, footnote-price (glued), article-footer, soft-hyphen (invisible) | 4 of 11: hidden-attribute, display-none, comment, noscript |
| trafilatura 2.4.0 | `extract(html)` | custom-element | figcaption, aside, footnote-price (glued), image-alt, article-footer | 5 of 11: display-none, template, comment, closed-dialog, noscript |
| trafilatura 2.4.0 | `extract(html, output_format="markdown")` | custom-element | figcaption, aside, image-alt, article-footer | 5 of 11: display-none, template, comment, closed-dialog, noscript |
| trafilatura 2.4.0 | `extract(html, favor_recall, images, formatting)` | custom-element | figcaption, aside, article-footer | 5 of 11: display-none, template, comment, closed-dialog, noscript |
| turndown 7.2.5 | `turndown(html)` | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | 2 of 11: template, comment |
| turndown 7.2.5 | `turndown(html)` with the GFM plugin | nothing | footnote-price (glued), soft-hyphen (invisible), shadow-template | 2 of 11: template, comment |
| Chromium 159.0.8154.113 | `document.body.innerText` | drop-cap (split) | details, footnote-price (glued), image-alt, soft-hyphen (invisible), shadow-template | 7 of 11: hidden-attribute, display-none, css-class, template, comment, closed-dialog, noscript |

## What the output says

Only where the words are still there in another shape.

| Page | On the page | In the output | Setups |
|---|---|---|---|
| cells-glued | Children under 12 9 euros | eurosChildren under 129 eurosSeason | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()` |
| definition-list | Notice period three months to the end of a quarter | Notice periodthree months to the end of a quarter | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()` |
| drop-cap | Never mix this descaler with bleach. | N ever mix this descaler with bleach | beautifulsoup4 `soup.get_text(" ", strip=True)`<br>Chromium `document.body.innerText` |
| footnote-price | The plan costs 199 | The plan costs 1991 | beautifulsoup4 `soup.get_text()`<br>html2text `html2text(html)`<br>html-to-text `convert(html)`<br>html-to-text `convert(html, …)`, `table` as `dataTable`, `dt` and `dd` as `block`<br>justext `justext(html, stoplist)`, good paragraphs<br>markdownify `markdownify(html)`<br>markitdown `MarkItDown().convert_stream(…)`<br>@mozilla/readability `parse().textContent`<br>@mozilla/readability `parse().content`, then turndown<br>readability-lxml `summary()`, then lxml `text_content()`<br>readability-lxml `summary()`, then markdownify<br>trafilatura `extract(html)`<br>turndown `turndown(html)`<br>turndown `turndown(html)` with the GFM plugin<br>Chromium `document.body.innerText` |
| line-break | open every day closed on public holidays | Octoberopen every dayclosed on public holidayslast | beautifulsoup4 `soup.get_text()`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()` |
| table-cell | 45 euros for each day late | euros45 euros for each day late | beautifulsoup4 `soup.get_text()`<br>html-to-text `convert(html)`<br>@mozilla/readability `parse().textContent`<br>readability-lxml `summary()`, then lxml `text_content()` |
