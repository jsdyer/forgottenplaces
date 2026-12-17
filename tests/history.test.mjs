import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {matches,relevance} from '../web/local-history/history.mjs';
const montreal={name:'City plaque',city:'Montréal',province:'Quebec',kind:'Historical plaque',address:'Main Street'};
test('community searches ignore accents and match every word',()=>{
 assert.equal(matches(montreal,'montreal quebec',''),true);
 assert.equal(matches(montreal,'montreal toronto',''),false);
});
test('source and explicit community filters remain separate',()=>{
 assert.equal(matches(montreal,'','Military memorial'),false);
 assert.equal(matches(montreal,'','Historical plaque',{city:'Montreal',province:'Québec'}),true);
 assert.equal(matches(montreal,'','Historical plaque',{city:'Toronto',province:'Ontario'}),false);
});
test('community match is ranked ahead of a passing mention elsewhere',()=>{
 const local={city:'Halifax',name:'Memorial'};
 const mention={city:'Antigonish',name:'Cenotaph',description:'transported via Halifax'};
 assert.ok(relevance(local,'Halifax')<relevance(mention,'Halifax'));
});
import {placeLinks,sharedArea} from '../web/place-links.mjs';
test('match the public site ID and province, never a private query or address',()=>{
 const site={id:'7614',province:'BC',place:'Langley',address:'123 Main Street'};
 const pin={id:'7614',point:[-122.573067,49.168833]};
 const items=placeLinks(site,pin);
 assert.equal(items[0][1],'/namesforget/#group=bc&near=49.168833,-122.573067&km=10');
 assert.equal(items[1][1],'/bcplacenames/#near=49.168833,-122.573067&km=10');
 for(const p of [null,{...pin,id:'123'},{...pin,point:[49,-122]}]){
   assert.deepEqual(placeLinks(site,p).map(r=>r[1]),['/namesforget/#q=%22Langley%22&group=bc']);
 }
 assert.deepEqual(placeLinks({...site,place:'123 Street'},null),[]);
 assert.deepEqual(placeLinks({...site,province:'ZZ'},pin),[]);
});
test('no silent default for broken nearby links',()=>{
 assert.deepEqual(sharedArea(new URLSearchParams('nearLat=49&nearLon=-122&nearKm=25')),{lat:49,lon:-122,km:25});
 for (const bad of ['nearLat=49','nearLat=49&nearLon=&nearKm=25','nearLat=50&nearLon=-110&nearKm=24&nearKm=7','nearLat=-122&nearLon=49&nearKm=25'])assert.throws(()=>sharedArea(new URLSearchParams(bad)));
});
