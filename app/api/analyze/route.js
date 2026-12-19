import {authorize,valid,runModel,models} from '../../../lib/analysis.mjs';
export const runtime='nodejs';export const maxDuration=30;
let runs=0,start=0,active=false;
export async function POST(req){if(process.env.LIVE_ENABLED!=='true'||!process.env.GROQ_API_KEY)return Response.json({error:'Live analysis not configured'},{status:503});
if(!authorize(req.headers.get('x-workspace-token'),process.env.APP_ACCESS_TOKEN))return Response.json({error:'Private workspace access required'},{status:401});
if(req.headers.get('origin')&&req.headers.get('origin')!==new URL(req.url).origin)return Response.json({error:'Origin not allowed'},{status:403});
if(Date.now()-start>60000){runs=0;start=Date.now()}if(runs>=3||active)return Response.json({error:'Please try again in one minute'},{status:429});
let raw=await req.text();if(raw.length>15000)return Response.json({error:'Input too large'},{status:413});let x;try{x=JSON.parse(raw)}catch{return Response.json({error:'Invalid JSON'},{status:400})}if(!valid(x))return Response.json({error:'Provide 120–6000 characters of evidence and a title'},{status:400});
let ids=models();if(ids[0]===ids[1])return Response.json({error:'Distinct model IDs required'},{status:503});runs++;active=true;try{let results=await Promise.allSettled(ids.map(m=>runModel(m,x.title,x.evidence)));return Response.json({results:results.map((r,i)=>r.status==='fulfilled'?{status:'complete',...r.value}:{status:'unavailable',model:ids[i],error:r.reason?.message==='Rate limit reached'?'Rate limit reached':'Model unavailable'}),disclaimer:'Exact quotes are checked against provided evidence, not independently verified facts.'},{headers:{'Cache-Control':'no-store'}})}finally{active=false}
}
