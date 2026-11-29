export const normalize = text => String(text || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('en-CA');
export function matches(record,query,kind) {
  const text=normalize([record.name,record.city,record.province,record.address,record.type,record.description,record.organization,record.erected].filter(Boolean).join(' '));
  return (!kind || record.kind===kind) && normalize(query).trim().split(/\s+/).filter(Boolean).every(word=>text.includes(word));
}
if(typeof document!=='undefined'){
  const form=document.querySelector('#history-form'),query=document.querySelector('#history-query'),kind=document.querySelector('#history-kind'),status=document.querySelector('#history-status'),results=document.querySelector('#history-results');
  const requested=new URLSearchParams(location.search).get('q');if(requested!==null)query.value=requested;
  const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
  const render=records=>{
    const found=records.filter(r=>matches(r,query.value,kind.value));results.replaceChildren();
    status.textContent=`${found.length.toLocaleString('en-CA')} matching records${found.length>100?'; showing the first 100. Refine your search.':'.'}`;
    for(const r of found.slice(0,100)){
      const article=el('article','');article.append(el('h3',r.name));article.append(el('p',[r.kind,r.city,r.province].filter(Boolean).join(' · ')));
      const detail=[r.address,r.type,r.erected,r.organization].filter(Boolean).join(' · ');if(detail)article.append(el('p',detail));
      if(r.description)article.append(el('p',r.description));
      const a=el('a','Open source record');a.href=r.source_url;article.append(a);results.append(article);
    }
  };
  fetch('../heritage-data/local-history.json').then(response=>{if(!response.ok)throw Error('directory unavailable');return response.json()}).then(data=>{
    form.addEventListener('submit',event=>{event.preventDefault();render(data.records)});
    kind.addEventListener('change',()=>render(data.records));render(data.records);
  }).catch(()=>{status.textContent='The directory could not be loaded. The saved examples and source links remain available below.'});
}
