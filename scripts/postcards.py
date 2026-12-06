"""Publish the same reviewed questions and photo credits in the quiz and the album."""
from html import escape as e
from pathlib import Path
from urllib.parse import urlencode
import json, re
from heritage_pages import BASE


def credit(card):
    return (f'<a href="{e(card["source"])}">{e(card["photographer"])}</a> · '
            f'<a href="{e(card["licence_url"])}">{e(card["licence"])}</a>')


def photo(card, prefix):
    return f'<img src="{prefix}photos/{card["slug"]}.webp" alt="{e(card["alt"])}">'


def page(path, title, summary, body, prefix, image=''):
    social = f'<meta property="og:image" content="{BASE}photos/{image}.webp">' if image else ''
    return f'''<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · Forgotten Places</title><meta name="description" content="{e(summary)}">
<link rel="canonical" href="{BASE}{path}"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(summary)}"><meta property="og:url" content="{BASE}{path}">{social}
<link rel="stylesheet" href="{prefix}style.css"><link rel="stylesheet" href="{prefix}postcards.css">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script><meta name="theme-color" content="#343727"><link rel="icon" type="image/svg+xml" href="{prefix}ruin.svg"><link rel="stylesheet" href="{prefix}identity.css"></head>
<body data-tool-id="forgottenplaces"><header class="masthead"><nav class="wrap" aria-label="Site"><a class="seal" href="{prefix}"><img src="{prefix}ruin.svg" width="44" height="44" alt="">Forgotten Places</a><a href="{prefix}postcards/">Photo stories</a><a href="https://coolcode.ca/">CoolCode.ca</a></nav></header>
<main class="album wrap">{body}</main></body></html>'''


def build_postcards(root, stage, records):
    cards = json.loads((Path(root)/'scripts/postcards.json').read_text())
    by_id = {r['id']: r for r in records}
    cards = [c for c in cards if c['id'] in by_id]
    seen = set()
    routes, tiles = [], []
    index = stage/'index.html'
    if not cards:
        index.write_text(index.read_text().replace('<!-- POSTCARDS -->',''))
        return routes
    folder = stage/'postcards'
    folder.mkdir()
    for i, c in enumerate(cards):
        slug = c['slug']
        if (not re.fullmatch('[a-z0-9-]+',slug) or slug in seen
                or len(set(c['choices'])) != 3 or c['answer'] not in range(3)
                or not (stage/'photos'/f'{slug}.webp').is_file()
                or not (stage/'photos/small'/f'{slug}.webp').is_file()
                or not all(c[key].startswith('https://') for key in ['source','licence_url'])):
            raise ValueError(f'Check photo, answer and credit for {slug}')
        seen.add(slug)
        record = by_id[c['id']]
        c['location'] = ', '.join(filter(None,[record['place'],record['provinceLabel']]))
        c['credit'] = credit(c)
        c['more'] = '?'+urlencode({'query':c['search']})+'#explorer'
        question, name = e(c['question']), e(c['name'])
        tiles.append(f'<a href="./{slug}/">{photo(c,"../")}<span>{name}</span>{question}</a>')
        earlier = ""
        if slug == "halifax-clock":
            earlier = """<h2>Before the reconstruction</h2><p>Compare the three levels of the tower above with this view from the air in 1948. The camera angles differ, but the shape of the roof and the position of the clock faces are easy to follow.</p>
<figure><img src="../../photos/clock-1948.webp" alt="A 1948 view looking down on the clock tower, white base and hillside paths.">
<figcaption><a href="https://commons.wikimedia.org/wiki/File:Halifax_Town_Clock_from_above_1948.jpg">Nova Scotia Information Service, via Nova Scotia Archives</a> · Public domain · Web copy</figcaption></figure>"""
        body = f'''<a href="../">← All photo stories</a>
<article class="story"><p class="eyebrow">{e(c["location"])}</p><h1>{question}</h1>
<figure>{photo(c,"../../")}<figcaption>{c["credit"]} · Resized for this page. Open the credit for the original.</figcaption></figure>
<h2>{name}</h2><p>{e(c["story"])}</p>{earlier}
<p><a href="../../?place={c["id"]}">Read the full register entry in Forgotten Places</a> ·
<a href="https://www.historicplaces.ca/en/rep-reg/place-lieu.aspx?id={c["id"]}">Original designation</a></p>
<p><a href="../../{e(c["more"])}">{e(c["more_label"])}</a></p>
<p class="help">Parks Canada, Canadian Register of Historic Places · <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>. The archive describes a place at the time of recording. Check current conditions and access separately.</p></article>
<nav class="story-nav"><a class="button" href="../../?card={slug}#postcards">Play the photo quiz</a>
<a href="../{cards[(i+1)%len(cards)]["slug"]}/">Next story →</a></nav>'''
        path = 'postcards/'+slug+'/'
        (folder/slug).mkdir()
        (folder/slug/'index.html').write_text(page(path,question,c['story'],body,'../../',slug))
        routes.append(BASE+path)
    title = 'Canada in historic places'
    intro = 'Pick a photograph to read the story and open its Canadian Register entry.'
    body = f'<p class="eyebrow">Photo stories</p><h1>{title}</h1><p>{intro} <a href="../#postcards">Play the quiz</a></p><div class="tiles">{"".join(tiles)}</div>'
    credits = "".join(f'<li>{e(c["name"])} · {c["credit"]}</li>' for c in cards)
    body += f'<h2>Photo credits</h2><p>These copies use WebP. Small previews can crop the edges. Each photo keeps its own licence. Open the photographer’s link for the original and its full credits.</p><ul>{credits}</ul>'
    (folder/'index.html').write_text(page('postcards/',title,intro,body,'../'))
    payload = json.dumps(cards,ensure_ascii=False).replace('<',r'\u003c')
    block = f'''<section class="postcards" id="postcards" aria-label="Photo quiz">
<div class="wrap"><div class="quiz" hidden>
<figure><a id="full-photo" aria-label="Open the full photograph on Wikimedia Commons"></a>
<figcaption id="photo-credit"></figcaption></figure>
<div class="puzzle"><p class="eyebrow" id="progress"></p>
<h2 id="question" tabindex="-1"></h2>
<div id="choices" role="group" aria-labelledby="question"></div>
<div id="answer" tabindex="-1" hidden></div>
<div class="turn"><button id="reveal" type="button">Just tell me</button><button class="button" id="advance" type="button">Next photo →</button></div>
</div></div>
<div class="album-bar"><span id="score" role="status"></span><button type="button" id="again" hidden>Start over</button><a href="./postcards/">Browse all {len(cards)} stories and photo credits →</a></div>
<div id="film" aria-label="Choose a photograph" role="group"></div></div></section>
<script id="card-data" type="application/json">{payload}</script><script type="module" src="./postcards.js"></script>'''
    index.write_text(index.read_text().replace('<!-- POSTCARDS -->',block))
    return [BASE+'postcards/']+routes
