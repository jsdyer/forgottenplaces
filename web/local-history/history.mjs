export const normalize = text => String(text || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('en-CA');
export function matches(record,query,kind,location=null) {
  const text=normalize([record.name,record.city,record.province,record.address,record.type,record.description,record.organization,record.erected].filter(Boolean).join(' '));
  const inLocation=!location || (normalize(record.city)===normalize(location.city) && normalize(record.province)===normalize(location.province));
  return inLocation && (!kind || record.kind===kind) && normalize(query).trim().split(/\s+/).filter(Boolean).every(word=>text.includes(word));
}
export function relevance(record,query) {
  const q=normalize(query).trim();if(!q)return 0;
  const city=normalize(record.city),name=normalize(record.name);
  if(city===q)return 0;
  if(name.includes(q))return 1;
  if(city.includes(q))return 2;
  return 3;
}
if(typeof document!=='undefined'){
  const form=document.querySelector('#history-form'),query=document.querySelector('#history-query'),kind=document.querySelector('#history-kind'),status=document.querySelector('#history-status'),results=document.querySelector('#history-results'),more=document.querySelector('#history-more');
  const filter=document.querySelector('#community-filter'),filterName=document.querySelector('#community-name'),clearFilter=document.querySelector('#clear-community');
  const params=new URLSearchParams(location.search);let place=params.get('city')&&params.get('province')?{city:params.get('city'),province:params.get('province')}:null;
  const requested=params.get('q');if(requested!==null)query.value=requested;else if(place)query.value='';
  if(place){filter.hidden=false;filterName.textContent=`${place.city}, ${place.province}`;}
  // Resolve the actual generated link instead of recreating the server's slug.
  const key=(city,province)=>JSON.stringify([province,city].map(value=>normalize(value).trim().replace(/\s+/g,' ')));
  const communities=new Map();
  for(const region of document.querySelectorAll('#communities [data-province]')){
    for(const a of region.querySelectorAll('li a')){
      communities.set(key(a.textContent,region.dataset.province),a.href);
    }
  }
  let limit=25;
  const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
  const render=(records,reset=true)=>{
    if(reset)limit=25;
    const found=records.filter(r=>matches(r,query.value,kind.value,place)).sort((a,b)=>relevance(a,query.value)-relevance(b,query.value)||a.name.localeCompare(b.name,'en-CA'));
    results.replaceChildren();
    status.textContent=`${found.length.toLocaleString('en-CA')} matching records${found.length>limit?`; showing ${limit}.`:'.'}`;
    more.hidden=found.length<=limit;
    for(const r of found.slice(0,limit)){
      const article=el('article','');article.append(el('h3',r.name));article.append(el('p',[r.kind,r.city,r.province].filter(Boolean).join(' · ')));
      const detail=[r.address,r.type,r.erected,r.organization].filter(Boolean).join(' · ');if(detail)article.append(el('p',detail));
      if(r.description){const summary=r.description.length>340?r.description.slice(0,337).replace(/\s+\S*$/,'')+'…':r.description;article.append(el('p',summary));}
      const a=el('a','Open source record');a.href=r.source_url;const links=el('p','');links.className='record-links';links.append(a);
      const community=communities.get(key(r.city,r.province));
      if(community){
        const local=el('a','View in '+r.city+' records');
        local.href=community+'#'+encodeURIComponent(r.id);
        links.append(local);
      }
      if(r.address && r.city && r.province){
        const map=el('a','Search address on OpenStreetMap');
        map.href='https://www.openstreetmap.org/search?'+new URLSearchParams({query:[r.address,r.city,r.province,'Canada'].join(', ')});
        map.referrerPolicy='no-referrer';links.append(map);
      }
      article.append(links);results.append(article);
    }
  };
  fetch(form.dataset.source).then(response=>{if(!response.ok)throw Error('directory unavailable');return response.json()}).then(data=>{
    form.addEventListener('submit',event=>{event.preventDefault();render(data.records)});
    kind.addEventListener('change',()=>render(data.records));
    clearFilter.addEventListener('click',()=>{place=null;filter.hidden=true;render(data.records)});
    more.addEventListener('click',()=>{limit+=25;render(data.records,false)});
    render(data.records);
  }).catch(()=>{status.textContent='The directory could not be loaded. The saved examples and source links remain available below.'});
}
