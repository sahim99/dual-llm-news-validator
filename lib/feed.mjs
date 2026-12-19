import {XMLParser} from 'fast-xml-parser';
import {createHash} from 'node:crypto';
import {storyMedia} from './story-media.mjs';
export const sources = [
 {name:'PIB India',category:'India',url:'https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1',hosts:['pib.gov.in','www.pib.gov.in'],excerpt:false},
 {name:'GOV.UK',category:'World',url:'https://www.gov.uk/search/news-and-communications.atom',hosts:['www.gov.uk','gov.uk'],excerpt:true},
 {name:'Federal Reserve',category:'Business',url:'https://www.federalreserve.gov/feeds/press_all.xml',hosts:['www.federalreserve.gov','federalreserve.gov'],excerpt:true},
 {name:'USGS',category:'Science',url:'https://www.usgs.gov/news/national-news-release/feed',hosts:['www.usgs.gov','usgs.gov'],excerpt:false},
 {name:'NASA',category:'Technology',url:'https://www.nasa.gov/news-release/feed/',hosts:['www.nasa.gov','nasa.gov'],excerpt:false}
];
const str=v=>typeof v==='string'?v:typeof v==='number'?String(v):typeof v?.['#text']==='string'?v['#text']:'';
export const clean=v=>str(v).replace(/<[^>]*>/g,' ').replace(/&(?:nbsp|amp|lt|gt|quot|apos);/g,x=>({'&nbsp;':' ','&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&apos;':"'"}[x])).replace(/\s+/g,' ').trim();
export function parse(xml,s,now=Date.now()){
 if(typeof xml!=='string'||Buffer.byteLength(xml)>524288||/<!DOCTYPE|<!ENTITY/i.test(xml))throw new Error('Unsafe feed');
 let doc=new XMLParser({ignoreAttributes:false,processEntities:false}).parse(xml);
 let raw=doc.rss?.channel?.item??doc.feed?.entry;if(!raw)throw new Error('Invalid feed');
 return (Array.isArray(raw)?raw:[raw]).slice(0,50).flatMap(x=>{
  let title=clean(x.title).slice(0,300), link=Array.isArray(x.link)?x.link.find(y=>y['@_rel']==='alternate')??x.link[0]:x.link;
  try{let u=new URL(typeof link==='string'?link:link?.['@_href']??''); if(u.protocol!=='https:'||!s.hosts.includes(u.hostname))return [];let time=Date.parse(str(x.pubDate??x.published??x.updated));if(!title||!Number.isFinite(time)||time>now+3600000||now-time>7*86400000)return [];u.hash='';let url=u.href;let excerpt=s.excerpt?clean(x.description??x.summary).slice(0,600):'';const story={id:createHash('sha256').update(url).digest('hex').slice(0,16),title,url,excerpt,publisher:s.name,category:s.category,publishedAt:new Date(time).toISOString(),retrievedAt:new Date(now).toISOString()};const image=storyMedia(story,str(x['content:encoded']),clean);return [image?{...story,image}:story]}catch{return []}
 }).slice(0,15)
}
async function loadOne(s){
 let u=new URL(s.url),resp;for(let i=0;i<3;i++){if(u.protocol!=='https:'||!s.hosts.includes(u.hostname))throw new Error('Unapproved source');resp=await fetch(u,{redirect:'manual',signal:AbortSignal.timeout(7500),next:{revalidate:1800},headers:{Accept:'application/rss+xml,application/atom+xml,application/xml,text/xml'}});if(resp.status>=300&&resp.status<400){u=new URL(resp.headers.get('location'),u);continue}break}
 if(!resp?.ok)throw new Error('Feed unavailable');const reader=resp.body.getReader();let bytes=0, chunks=[];while(true){let {done,value}=await reader.read();if(done)break;bytes+=value.byteLength;if(bytes>524288){await reader.cancel();throw new Error('Feed too large')}chunks.push(value)}return parse(Buffer.concat(chunks).toString('utf8'),s)
}
export async function news(){let outcomes=await Promise.allSettled(sources.map(loadOne));let all=outcomes.flatMap(x=>x.status==='fulfilled'?x.value:[]);let seen=new Set;let stories=all.filter(x=>{if(seen.has(x.url))return false;seen.add(x.url);return true}).sort((a,b)=>Date.parse(b.publishedAt)-Date.parse(a.publishedAt));return {stories,sourceStatus:sources.map((s,i)=>({name:s.name,category:s.category,count:outcomes[i].status==='fulfilled'?outcomes[i].value.length:0,state:outcomes[i].status==='fulfilled'?'available':'unavailable'})),checkedAt:new Date().toISOString()}}
