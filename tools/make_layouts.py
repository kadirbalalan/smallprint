"""Write the full pages that a test page can be put into: a news site, a handbook and a shop.

    python tools/make_layouts.py

Each layout becomes three files in src/smallprint/layouts/<name>/. page.html is everything around the article, before.html
and after.html are ordinary article text for the two sides of the test page. The town, the shop and the people in them do
not exist. Everything that makes a real page long is here as well: menus, icons, teasers, forms, inline CSS and data for
scripts. Change the text here and run the script again; a test compares the files with what it writes.
"""
import json
import random
from pathlib import Path

OUT = Path(__file__).parent.parent / "src" / "smallprint" / "layouts"


# One visible sentence from each of five places around the article. An extractor that promises the article should leave them
# out, and compare.py counts how many it does. The stock line and the price of the shop are not here: they belong to the page.
FURNITURE = {
    "news": {"menu": "Births and weddings", "sidebar": "Two goats back home after a night on the golf course",
             "teasers": "The last telephone box has a new job",
             "footer": "Published by the Ottermouth Newspaper Society",
             "cookies": "We and our 212 partners use cookies to show you advertising that suits you."},
    "docs": {"menu": "Working with children", "sidebar": "Stuck? Ask the people in the Tuesday chat.",
             "feedback": "Did this page answer your question?",
             "footer": "Built with a static site generator on 14 September 2026.",
             "cookies": "This handbook stores one cookie to remember which sections you have opened."},
    "shop": {"menu": "Presents for people who have everything", "bar": "Free delivery on orders over sixty euros until Sunday",
             "teasers": "Small hand brush, goat hair",
             "footer": "Ottermouth Goods, Harbour Road 11, open from Tuesday to Saturday.",
             "cookies": "We use cookies so that your basket is still full when you come back."},
}


def icon(seed, cls="icon"):
    """An inline SVG icon. Real pages carry dozens of them, and they are most of the bytes between two menu entries."""
    r = random.Random(seed)
    path = "M" + "".join(f"{r.choice('lhvcsq')}{r.uniform(-9, 9):.2f} {r.uniform(-9, 9):.2f}" for _ in range(14)) + "z"
    return (f'<svg class="{cls}" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
            f'<path fill="currentColor" d="{path}"></path></svg>')


def menu(entries, cls):
    items = "\n".join(f'<li class="{cls}__item"><a class="{cls}__link" href="/{slug(e)}" data-track="{cls}:{i}">'
                      f'{icon(cls + e)}<span>{e}</span></a></li>' for i, e in enumerate(entries))
    return f'<ul class="{cls}__list">\n{items}\n</ul>'


def slug(text):
    return "-".join("".join(c if c.isalnum() else " " for c in text.lower()).split())


def paragraphs(text):
    return "\n".join(f"<p>{' '.join(p.split())}</p>" if not p.lstrip().startswith("<") else p.strip()
                     for p in text.strip().split("\n\n"))


def css(name, colours):
    """The site's own rules, then the long tail of utility classes that a theme or a page builder adds to every page."""
    rules = [f":root{{--{name}-{k}:{v}}}" for k, v in colours.items()]
    for side in ("margin", "padding"):
        for edge in ("", "-top", "-right", "-bottom", "-left"):
            rules += [f".{name}-{side}{edge}-{n}{{{side}{edge}:{n * 4}px!important}}" for n in range(13)]
    for screen, width in (("sm", 480), ("md", 768), ("lg", 1024), ("xl", 1280)):
        inner = "".join(f".{name}-{screen}-col-{n}{{flex:0 0 {n / 12:.4%};max-width:{n / 12:.4%}}}" for n in range(1, 13))
        rules.append(f"@media (min-width:{width}px){{{inner}}}")
    return "\n".join(rules)


def state(name, titles):
    """What a script framework leaves in the page for itself. It holds teasers and settings, and no article text."""
    r = random.Random(name)
    items = [{"id": r.getrandbits(48), "slug": slug(t), "title": t, "image": f"/media/{r.getrandbits(64):016x}.webp",
              "sizes": [320, 480, 640, 960, 1280], "published": f"2026-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}",
              "flags": {"sticky": r.random() < .1, "premium": r.random() < .2, "comments": r.randint(0, 90)}}
             for t in titles * (160 // len(titles))]
    return json.dumps({"site": name, "build": f"{r.getrandbits(64):016x}", "items": items}, separators=(",", ":"))


def page(name, title_suffix, body, styles, titles, colours):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{{{title}}}} | {title_suffix}</title>
<meta property="og:title" content="{{{{title}}}}">
<meta property="og:site_name" content="{title_suffix}">
<meta property="og:type" content="website">
<link rel="icon" href="data:,">
<style>
{styles.strip()}
{css(name, colours)}
</style>
{{{{style}}}}
</head>
<body class="{name}">
{body.strip()}
<script type="application/json" id="{name}-state">{state(name, titles)}</script>
<script>
(function () {{
  document.querySelectorAll('[data-toggle]').forEach(function (button) {{
    button.addEventListener('click', function () {{
      var target = document.getElementById(button.getAttribute('data-toggle'));
      if (target) target.hidden = !target.hidden;
    }});
  }});
  var notice = document.getElementById('cookie-notice');
  if (notice) notice.querySelectorAll('button').forEach(function (button) {{
    button.addEventListener('click', function () {{ notice.remove(); }});
  }});
}})();
</script>
</body>
</html>
"""


BASE = """
*{box-sizing:border-box}
body{margin:0;background:#ffffff;color:#1d1f22;font:17px/1.6 Georgia,serif}
a{color:#0b4f8a}
img{max-width:100%;height:auto}
.icon{width:16px;height:16px;vertical-align:-2px;margin-right:6px}
ul[class$=__list]{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:4px 18px}
.skip-link{position:absolute;top:-60px;left:8px}
.skip-link:focus{top:8px}
.cookie-notice{position:fixed;right:16px;bottom:16px;width:340px;padding:16px;background:#f3f1ea;border:1px solid #b9b4a4;font-size:14px;z-index:20}
footer.site-footer{background:#22262b;color:#e8e8e8;padding:32px;margin-top:48px}
footer.site-footer a{color:#cfe3f5}
"""


def cookie_notice(text):
    return f"""<div id="cookie-notice" class="cookie-notice" role="dialog" aria-label="Cookies">
<p>{text}</p>
<button type="button">Accept all</button> <button type="button">Only what is needed</button> <a href="/privacy">Privacy policy</a>
</div>"""


# --- a news site -----------------------------------------------------------------------------------------------------

NEWS_SECTIONS = ["Home", "Town hall", "Schools", "Business", "Farming", "Police and fire", "Weather", "Sport", "Football",
                 "Rowing", "Culture", "Concerts", "Letters", "Obituaries", "Births and weddings", "Jobs", "Homes to rent",
                 "Puzzles", "Archive since 1948", "Photographs"]
NEWS_LATEST = ["Bakery on Mill Lane changes hands after forty years", "Council puts off its vote on the bus shelter",
               "Two goats back home after a night on the golf course", "Night work on the railway bridge begins on Sunday",
               "School orchestra wins second place in the county", "Farm shop to open on weekday evenings",
               "New roof for the swimming club, paid for by a raffle", "Why the town clock was eleven minutes slow",
               "Ice cream van and council agree on a quieter bell", "Library extends its hours during the exams",
               "A record pumpkin, and the wheelbarrow that gave way", "Fire service asks owners to clear their gutters"]
NEWS_RELATED = ["The volunteers who keep the footpaths open", "What the town spends on street lights, in one chart",
                "Ten years of the notebook: the letters we remember", "How the market got its Thursday back",
                "The last telephone box has a new job", "A walk along the canal with the man who dug it out",
                "Who owns the island? A short history of a long quarrel", "Three recipes from the harvest table"]
NEWS_COMMENTS = [
    ("Marta H.", "I read the notebook every week on the train and I have never once finished it before my stop. Please "
                 "keep it this long."),
    ("Old Quay", "The photograph from the quay is upside down in the printed edition. Nobody at our table noticed until "
                 "the coffee was gone."),
    ("J. Pell", "Could somebody tell the council that the new bins are too heavy to move once they are full? Mine has "
                "been in the lane since Easter."),
    ("Rowing club, second boat", "We were fourth, not fifth. It was close, and it was raining, but it was fourth."),
    ("Ines", "My grandfather laid the stones that the piece about the lane talks about. He would have liked to read it, "
             "and he would have found a mistake."),
    ("Teacher at the lower school", "Thank you for coming to see the garden. The beans are now taller than the children "
                                    "who planted them, and that has caused some discussion."),
]

NEWS_BEFORE = """
<div class="byline"><span class="byline__author">By <a href="/people/ruth-amsel">Ruth Amsel</a></span> <time datetime="2026-09-18">18 September 2026</time> <span class="byline__length">8 minutes</span></div>

<div class="share"><a href="/share/mail">{mail}Mail</a> <a href="/share/print">{print}Print</a> <a href="/share/save">{save}Save</a></div>

<p class="standfirst">The weekly notebook from our reporters: what we heard at the counter, in the council chamber and on the towpath, with the story in the headline further down.</p>

<figure class="lead"><img src="/media/quay-in-september.jpg" alt="" width="960" height="540"><figcaption>The old quay on Friday morning, before the market set up.</figcaption></figure>

The summer visitors have gone and the town can hear itself again. On Monday there were free tables outside both cafes at
noon, which has not happened since May, and the owner of the smaller one used the time to repaint his chairs. He chose the
same green as last year. Asked whether he had thought about another colour, he said that he had thought about it for a week,
and that thinking about it had been the nicest part.

Down at the water, the rowing club has taken its boats out of the racks to look at the hulls. Two of them need new varnish and
one needs more than that, because somebody left it in the sun with a wet towel across the seat. The club has not found out who it
was. It has put up a notice about towels instead, and the notice is polite in a way that everyone understands.

<h2>What the council talked about</h2>

The council met on Tuesday for three hours and ten minutes, and most of that went on the bus shelter. The old one lets in
the rain from the west, which is where the rain comes from. A new one with a glass wall would cost more than the money that was
set aside, and a cheaper one without the wall would do what the old one does. In the end the members agreed to ask the bus
company, which had not been invited, and to meet again in October.

There was better news about the lane behind the school. The surface has been repaired, the drain has been cleared, and the
children can walk to the back gate again without going along the main road. The headteacher thanked the two workers by name, and
one of them turned out to have been her pupil. He told the meeting that he had known about the drain since he was nine.

The members also heard a report about the street lights. Half of them now use new lamps that need a third of the power, and the
other half will follow before the winter. A few people have written to say that the new light is too white. The engineer
answered that it could be made warmer, that this would take one afternoon, and that she would have done it already if
somebody had asked her.

<h2>The story in the headline</h2>
"""

NEWS_AFTER = """
<h2>From the market</h2>

Apples have arrived, and with them the yearly discussion about which one is the best for a cake. The stall by the pump says
that it has to be a sour one, the stall by the steps says that sour apples are for people who cannot bake, and the two have stood
opposite each other for twenty years. We bought a kilo from both. The office ate one cake on Wednesday and one on Thursday, and
the vote was seven to seven, with the intern abstaining because he had eaten too much to decide.

Mushrooms are late this year. The woman who sells them walked the usual woods for two mornings and came back with enough for her
own lunch. She expects the first good weekend after the next long rain, and she would not say where, although we asked in
three different ways. Potatoes are plentiful, plums are nearly over, and the honey is darker than last year, since the lime
trees flowered for so long in the heat.

<h2>People</h2>

After thirty-one years behind the counter of the post office, Anneke Brandt sorted her last letters on Friday. She knows every
door in the town and most of the dogs, and she says that the parcels have become more and the handwriting less. Her colleagues
gave her a bicycle. She has already ridden it to the post office twice, once to collect a parcel and once, she admits, to see
whether they were managing.

The new vet has moved into the house by the lock with four cats, none of whom gets on with the others. She begins on the first of
October and will see farm animals in the mornings and everything smaller in the afternoons. Her first patient has already been
to the house, a duck with a limp, which had been brought by a boy who had carried it for two kilometres inside his jacket.

<h2>And finally</h2>

A reader has sent us a key that he found under the floor of his shed. It is as long as a hand and has a number on it, and he
would like to know what it opened. We have shown it to the locksmith, to the museum and to the priest. The locksmith thinks of a
gate, the museum thinks of a cellar, and the priest asked whether he might try it. It did not fit, but he said it was a pleasure
to have a reason to look at all of the doors.

The notebook appears every Friday. If you have seen something that belongs in it, write to us or come by the office on the
square, where there is usually somebody in and occasionally cake.
"""


def news():
    teaser = "\n".join(
        f'<li class="teaser"><a href="/news/{slug(t)}">{icon(t)}<h4 class="teaser__title">{t}</h4></a>'
        f'<span class="teaser__meta">{3 + i * 7} minutes ago</span></li>' for i, t in enumerate(NEWS_LATEST))
    related = "\n".join(
        f'<div class="card"><a href="/news/{slug(t)}"><img loading="lazy" src="/media/{slug(t)}.jpg" alt="" width="320" '
        f'height="180"><h3 class="card__title">{t}</h3></a><p class="card__text">Read the whole story</p></div>'
        for t in NEWS_RELATED)
    comments = "\n".join(
        f'<li class="comment" id="comment-{i}"><div class="comment__head"><b>{who}</b> <time>{9 + i}:2{i}</time></div>'
        f'<div class="comment__body"><p>{text}</p></div><a class="comment__reply" href="#comment-{i}">Reply</a></li>'
        for i, (who, text) in enumerate(NEWS_COMMENTS))
    body = f"""
<a class="skip-link" href="#main">Skip to the article</a>
<header class="site-header">
<div class="masthead"><a class="masthead__logo" href="/">Ottermouth Courier</a> <span>Friday, 18 September 2026</span> <a href="/subscribe">Subscribe from two euros a week</a> <a href="/login">{icon("login")}Sign in</a></div>
<nav class="main-nav" aria-label="Sections">
{menu(NEWS_SECTIONS, "main-nav")}
</nav>
<div class="ticker"><b>Latest</b> <a href="/news/roadworks">Roadworks on the ring road until Wednesday evening</a></div>
</header>
<div class="columns">
<main id="main">
<nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/culture">Culture</a> / <a href="/notebook">Notebook</a></nav>
<article class="story">
{{{{article}}}}
</article>
<div class="tags">Topics: {" ".join(f'<a href="/topic/{t}">{t}</a>' for t in ("notebook", "market", "council", "river", "people"))}</div>
<section class="comments" id="comments">
<h2>{len(NEWS_COMMENTS)} comments</h2>
<ol class="comments__list-plain">
{comments}
</ol>
<form action="/comments" method="post"><label>Your comment <textarea name="comment" rows="4"></textarea></label> <button>Send</button></form>
</section>
</main>
<aside class="sidebar" aria-label="More news">
<section class="widget"><h3>Latest news</h3><ul class="teasers">
{teaser}
</ul></section>
<section class="widget widget--letter"><h3>The Courier by email</h3><p>Every weekday at seven, the five stories people talk about.</p>
<form action="/letter"><label>Email <input type="email" name="email"></label> <button>Sign me up</button></form></section>
<section class="widget ad"><span class="ad__label">Advertisement</span><a href="/ads/114"><img src="/ads/114.jpg" alt="" width="300" height="250"></a></section>
<section class="widget"><h3>Most read</h3><ol>
{"".join(f'<li><a href="/news/{slug(t)}">{t}</a></li>' for t in NEWS_LATEST[4:10])}
</ol></section>
</aside>
</div>
<section class="related" aria-label="More from the notebook">
<h2>You may also like</h2>
<div class="cards">
{related}
</div>
</section>
<footer class="site-footer">
{menu(["Contact", "Editorial rules", "Corrections", "Advertise", "Printed edition", "Delivery", "Terms of use", "Privacy", "Accessibility"], "footer-nav")}
<p>Published by the Ottermouth Newspaper Society, 4 Quay Street. All rights reserved.</p>
</footer>
{cookie_notice("We and our 212 partners use cookies to show you advertising that suits you.")}
"""
    styles = BASE + """
.site-header{border-bottom:3px double #1d1f22;padding:12px 24px;font-family:Arial,sans-serif;font-size:14px}
.masthead{display:flex;gap:24px;align-items:baseline}
.masthead__logo{font:700 32px Georgia,serif;color:#1d1f22;text-decoration:none;flex:1}
.columns{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:40px;max-width:1160px;margin:0 auto;padding:24px}
.story h1{font-size:40px;line-height:1.15;margin:.3em 0}
.standfirst{font-size:20px;color:#4a4e54}
.byline,.share,.breadcrumb,.tags{font:14px Arial,sans-serif;color:#4a4e54}
.sidebar{font:15px/1.4 Arial,sans-serif}
.teasers{list-style:none;padding:0}
.teaser{border-bottom:1px solid #dddddd;padding:8px 0}
.teaser h4{display:inline;font-size:15px}
.teaser__meta{display:block;color:#4a4e54}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:20px}
.related{max-width:1160px;margin:0 auto;padding:0 24px}
"""
    before = NEWS_BEFORE.format(mail=icon("mail"), print=icon("print"), save=icon("save"))
    return (page("courier", "Ottermouth Courier", body, styles, NEWS_LATEST + NEWS_RELATED,
                 {"ink": "#1d1f22", "paper": "#ffffff", "accent": "#a3261b", "line": "#dddddd"}),
            before, NEWS_AFTER)


# --- a handbook ------------------------------------------------------------------------------------------------------

DOCS_TREE = {
    "Start here": ["What this handbook is", "Your first week", "Who does what", "Words we use", "Getting a key"],
    "The house": ["Opening up", "Closing down", "Heating", "Kitchen", "Fire drill", "Lost property", "Bins and recycling"],
    "Events": ["Booking a room", "Chairs and tables", "Sound and light", "Selling tickets", "After the event"],
    "Money": ["The cash box", "Getting money back", "Donations", "The yearly budget", "Receipts"],
    "Computers": ["The shared calendar", "Mailing list", "Website", "Backups", "Printer", "Passwords"],
    "People": ["New volunteers", "First aid", "Working with children", "When there is a quarrel", "Saying thank you"],
    "Reference": ["Checklists", "Forms", "Telephone numbers", "Floor plan", "Minutes since 2009", "Changes"],
}

DOCS_BEFORE = """
This page belongs to the handbook of the Ottermouth Community House. It is written for volunteers who are on duty alone for the
first time, and it is kept short enough to be read standing up. Everything here has gone wrong at least once, which is how it
came to be written down.

<h2 id="before-you-begin">Before you begin<a class="headerlink" href="#before-you-begin" title="Link to this heading">#</a></h2>

Look at the shared calendar first. It tells you who is in the building, which rooms are booked and whether somebody has left a
message for the next person. If the calendar and the notice board disagree, believe the calendar, and then change the notice
board so that the next person does not have to choose.

<ul>
<li>The key hangs in the box by the side door, and the code for the box is changed on the first of the month.</li>
<li>The light switch for the hall is behind the curtain, on the left, at the height of your elbow.</li>
<li>The telephone in the office works even when the power is off.</li>
</ul>

You do not need to know everything on this page by heart. You need to know that it exists, where the printed copy is, and which
of the numbers on the last page answers at night. The printed copy is in the red folder, and the red folder is in the office,
unless somebody is reading it, in which case it is in the kitchen.

<h2 id="who-decides">Who decides<a class="headerlink" href="#who-decides" title="Link to this heading">#</a></h2>

Whoever is on duty decides. That is a rule and not a kindness: the committee cannot be reached in the evening, and most
questions cannot wait for its next meeting. Write down what you decided and why, in two sentences, in the book on the desk. Nobody
has ever been blamed for a decision that was in the book.

<table>
<thead><tr><th>Question</th><th>Who answers it</th><th>When</th></tr></thead>
<tbody>
<tr><td>A room is booked twice</td><td>The person on duty</td><td>At once</td></tr>
<tr><td>Something is broken</td><td>The house group</td><td>Within a week</td></tr>
<tr><td>Something is dangerous</td><td>The person on duty, then the house group</td><td>At once</td></tr>
<tr><td>Somebody wants their money back</td><td>The treasurer</td><td>On the next Monday</td></tr>
</tbody>
</table>

If you are not sure whether something is dangerous, it is. Lock the door, put a chair in front of it with a note, and ring
somebody from the house group. They would rather be woken for nothing than find out in the morning.

<h2 id="this-topic">The topic of this page<a class="headerlink" href="#this-topic" title="Link to this heading">#</a></h2>
"""

DOCS_AFTER = """
<h2 id="when-it-does-not-work">When it does not work<a class="headerlink" href="#when-it-does-not-work" title="Link to this heading">#</a></h2>

Start with the simple things, in this order, and stop as soon as one of them helps. Most evenings end at the second step. If you
reach the last one, you have earned a biscuit, and they are in the tin behind the coffee.

<ol>
<li>Check that it is switched on at the wall as well as on the thing itself.</li>
<li>Read the note that is stuck to it. There is nearly always a note.</li>
<li>Look in the book on the desk, where the last person may have written what they tried.</li>
<li>Ring the house group and tell them what you have done so far.</li>
</ol>

Please do not repair anything that has a cable, even if you know how. We believe you, but the insurance does not, and the last
person who knew how is the reason why the kitchen clock runs backwards. The house group has a list of people who are allowed to,
and two of them live in the next street.

<div class="admonition note"><p class="admonition-title">Good to know</p><p>The caretaker comes on Tuesday and Friday mornings. A note on her desk is read; a message on the machine may not be.</p></div>

<h2 id="writing-it-down">Writing it down<a class="headerlink" href="#writing-it-down" title="Link to this heading">#</a></h2>

At the end of your duty, write three lines in the book: who was here, what was unusual, and what the next person has to know. If
nothing was unusual, write that. An empty page makes people wonder, and then they ring you at home. The books go back to 2009,
and they are better reading than you would expect, above all the winter in which the boiler had a name.

Photographs help when something is broken. Send them to the mailing list with the room in the subject line, because the house
group looks at the list on a small screen and in a hurry. One picture from far away and one from close by are enough.

<h2 id="changing-this-page">Changing this page<a class="headerlink" href="#changing-this-page" title="Link to this heading">#</a></h2>

Anybody who works here may change the handbook. If a sentence was no help to you, it will be no help to the next person either, so
rewrite it while you still remember what you were looking for. Keep to short sentences, say what to do before you say why, and
take out one line for every line you put in. Large changes go to the monthly meeting, where they are read aloud, which is the
quickest way to find out whether they are any good.
"""


def docs():
    tree = "\n".join(
        f'<p class="caption" role="heading" aria-level="2"><span class="caption-text">{part}</span></p>\n<ul class="toctree">\n' +
        "\n".join(f'<li class="toctree-l1"><a class="reference internal" href="/{slug(part)}/{slug(t)}.html">{icon(part + t)}{t}</a>'
                  f'<button class="toctree-expand" data-toggle="sub-{slug(t)}" aria-label="Open the section">{icon(t + "open")}</button>'
                  f'<ul id="sub-{slug(t)}" hidden><li class="toctree-l2"><a class="reference internal" '
                  f'href="/{slug(part)}/{slug(t)}.html#short">In short</a></li><li class="toctree-l2"><a class="reference internal" '
                  f'href="/{slug(part)}/{slug(t)}.html#detail">In detail</a></li></ul></li>' for t in topics) + "\n</ul>"
        for part, topics in DOCS_TREE.items())
    toc = "\n".join(f'<li><a href="#{slug(t)}">{t}</a></li>' for t in
                    ("Before you begin", "Who decides", "This topic", "When it does not work", "Writing it down",
                     "Changing this page"))
    body = f"""
<a class="skip-link" href="#content">Skip to the text</a>
<header class="topbar"><button data-toggle="side" aria-label="Menu">{icon("burger")}</button> <a href="/">Community House Handbook</a>
<form role="search" action="/search"><input type="search" name="q" placeholder="Search the handbook"> <button>{icon("search")}Search</button></form>
<label>Version <select><option>2026 autumn</option><option>2026 spring</option><option>2025</option></select></label> <a href="/print">{icon("printer")}Print</a></header>
<div class="announcement">The spring edition of this handbook is no longer looked after.</div>
<div class="grid-for-nav">
<nav id="side" class="nav-side" aria-label="Handbook">
{tree}
</nav>
<div class="content-wrap">
<div role="navigation" class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Handbook</a> &raquo; <a href="/the-house/">The house</a> &raquo; <span>{{{{title}}}}</span> <a class="edit" href="/edit">{icon("pencil")}Edit this page</a></div>
<div role="main" class="document" id="content">
<div class="rst-content">
<section id="page">
{{{{article}}}}
</section>
</div>
</div>
<div class="feedback"><p>Did this page answer your question?</p> <button>{icon("up")}Yes</button> <button>{icon("down")}No</button></div>
<div class="prev-next"><a rel="prev" href="/the-house/heating.html">{icon("left")}Previous: Heating</a> <a rel="next" href="/the-house/kitchen.html">Next: Kitchen{icon("right")}</a></div>
</div>
<div class="toc" aria-label="On this page"><p class="toc-title">On this page</p><ul>
{toc}
</ul><p class="toc-help">Stuck? Ask the people in the Tuesday chat.</p></div>
</div>
<footer class="site-footer">
{menu(["About the house", "Opening hours", "Join us", "Imprint", "Privacy", "Source of this handbook"], "footer-nav")}
<p>Text may be shared under the same terms. Built with a static site generator on 14 September 2026.</p>
</footer>
{cookie_notice("This handbook stores one cookie to remember which sections you have opened.")}
"""
    styles = BASE + """
body.handbook{font:16px/1.65 Arial,sans-serif}
.topbar{display:flex;gap:18px;align-items:center;padding:10px 20px;background:#17324d;color:#ffffff}
.topbar a{color:#ffffff}
.announcement{background:#fff3cd;padding:8px 20px}
.grid-for-nav{display:grid;grid-template-columns:270px minmax(0,1fr) 200px;gap:32px}
.nav-side{background:#f5f6f7;padding:16px;font-size:14px}
.toctree{list-style:none;margin:0;padding:0}
.caption-text{font-weight:700;text-transform:uppercase;font-size:12px}
.toctree-expand{border:0;background:none;float:right}
.document{max-width:760px}
.document table{border-collapse:collapse}
.document td,.document th{border:1px solid #cccccc;padding:6px 10px}
.document pre{background:#f5f6f7;padding:12px;overflow:auto}
.admonition{background:#e7f2fa;padding:12px}
.headerlink{margin-left:8px;font-size:14px}
.toc{font-size:14px;padding-top:20px}
.prev-next{display:flex;justify-content:space-between;margin-top:32px}
"""
    titles = [t for topics in DOCS_TREE.values() for t in topics]
    return (page("handbook", "Community House Handbook", body, styles, titles,
                 {"ink": "#222222", "paper": "#ffffff", "bar": "#17324d", "line": "#cccccc"}),
            DOCS_BEFORE, DOCS_AFTER)


# --- a shop ----------------------------------------------------------------------------------------------------------

SHOP_MENU = {
    "Kitchen": ["Knives", "Boards", "Pans", "Bowls", "Tea and coffee", "Linen", "Storage jars"],
    "Garden": ["Hand tools", "Watering", "Seeds", "Pots", "Bird houses", "Gloves"],
    "Workshop": ["Saws", "Planes", "Chisels", "Oils and waxes", "Benches", "Measuring"],
    "Children": ["Wooden toys", "Books", "Craft boxes", "Outdoor games"],
    "Home": ["Lamps", "Blankets", "Baskets", "Brushes and brooms", "Candles", "Hooks and rails"],
}
SHOP_PRODUCTS = [("Ash broom with a long handle", "34.00"), ("Bread board, oiled oak", "48.00"), ("Enamel jug, one litre", "22.50"),
                 ("Linen apron in slate grey", "39.00"), ("Beeswax polish, large tin", "14.00"), ("Folding rule, two metres", "17.00"),
                 ("Set of four beakers", "28.00"), ("Willow basket with a lid", "56.00"), ("Seed box for ten packets", "31.00"),
                 ("Wool blanket, undyed", "118.00"), ("Coat rail with five hooks", "44.00"), ("Small hand brush, goat hair", "19.00")]
SHOP_REVIEWS = [
    ("Good, honest thing", "Hanne", "It arrived two days early and was packed in paper instead of plastic. The colour is a little "
                                    "darker than on my screen, and I like it better that way."),
    ("Bought a second one", "T. Okafor", "The first went to my sister, who came to visit and would not give it back. The second is for "
                                         "me, and I have written my name on it."),
    ("Does what it should", "Pilar", "No surprises, and that is what I want from a shop. The person on the telephone knew the "
                                     "answer to my question without looking it up."),
    ("Smaller than I thought", "Goran", "I should have read the measurements. They took it back without a word and sent the larger one, "
                                        "so it still gets four stars."),
    ("A present that was used", "Lotte and Sam", "Most wedding presents are in the cellar. This one is on the table every day, and "
                                                 "it has begun to look as if it had always been there."),
]

SHOP_BEFORE = """
<div class="product-meta"><span class="stars" aria-label="4.7 out of 5">{star}{star}{star}{star}{star}</span> <a href="#reviews">41 reviews</a> <span class="sku">Article 20-1184</span></div>

We have been selling things that last from the same building since 1987. This page tells you about one of them, and it is longer
than it would have to be, because the questions we are asked at the counter are longer too. If you only want the measurements,
they are in the box on the right.

<ul class="features">
<li>Made in small numbers by people we have visited</li>
<li>Every part can be ordered again, also in ten years</li>
<li>Sent in paper and card, with no plastic in the parcel</li>
</ul>

Everything we sell has been in use here for at least a season before it goes on the shelf. The kitchen upstairs, the garden behind
the yard and the four children of the family do the testing, and about one thing in three does not pass. The makers hear from
us why, and some of them come back with a better version. Two of our best sellers failed the first time.

<h2>Material and making</h2>

The wood comes from forests within a day's drive, it is dried for two years, and it is worked by hand where a machine would
leave a mark. That means that no two pieces are quite alike. The grain may run differently from the picture, and a small knot is
not a fault. Metal parts are forged and not stamped, screws are brass, and there is no glue in any place that will get wet.

Oil the wood once before you use it and then whenever it looks thirsty. Any kitchen oil that dries will do, linseed is the best
one, and olive oil is not, since it stays sticky. Put it on thinly with a cloth, wait for a quarter of an hour and wipe off what the
wood did not want. Spread the cloth out to dry in the open air afterwards.

<h2>From our journal</h2>
"""

SHOP_AFTER = """
<h2>Looking after it</h2>

Wipe it with a damp cloth, dry it at once and keep it away from the radiator. The dishwasher is the end of almost everything
we sell, and it does not take long. If it has gone grey, rub it with fine sandpaper along the grain and oil it again, and in most
cases it will look better than it did on the first day. We do this for you at the counter if you bring it in, and it takes about as
long as a cup of tea.

<h2>Sending and returning</h2>

Parcels leave the house on every working day at three. Within the country they take one or two days, and to the neighbouring
countries three to five. Large things are brought by two people who carry them up the stairs and take the packaging away with
them. You can choose the day but not the hour, though they will ring you when they are about thirty minutes away.

If it is not what you had in mind, send it back within sixty days. It may have been used, as long as somebody else could still
enjoy it. Put it in the box it came in, stick the label on it and hand it in at any post office. The money is back in your account
about four days after the parcel is back on our table, and we do not ask for a reason, although we are always curious.

<h2>Repairs</h2>

Things break, most often on a Sunday. Write to us with a picture and we will tell you whether you can mend it yourself, with which
part, and what it costs. If you cannot, send it in. The workshop has two benches and a waiting list of about two weeks, and it has
sent back things that were older than the people who work there. What cannot be saved becomes handles, spoons and kindling.
"""


def shop():
    mega = "\n".join(
        f'<li class="mega__item"><button data-toggle="mega-{slug(k)}">{k}{icon(k)}</button><div class="mega__panel" id="mega-{slug(k)}" hidden>'
        f'{menu(v, "mega")}</div></li>' for k, v in SHOP_MENU.items())
    cards = "\n".join(
        f'<div class="product-card"><a href="/products/{slug(n)}"><img loading="lazy" src="/cdn/{slug(n)}.webp" alt="" width="300" '
        f'height="300"><div class="product-card__name">{n}</div></a><div class="product-card__price">{p} euros</div>'
        f'<form action="/cart/add"><input type="hidden" name="id" value="{4410 + i}"><button>{icon(n)}Add to basket</button></form></div>'
        for i, (n, p) in enumerate(SHOP_PRODUCTS))
    reviews = "\n".join(
        f'<div class="review"><div class="review__stars">{icon("star") * 5}</div><div class="review__title">{t}</div>'
        f'<div class="review__text">{text}</div><div class="review__by">{who}, checked purchase</div></div>'
        for t, who, text in SHOP_REVIEWS)
    body = f"""
<a class="skip-link" href="#product">Skip to the product</a>
<div class="bar">Free delivery on orders over sixty euros until Sunday</div>
<header class="shop-header"><a class="shop-header__logo" href="/">Ottermouth Goods</a>
<form action="/search"><input type="search" name="q" placeholder="What are you looking for?"> <button>{icon("search")}Search</button></form>
<a href="/account">{icon("account")}Account</a> <a href="/wishlist">{icon("heart")}Wish list</a> <a href="/cart">{icon("cart")}Basket (0)</a>
<nav aria-label="Shop"><ul class="mega__list">
{mega}
<li class="mega__item"><a class="mega__link" href="/presents">Presents for people who have everything</a></li>
</ul></nav></header>
<main id="maincontent" class="page-main">
<div class="crumbs"><a href="/">Home</a> <span>/</span> <a href="/kitchen">Kitchen</a> <span>/</span> <a href="/kitchen/all">All of the kitchen</a></div>
<div id="product" class="product">
<div class="product__media">
<img src="/cdn/20-1184-front.webp" alt="" width="560" height="560">
<div class="thumbs">{"".join(f'<button><img src="/cdn/20-1184-{i}.webp" alt="" width="72" height="72"></button>' for i in range(1, 6))}</div>
</div>
<div class="product__buy">
<div class="product__name">Beech board with a groove</div>
<div class="price">64.00 euros</div>
<form action="/cart/add"><label>Size <select name="size"><option>Small</option><option>Medium</option><option>Large</option></select></label>
<label>Number <input type="number" name="n" value="1" min="1"></label> <button class="buy">{icon("cart")}Put it in the basket</button></form>
<div class="stock">In stock, with you on Thursday if you order today</div>
<table class="spec"><tbody><tr><th>Length</th><td>38 cm</td></tr><tr><th>Width</th><td>21 cm</td></tr><tr><th>Weight</th><td>940 g</td></tr><tr><th>Wood</th><td>beech, oiled</td></tr></tbody></table>
<div class="pay">{icon("card")}{icon("bank")}{icon("invoice")} Card, bank transfer or invoice</div>
</div>
</div>
<div class="tabs"><button data-toggle="none">Description</button> <button data-toggle="none">Reviews</button> <button data-toggle="none">Questions</button></div>
<section class="product-description"><div class="rte">
{{{{article}}}}
</div></section>
<div class="reviews" id="reviews"><div class="reviews__head">What customers say</div>
{reviews}
<button class="more">Show all 41 reviews</button></div>
<div class="recommend"><div class="recommend__head">Customers who bought this also bought</div>
<div class="product-grid">
{cards}
</div></div>
</main>
<div class="letter"><div>Ten per cent off your first order when you join our letter</div><form action="/letter"><input type="email" placeholder="Your email"> <button>Join</button></form></div>
<footer class="site-footer">
{menu(["Delivery", "Returns", "Repairs", "Gift cards", "Our shop", "Jobs", "Makers", "Terms", "Privacy", "Imprint", "Wholesale", "Contact"], "footer-nav")}
<p>All prices include tax. Ottermouth Goods, Harbour Road 11, open from Tuesday to Saturday.</p>
</footer>
{cookie_notice("We use cookies so that your basket is still full when you come back.")}
"""
    styles = BASE + """
body.goods{font:16px/1.55 Arial,sans-serif}
.bar{background:#2f4a3c;color:#ffffff;text-align:center;padding:6px}
.shop-header{display:flex;flex-wrap:wrap;gap:20px;align-items:center;padding:16px 28px;border-bottom:1px solid #dddddd}
.shop-header nav{flex-basis:100%}
.shop-header__logo{font-size:26px;font-weight:700;color:#2f4a3c;text-decoration:none;flex:1}
.crumbs{padding:10px 28px;font-size:13px}
.product{display:grid;grid-template-columns:560px 1fr;gap:40px;padding:0 28px}
.product__name{font-size:30px}
.price{font-size:28px;font-weight:700}
.buy{background:#2f4a3c;color:#ffffff;border:0;padding:12px 24px}
.tabs{padding:20px 28px;border-bottom:1px solid #dddddd}
.product-description{max-width:820px;padding:0 28px}
.reviews,.recommend,.letter{padding:28px}
.review{border-top:1px solid #dddddd;padding:14px 0;max-width:760px}
.review__title,.reviews__head,.recommend__head{font-weight:700}
.product-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:24px}
.letter{background:#f1efe8}
"""
    titles = [n for n, _ in SHOP_PRODUCTS] + [t for v in SHOP_MENU.values() for t in v]
    return (page("goods", "Ottermouth Goods", body, styles, titles,
                 {"ink": "#222222", "paper": "#ffffff", "green": "#2f4a3c", "line": "#dddddd"}),
            SHOP_BEFORE.format(star=icon("star")), SHOP_AFTER)


def build():
    """Return {path: text} for every file of every layout."""
    out = {}
    for name, make in (("news", news), ("docs", docs), ("shop", shop)):
        around, before, after = make()
        out |= {f"{name}/page.html": around, f"{name}/before.html": paragraphs(before) + "\n",
                f"{name}/after.html": paragraphs(after) + "\n"}
    return out


if __name__ == "__main__":
    for path, text in build().items():
        (OUT / path).parent.mkdir(parents=True, exist_ok=True)
        (OUT / path).write_text(text, encoding="utf-8")
        print(f"{len(text):>8,} {path}")
