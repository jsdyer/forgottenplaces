#!/usr/bin/env python3
"""Refresh the attributed Canadian memorial and Open Plaques search snapshot."""
import argparse,csv,datetime,hashlib,html,json,re,sys,tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
MEMORIALS='https://ftp.maps.canada.ca/pub/vac_acc/Military-history_Histoire-militaire/Military-Memorials_Monuments-Militaires/military_memorials_data.xlsx'
PLAQUES='https://openplaques.s3.eu-west-2.amazonaws.com/open-plaques-all-2026-11-15.csv'
VAC='https://www.veterans.gc.ca/en/remembrance/memorials/canada'
PROVINCES={'AB':'Alberta','BC':'British Columbia','MB':'Manitoba','NB':'New Brunswick','NL':'Newfoundland and Labrador','NS':'Nova Scotia','NT':'Northwest Territories','NU':'Nunavut','ON':'Ontario','PE':'Prince Edward Island','QC':'Quebec','SK':'Saskatchewan','YT':'Yukon'}

class Text(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
    def handle_data(self,data):self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        if tag in ('br','p','li','div'):self.parts.append(' ')
    def handle_endtag(self,tag):
        if tag in ('p','li','div'):self.parts.append(' ')

def clean(value, limit=1800):
    if value is None:return ''
    parser=Text();parser.feed(re.sub(r'_x000[0-9a-fA-F]_', ' ', str(value))); text=' '.join(''.join(parser.parts).split())
    text=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', '[contact omitted]',text)
    return text[:limit].strip()+('…' if len(text)>limit else '')

def source_date(value):
    return value.date().isoformat() if isinstance(value,datetime.datetime) else ''

def download(url,path):
    request=Request(url,headers={'User-Agent':'CoolCode ForgottenPlaces heritage data importer'})
    with urlopen(request,timeout=120) as response,path.open('wb') as out:
        while block:=response.read(1024*1024):out.write(block)

def read_memorials(path):
    workbook=load_workbook(path,read_only=True,data_only=True)
    rows=workbook.active.iter_rows(values_only=True);headers=next(rows);result=[];seen=set()
    for values in rows:
        row=dict(zip(headers,values))
        if row.get('publish') is not True:continue
        ident=clean(row.get('memorial_no'),80)
        if not ident or ident in seen:continue
        seen.add(ident)
        result.append({'id':'memorial-'+ident,'kind':'Military memorial','name':clean(row.get('name_e')) or 'Unnamed memorial',
            'city':clean(row.get('municipality')),'province':clean(row.get('province_e')),'address':clean(row.get('address_e')),
            'type':clean(row.get('type_e')),'description':clean(row.get('background_e')),'updated':source_date(row.get('updated_on')),
            'source_url':VAC+'?'+urlencode({'field_memorial_number':ident})})
    workbook.close()
    if len(result)<5000:raise ValueError(f'Too few published memorials: {len(result)}')
    return result

def read_plaques(path):
    result=[];seen=set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if row.get('country','').strip().casefold()!='canada':continue
            ident=row.get('id','').strip()
            if not ident.isdigit() or ident in seen:continue
            seen.add(ident);area=clean(row.get('area'));parts=area.rsplit(',',1)
            city=parts[0].strip() if len(parts)>1 else area
            region=parts[1].strip() if len(parts)>1 else ''
            province=PROVINCES.get(region.upper(),region)
            try:organizations=', '.join(str(x) for x in json.loads(row.get('organisations') or '[]'))
            except (TypeError,ValueError):organizations=''
            result.append({'id':'plaque-'+ident,'kind':'Historical plaque','name':clean(row.get('title')) or 'Historical plaque',
                'city':city,'province':province,'address':clean(row.get('address')),'type':clean(row.get('colour')),
                'organization':clean(organizations),'erected':clean(row.get('erected'),40),'description':'',
                'source_url':'https://openplaques.org/plaques/'+ident})
    if len(result)<400:raise ValueError(f'Too few Canadian plaques: {len(result)}')
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--memorials',type=Path);parser.add_argument('--plaques',type=Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='coolcode-heritage-') as tmp:
        memorials=args.memorials or Path(tmp)/'memorials.xlsx';plaques=args.plaques or Path(tmp)/'plaques.csv'
        if not args.memorials:download(MEMORIALS,memorials)
        if not args.plaques:download(PLAQUES,plaques)
        records=read_memorials(memorials)+read_plaques(plaques)
        result={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'sources':{
            'memorials':{'title':'National Inventory of Canadian Military Memorials, Veterans Affairs Canada','catalogue':'https://open.canada.ca/data/en/dataset/f62a5118-5f75-4166-9fd9-fff99b3f177c','license':'Open Government Licence – Canada','sha256':hashlib.sha256(memorials.read_bytes()).hexdigest()},
            'plaques':{'title':'Open Plaques Canadian records','snapshot_url':PLAQUES,'license':'Public Domain Dedication and License 1.0','sha256':hashlib.sha256(plaques.read_bytes()).hexdigest()}},'records':records}
        out=ROOT/'web/heritage-data/local-history.json';out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
        print('Saved',len(records),'records to',out)

if __name__=='__main__':main()
