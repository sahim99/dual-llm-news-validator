import test from 'node:test';import assert from 'node:assert/strict';import {parse} from '../lib/feed.mjs';import {authorize,valid,parseResult} from '../lib/analysis.mjs';
const s={name:'test',category:'World',hosts:['example.com'],excerpt:true};const now=Date.parse('2026-12-19T00:00:00Z');
test('valid RSS',()=>assert.equal(parse('<rss><channel><item><title>Headline</title><link>https://example.com/story</link><pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate><description>Source text</description></item></channel></rss>',s,now)[0].title,'Headline'));
test('reject DTD',()=>assert.throws(()=>parse('<!DOCTYPE foo>',s,now)));
test('foreign host rejected',()=>assert.equal(parse('<rss><channel><item><title>Headline</title><link>https://evil.com/story</link><pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>',s,now).length,0));
test('bounded input',()=>assert.equal(valid({title:'a',evidence:'x'.repeat(100)}),false));
test('auth',()=>{assert.equal(authorize('wrong','secret'),false);assert.equal(authorize('secret','secret'),true)});
test('exact evidence and no evidence',()=>{let r=parseResult(JSON.stringify({summary:'s',tone:'neutral',claims:[{claim:'a',quote:'source exact'},{claim:'b',quote:'wrong quote'}]}),'source exact text');assert.deepEqual(r.claims.map(c=>c.quoteFound),[true,false])});
test('bad model schema',()=>assert.throws(()=>parseResult('{}','x')));
