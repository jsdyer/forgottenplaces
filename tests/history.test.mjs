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
