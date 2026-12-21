"""Publish a searchable memorial/plaque directory and substantive community summaries."""
from collections import Counter,defaultdict
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import hashlib,json,re,unicodedata,xml.etree.ElementTree as ET

BASE='https://coolcode.ca/forgottenplaces/'

def normalize_place(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value) if not unicodedata.combining(c)).casefold().split())

def slug(value):
    ascii_name=unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',ascii_name).strip('-') or 'community'

def page(title,description,body,canonical,prefix):
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Forgotten Places</title><meta name="description" content="{escape(description,quote=True)}"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description,quote=True)}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="article"><link rel="canonical" href="{canonical}"><link rel="stylesheet" href="{prefix}local-history/history.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script><meta name="theme-color" content="#343727"><link rel="icon" type="image/svg+xml" href="{prefix}ruin.svg"><link rel="stylesheet" href="{prefix}identity.css"></head><body class="history" data-tool-id="forgottenplaces"><header class="masthead"><nav aria-label="Site"><a class="seal" href="{prefix}"><img src="{prefix}ruin.svg" width="44" height="44" alt="">Forgotten Places</a><a href="{prefix}local-history/">Memorials and plaques</a><a href="https://coolcode.ca/">CoolCode.ca</a></nav></header><main>{body}</main></body></html>'''

def card(record, anchored=False):
    name=escape(record['name']);kind=escape(record['kind']);location=', '.join(escape(x) for x in [record.get('city'),record.get('province')] if x)
    detail=' · '.join(escape(x) for x in [record.get('address'),record.get('type'),record.get('erected')] if x)
    description=record.get('description','')
    excerpt = ''
    if len(description)>340:
        preview = description[:337].rsplit(' ',1)[0]
        excerpt = f'<p>{escape(preview)}…</p><details><summary>Read the saved excerpt</summary><p>{escape(description)}</p></details>'
    elif description:
        excerpt = f'<p>{escape(description)}</p>'
    source=escape(record['source_url'],quote=True)
    identity=escape(record['id'],quote=True)
    actions=[f'<a href="{source}">Open source record</a>']
    if anchored:
        actions.append(f'<a href="#{identity}">Link to this record</a>')
    if record.get('address') and record.get('city') and record.get('province'):
        query=', '.join([record['address'],record['city'],record['province'],'Canada'])
        url='https://www.openstreetmap.org/search?'+urlencode({'query':query})
        actions.append(f'<a href="{escape(url,quote=True)}" referrerpolicy="no-referrer">Search address on OpenStreetMap</a>')
    return (f'<article id="{identity}"><h3>{name}</h3><p>{kind} · {location}</p>'
            + (f'<p>{detail}</p>' if detail else '') + excerpt
            + '<p class="record-links">'+' '.join(actions)+'</p></article>')


def sources(retrieved):
    return f'''<p>Snapshot retrieved {escape(retrieved)}. Military memorial information is from <a href="https://open.canada.ca/data/en/dataset/f62a5118-5f75-4166-9fd9-fff99b3f177c">Veterans Affairs Canada’s National Inventory of Canadian Military Memorials</a>, under the <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>. Plaque data is the November 15, 2026 snapshot from <a href="https://openplaques.org/">Open Plaques and its contributors</a>, under the <a href="https://opendatacommons.org/licenses/pddl/1-0/">Public Domain Dedication and License 1.0</a>. Plaque inscription fields and photographs are not included in this adapted dataset.</p><p>The inventories are incomplete, independently maintained and may contain errors or overlapping records. Inclusion does not establish public access, ownership or present condition. Consult the source before visiting.</p>'''

def community_index(regions):
    """Every published summary has a static link, including the smaller communities."""
    blocks = []
    for region in regions.values():
        province = escape(region[0][0])
        links = ''.join(
            f'<li id="community-{route}"><a href="./communities/{route}/">{escape(city)}</a> · {len(items):,} records</li>'
            for _, city, route, items in region
        )
        blocks.append(f'<details data-province="{province}"><summary>{province} ({len(region)})</summary>'
                      f'<ul class="communities">{links}</ul></details>')
    total = sum(len(region) for region in regions.values())
    return (f'<details id="communities"><summary>Browse {total:,} communities by province or territory</summary>'
            '<p>These communities have at least three records. Use the search above to find smaller collections.</p>'
            + ''.join(blocks) + '</details>')


def community_nav(region, index):
    province, _, route, _ = region[index]
    links = [f'<a href="../../#community-{route}">{escape(province)} community index</a>']
    for direction, other in [('Previous', index - 1), ('Next', index + 1)]:
        if 0 <= other < len(region):
            _, city, destination, _ = region[other]
            links.append(f'<a href="../{destination}/">{direction} · {escape(city)}</a>')
    return '<nav class="community-nav" aria-label="Communities in alphabetical order">' + ''.join(links) + '</nav>'


def build_heritage(root,stage,extra_routes=()):
    snapshot_bytes=(Path(root)/'web/heritage-data/local-history.json').read_bytes()
    snapshot=json.loads(snapshot_bytes)
    snapshot_name='local-history-'+hashlib.sha256(snapshot_bytes).hexdigest()[:12]+'.json'
    data_folder=Path(stage)/'heritage-data';data_folder.mkdir(exist_ok=True)
    (data_folder/snapshot_name).write_bytes(snapshot_bytes)
    old_snapshot=data_folder/'local-history.json'
    if old_snapshot.exists():old_snapshot.unlink()
    script_bytes=(Path(root)/'web/local-history/history.mjs').read_bytes()
    script_name='history-'+hashlib.sha256(script_bytes).hexdigest()[:12]+'.mjs'
    records=snapshot['records'];retrieved=snapshot['retrieved_utc'];counts=Counter(r['kind'] for r in records)
    if counts['Military memorial']<5000 or counts['Historical plaque']<400:raise ValueError('Local-history snapshot is incomplete')
    ids=[record['id'] for record in records]
    if len(set(ids)) != len(ids) or any(not re.fullmatch(r'[A-Za-z0-9.-]+', key) for key in ids):
        raise ValueError('Check unique record anchors')
    groups=defaultdict(list)
    for r in records:
        if r.get('city') and r.get('province'):groups[(normalize_place(r['province']),normalize_place(r['city']))].append(r)
    directory=Path(stage)/'local-history';directory.mkdir(exist_ok=True);(directory/script_name).write_bytes(script_bytes);communities=directory/'communities';communities.mkdir(exist_ok=True)
    routes=[]
    regions=defaultdict(list)
    for (province_key,city_key),items in sorted(groups.items()):
        if len(items)<3:continue
        province,city=Counter((r['province'],r['city']) for r in items).most_common(1)[0][0]
        key=(province_key+'|'+city_key).encode();route=slug(city)+'-'+slug(province)+'-'+hashlib.sha1(key).hexdigest()[:6]
        regions[province_key].append((province, city, route, items))
    for region in regions.values():
        for index, (province, city, route, items) in enumerate(region):
            folder=communities/route;folder.mkdir();url=BASE+'local-history/communities/'+route+'/'
            kinds=Counter(x['kind'] for x in items)
            ordered=sorted(items,key=lambda r:(normalize_place(r['name']),r['id']))
            subject=('Military memorials and historical plaques' if len(kinds)>1 else
                     'Military memorials' if kinds['Military memorial'] else 'Historical plaques')
            title=f'{subject} in {city}, {province}'
            description=f'Browse {len(items)} records for {city}, {province}. Find {subject.lower()}, read saved details and follow each entry to its source.'
            query=escape(urlencode({'city':city,'province':province}),quote=True)
            names=''.join(f'<li><a href="#{r["id"]}">{escape(r["name"])}</a></li>' for r in ordered)
            body=(f'<p class="eyebrow">Community history · {escape(province)}</p><h1>{escape(title)}</h1>'
                  f'<p>{kinds["Military memorial"]} military memorial records · {kinds["Historical plaque"]} historical plaque records. '
                  'These counts cover the saved inventories. Records can overlap.</p>'
                  f'<p><a href="../../?{query}">Search records in this community</a> · <a href="#sources">Sources and dates</a></p>'
                  '<p>Where a listing includes an address, you can send that public address to OpenStreetMap for a search. '
                  'Results can be approximate or missing. Check the source before visiting.</p>'
                  + community_nav(region, index)
                  + f'<details id="names"><summary>Jump to a record by name ({len(ordered)})</summary><ul class="communities">{names}</ul></details>'
                  '<h2>Community records</h2>'+''.join(card(r,True) for r in ordered)
                  +'<p><a href="#names">Back to the name index</a> · <a href="https://coolcode.ca/publicartatlas/">Explore public art</a> · <a href="https://coolcode.ca/field-notes/">CoolCode field notes</a></p>'
                  +'<h2 id="sources">Sources and limits</h2>'+sources(retrieved))
            (folder/'index.html').write_text(page(title,description,body,url,'../../../'),encoding='utf-8')
            routes.append(url)
    sample=[r for r in records if r.get('city','').casefold()=='halifax' and r.get('province','').casefold()=='nova scotia'][:4]
    browse=community_index(regions)
    title='Canadian military memorials and historical plaques'
    desc='Search military memorials and community-curated historical plaques in Canada by name, community or province.'
    body=f'''<p class="eyebrow">Canadian community history</p><h1>{title}</h1><p>Search {counts['Military memorial']:,} military memorials and {counts['Historical plaque']:,} Canadian historical plaques from two separate source collections.</p><form id="history-form" data-source="../heritage-data/{snapshot_name}"><label for="history-query">Community, memorial or plaque name</label><input id="history-query" type="search" value="Halifax" placeholder="Try Halifax or Vancouver"><label for="history-kind">Collection</label><select id="history-kind"><option value="">Both collections</option><option>Military memorial</option><option>Historical plaque</option></select><button>Search</button></form>{browse}<p>Searching the downloaded directory happens in your browser. Optional map links send the listed address to OpenStreetMap for a search. Check any match against the source. Text matches may include mentions of a place as well as records located there; the closest community matches appear first.</p><p id="community-filter" hidden>Location filter: <strong id="community-name"></strong> <button id="clear-community" type="button">Clear location filter</button></p><p id="history-status" role="status">Showing saved Halifax examples; the searchable directory loads when the page opens.</p><div id="history-results">{''.join(card(r) for r in sample)}</div><button id="history-more" type="button" hidden>Show more results</button><h2>Sources and limits</h2>{sources(retrieved)}<p><a href="../heritage-data/{snapshot_name}">Download the adapted directory data</a> · <a href="https://coolcode.ca/publicartatlas/">Public Art Atlas</a> · <a href="https://coolcode.ca/halifaxtimelens/">Halifax Time Lens</a> · <a href="https://coolcode.ca/field-notes/">Field notes</a></p><script type="module" src="./{script_name}"></script>'''
    (directory/'index.html').write_text(page(title,desc,body,BASE+'local-history/','../'),encoding='utf-8')
    sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in [BASE,BASE+'local-history/']+routes+list(extra_routes):ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=url
    ET.ElementTree(sitemap).write(Path(stage)/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print('Built local history directory and',len(routes),'community summaries')
