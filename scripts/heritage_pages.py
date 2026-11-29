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
    return f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · Forgotten Places</title><meta name="description" content="{escape(description,quote=True)}"><link rel="canonical" href="{canonical}"><link rel="stylesheet" href="{prefix}local-history/history.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="forgottenplaces"><header><a href="https://coolcode.ca/">CoolCode.ca</a><a href="{prefix}">Forgotten Places</a><a href="{prefix}local-history/">Memorials and plaques</a></header><main>{body}</main></body></html>'''

def card(record):
    name=escape(record['name']);kind=escape(record['kind']);location=', '.join(escape(x) for x in [record.get('city'),record.get('province')] if x)
    detail=' · '.join(escape(x) for x in [record.get('address'),record.get('type'),record.get('erected')] if x)
    description=record.get('description','')
    if len(description)>340:description=description[:337].rsplit(' ',1)[0]+'…'
    source=escape(record['source_url'],quote=True)
    return f'<article><h3>{name}</h3><p>{kind} · {location}</p>'+ (f'<p>{detail}</p>' if detail else '') + (f'<p>{escape(description)}</p>' if description else '')+f'<p><a href="{source}">Open source record</a></p></article>'

def sources(retrieved):
    return f'''<p>Snapshot retrieved {escape(retrieved)}. Military memorial information is from <a href="https://open.canada.ca/data/en/dataset/f62a5118-5f75-4166-9fd9-fff99b3f177c">Veterans Affairs Canada’s National Inventory of Canadian Military Memorials</a>, under the <a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>. Plaque data is the November 15, 2026 snapshot from <a href="https://openplaques.org/">Open Plaques and its contributors</a>, under the <a href="https://opendatacommons.org/licenses/pddl/1-0/">Public Domain Dedication and License 1.0</a>. Plaque inscription fields and photographs are not included in this adapted dataset.</p><p>The inventories are incomplete, independently maintained and may contain errors or overlapping records. Inclusion does not establish public access, ownership or present condition. Consult the source before visiting.</p>'''

def build_heritage(root,stage):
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
    groups=defaultdict(list)
    for r in records:
        if r.get('city') and r.get('province'):groups[(normalize_place(r['province']),normalize_place(r['city']))].append(r)
    directory=Path(stage)/'local-history';directory.mkdir(exist_ok=True);(directory/script_name).write_bytes(script_bytes);communities=directory/'communities';communities.mkdir(exist_ok=True)
    routes=[];menu=[]
    for (province_key,city_key),items in sorted(groups.items()):
        if len(items)<3:continue
        province,city=Counter((r['province'],r['city']) for r in items).most_common(1)[0][0]
        key=(province_key+'|'+city_key).encode();route=slug(city)+'-'+slug(province)+'-'+hashlib.sha1(key).hexdigest()[:6]
        folder=communities/route;folder.mkdir();url=BASE+'local-history/communities/'+route+'/'
        kinds=Counter(x['kind'] for x in items)
        memorials=sorted((r for r in items if r['kind']=='Military memorial'),key=lambda r:(not bool(r.get('description')),r['name']))
        plaques=sorted((r for r in items if r['kind']=='Historical plaque'),key=lambda r:r['name'])
        examples=[]
        while (memorials or plaques) and len(examples)<14:
            if memorials:examples.append(memorials.pop(0))
            if plaques and len(examples)<14:examples.append(plaques.pop(0))
        title=f'Memorials and historical plaques in {city}, {province}'
        description=f'Explore {len(items)} recorded military memorials and historical plaques in {city}, {province}, from Veterans Affairs Canada and Open Plaques.'
        query=escape(urlencode({'city':city,'province':province}),quote=True)
        body=f'<p class="eyebrow">Community history · {escape(province)}</p><h1>{escape(title)}</h1><p>{len(items)} source records: {kinds["Military memorial"]} military memorials and {kinds["Historical plaque"]} historical plaques. Records are counted separately and may overlap.</p><p><a href="../../?{query}">Search all records for this community</a> · <a href="https://coolcode.ca/publicartatlas/">Explore public art</a> · <a href="https://coolcode.ca/field-notes/">CoolCode field notes</a></p><h2>Selected records</h2>'+''.join(card(r) for r in examples)+'<h2>Sources and limits</h2>'+sources(retrieved)
        (folder/'index.html').write_text(page(title,description,body,url,'../../../'),encoding='utf-8')
        routes.append(url);menu.append((len(items),city,province,route))
    sample=[r for r in records if r.get('city','').casefold()=='halifax' and r.get('province','').casefold()=='nova scotia'][:4]
    browse=''.join(f'<li><a href="./communities/{route}/">{escape(city)}, {escape(province)}</a> · {count} records</li>' for count,city,province,route in sorted(menu,reverse=True)[:30])
    title='Canadian military memorials and historical plaques'
    desc='Search military memorials and community-curated historical plaques in Canada by name, community or province.'
    body=f'''<p class="eyebrow">Canadian community history</p><h1>{title}</h1><p>Search {counts['Military memorial']:,} military memorials and {counts['Historical plaque']:,} Canadian historical plaques from two separate source collections.</p><form id="history-form" data-source="../heritage-data/{snapshot_name}"><label for="history-query">Community, memorial or plaque name</label><input id="history-query" type="search" value="Halifax" placeholder="Try Halifax or Vancouver"><label for="history-kind">Collection</label><select id="history-kind"><option value="">Both collections</option><option>Military memorial</option><option>Historical plaque</option></select><button>Search</button></form><p>Searching the downloaded directory happens in your browser. Text matches may include mentions of a place as well as records located there; the closest community matches appear first.</p><p id="community-filter" hidden>Location filter: <strong id="community-name"></strong> <button id="clear-community" type="button">Clear location filter</button></p><p id="history-status" role="status">Showing saved Halifax examples; the searchable directory loads when the page opens.</p><div id="history-results">{''.join(card(r) for r in sample)}</div><button id="history-more" type="button" hidden>Show more results</button><h2>Explore communities</h2><p>Browse communities with several source records, or search anywhere above.</p><ul class="communities">{browse}</ul><h2>Sources and limits</h2>{sources(retrieved)}<p><a href="../heritage-data/{snapshot_name}">Download the adapted directory data</a> · <a href="https://coolcode.ca/publicartatlas/">Public Art Atlas</a> · <a href="https://coolcode.ca/halifaxtimelens/">Halifax Time Lens</a> · <a href="https://coolcode.ca/field-notes/">Field notes</a></p><script type="module" src="./{script_name}"></script>'''
    (directory/'index.html').write_text(page(title,desc,body,BASE+'local-history/','../'),encoding='utf-8')
    sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in [BASE,BASE+'local-history/']+routes:ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=url
    ET.ElementTree(sitemap).write(Path(stage)/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print('Built local history directory and',len(routes),'community summaries')
