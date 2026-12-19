import test from 'node:test';import assert from 'node:assert/strict';import {parse} from '../lib/feed.mjs';import {authorize,valid,parseResult} from '../lib/analysis.mjs';
const s={name:'test',category:'World',hosts:['example.com'],excerpt:true};const now=Date.parse('2026-12-19T00:00:00Z');
test('valid RSS',()=>assert.equal(parse('<rss><channel><item><title>Headline</title><link>https://example.com/story</link><pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate><description>Source text</description></item></channel></rss>',s,now)[0].title,'Headline'));
test('reject DTD',()=>assert.throws(()=>parse('<!DOCTYPE foo>',s,now)));
test('foreign host rejected',()=>assert.equal(parse('<rss><channel><item><title>Headline</title><link>https://evil.com/story</link><pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>',s,now).length,0));
test('bounded input',()=>assert.equal(valid({title:'a',evidence:'x'.repeat(100)}),false));
test('auth',()=>{assert.equal(authorize('wrong','secret'),false);assert.equal(authorize('secret','secret'),true)});
test('exact evidence and no evidence',()=>{let r=parseResult(JSON.stringify({summary:'s',tone:'neutral',claims:[{claim:'a',quote:'source exact'},{claim:'b',quote:'wrong quote'}]}),'source exact text');assert.deepEqual(r.claims.map(c=>c.quoteFound),[true,false])});
test('bad model schema',()=>assert.throws(()=>parseResult('{}','x')));
import {safeNasaImage} from '../lib/story-media.mjs';
const nasa={name:'NASA',category:'Technology',hosts:['www.nasa.gov','nasa.gov'],excerpt:false};
const wrap=(title,link,html)=>`<rss><channel><item><title>${title}</title><link>${link}</link><pubDate>Fri, 18 Dec 2026 12:00:00 GMT</pubDate><content:encoded><![CDATA[${html}]]></content:encoded></item></channel></rss>`;
const nasaFigure=(image,credit,caption='Test quantum communications links during the flight')=>`<figure><img width="2048" height="1365" src="${image}" alt="Aircraft used during quantum communications testing"></figure><figcaption class="hds-caption"><div class="hds-caption-text p-sm">${caption}</div><div class="hds-credits">${credit}</div></figcaption>`;
test('official story lead transmits related image, source credit and no article body',()=>{
 const [story]=parse(wrap('NASA Takes Quantum Communications to Skies','https://www.nasa.gov/aeronautics/quantum-communications-first/',nasaFigure('https://www.nasa.gov/wp-content/uploads/2026/12/aircraft.jpg?w=2048','NASA/Jef Janis')),nasa,now);
 assert.deepEqual(story.image,{src:'https://www.nasa.gov/wp-content/uploads/2026/12/aircraft.jpg',alt:'Aircraft used during quantum communications testing',credit:'NASA/Jef Janis'});
 assert.equal(story.excerpt,'');
});
test('reviewed tilt-wing assets are tied to the exact story URL',()=>{
 const title='Tilt-Wing Test Rig Test 1 (TWTR1) Performance Data';
 const [story]=parse(wrap(title,'https://www.nasa.gov/directorates/armd/aavp/armd-aavp-rvlt/tilt-wing-test-rig-test-1-twtr1-performance-data/',''),nasa,now);
 assert.match(story.image.src,/twtr-tunnel-blueback.jpg$/);
 assert.equal(parse(wrap(title,'https://www.nasa.gov/different-story/',''),nasa,now)[0].image,undefined);
});
test('outside credits, shared brand graphics and unrelated photos stay text-only',()=>{
 const url='https://www.nasa.gov/wp-content/uploads/2026/12/aircraft.jpg';
 const story='https://www.nasa.gov/latest/test-article/';
 const title='Cryogenic Propellant Technology';
 const html=[[url,'Rocket Lab','Demonstration of cryogenic propellant technology'],[url,'NASA','A generic airport scene'],['https://www.nasa.gov/wp-content/uploads/2026/12/nasa-logo.jpg','NASA','Demonstration of cryogenic propellant technology'],[url,'NASA/Johns Hopkins APL/Ed Whitman','Demonstration of cryogenic propellant technology']];
 for(const figs of html)assert.equal(parse(wrap(title,story,nasaFigure(...figs)),nasa,now)[0].image,undefined);
 assert.equal(parse(wrap(title,story,'<figure></figure>'+nasaFigure(url,'NASA','Demonstration of cryogenic propellant technology')),nasa,now)[0].image,undefined);
});
test('media only accepts normal raster images from NASA upload paths',()=>{
 const path='/wp-content/uploads/2026/12/aircraft';
 for(const url of [`http://www.nasa.gov${path}.jpg`,`https://user@www.nasa.gov${path}.jpg`,`https://www.nasa.gov:444${path}.jpg`,`https://www.nasa.gov.evil.tv${path}.jpg`,`https://www.nasa.gov${path}.svg`,'https://www.nasa.gov/redirect?image=x.jpg']) assert.equal(safeNasaImage(url),null);
});
