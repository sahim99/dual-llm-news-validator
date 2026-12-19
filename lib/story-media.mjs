// NASA's published media policy permits informational use of NASA-origin imagery,
// not images licensed to NASA from others: nasa.gov/nasa-brand-center/images-and-media/.
// Explicitly reviewed exceptions are tied to an exact NASA article path and asset.
const reviewed = new Map([
 ['/directorates/armd/aavp/armd-aavp-rvlt/tilt-wing-test-rig-test-1-twtr1-performance-data', {
  src:'https://www.nasa.gov/wp-content/uploads/2026/12/twtr-tunnel-blueback.jpg',
  alt:'The tilt-wing test rig mounted in a subsonic wind tunnel at NASA Langley',
  credit:'NASA Langley Research Center',
  fit:'contain'
 }],
 ['/image-article/space-station-festivities', {
  src:'https://www.nasa.gov/wp-content/uploads/2026/12/iss075e0311075orig.jpg',
  alt:'Four astronauts in festive hats beside a small Christmas tree on the International Space Station',
  credit:'NASA'
 }]
]);
const homepage = new Set(['nasa.gov','www.nasa.gov']);
const brand = /(?:^|[-_\s.])(?:logo|insignia|placeholder|default|profile|stock|favicon|sharecard|socialcard|thumbnail-placeholder|generic)(?:[-_\s.]|$)/i;
const wordList=/[a-z0-9]{4,}/g;
const filler=new Set(['nasa','image','images','photo','from','this','that','their','there','with','which','about','first','takes','shows','research','researchers','group','default','official']);
function attribute(tag,name){
 const match=new RegExp(`(?:^|\\s)${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)')`,'i').exec(tag);
 return match?.[1]??match?.[2]??'';
}
export function safeNasaImage(value){
 try {
  const u=new URL(value);
  if (u.protocol!=='https:'||!homepage.has(u.hostname)||u.username||u.password||u.port||
      !/^\/wp-content\/uploads\/\d{4}\/\d{2}\/[a-z0-9][a-z0-9_.-]*\.(?:jpe?g|png|webp)$/i.test(u.pathname)||
      brand.test(u.pathname.split('/').at(-1))) return null;
  // Strip arbitrary upstream query parameters, use a small source-generated derivative.
  return 'https://www.nasa.gov'+u.pathname;
 } catch { return null; }
}
const lexical=value=>new Set((value.toLowerCase().match(wordList)??[]).filter(x=>!filler.has(x)));
export function storyMedia(story, feedHtml, clean){
 if(story.publisher!=='NASA')return null;
 const article=new URL(story.url);
 if(!homepage.has(article.hostname)||article.protocol!=='https:'||article.username||article.password||article.port)return null;
 const known=reviewed.get(article.pathname.replace(/\/$/,''));
 if(known)return known;
 if(typeof feedHtml!=='string'||feedHtml.length>80000)return null;
 // Only a lead figure inside this RSS item; never use OG images, adjacent
 // recommendations, later page sections, thumbnails with no credit or unknown rights.
 const figure=/<figure\b[^>]*>([\s\S]*?)<\/figure>\s*<figcaption\b[^>]*>([\s\S]*?)<\/figcaption>/i.exec(feedHtml);
 if(!figure||figure.index>14000||/<\/?figure\b/i.test(figure[1])||/<figure\b/i.test(feedHtml.slice(0,figure.index)))return null;
 const img=/<img\b[^>]*>/i.exec(figure[1])?.[0];
 const caption=clean(/<div\b[^>]*class=["'][^"']*\bhds-caption-text\b[^"']*["'][^>]*>([\s\S]*?)<\/div>/i.exec(figure[2])?.[1]??'');
 const credit=clean(/<div\b[^>]*class=["'][^"']*\bhds-credits\b[^"']*["'][^>]*>([\s\S]*?)<\/div>/i.exec(figure[2])?.[1]??'').replace(/^credit:\s*/i,'');
 // Keep the clear one-person NASA credit or plain NASA. Ambiguous multi-party,
 // organizations, artwork credits and outside publishers stay text-only.
 const agencyCredit=/^NASA(?:\s*\/\s*(?:[A-Z][a-z.'’-]+\s+){1,2}[A-Z][a-z.'’-]+)?$/;
 if(!img||!caption||!agencyCredit.test(credit)||/\b(illustration|copyright|courtesy|concept art|stock)\b/i.test(caption+' '+credit))return null;
 const src=safeNasaImage(attribute(img,'src'));
 const rawAlt=clean(attribute(img,'alt'));
 if(!src||brand.test(rawAlt))return null;
 const context=lexical(caption+' '+rawAlt);
 if([...lexical(story.title)].filter(x=>context.has(x)).length<2)return null;
 const width=Number(attribute(img,'width')), height=Number(attribute(img,'height'));
 if ((width&&width<240)||(height&&height<140))return null;
 const alt=(rawAlt||caption).slice(0,190);
 return {src,alt,credit,...(height>width?{fit:'contain'}:{})};
}
