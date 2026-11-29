import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {matches} from '../web/local-history/history.mjs';
const montreal={name:'City plaque',city:'Montréal',province:'Quebec',kind:'Historical plaque',address:'Main Street'};
test('community searches ignore accents and match every word',()=>{
 assert.equal(matches(montreal,'montreal quebec',''),true);
 assert.equal(matches(montreal,'montreal toronto',''),false);
});
test('source filters remain separate',()=>{
 assert.equal(matches(montreal,'','Military memorial'),false);
 assert.equal(matches(montreal,'','Historical plaque'),true);
});
