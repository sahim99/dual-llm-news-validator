import {models} from '../../../lib/analysis.mjs';
export async function GET(){return Response.json({status:'ok',liveEnabled:process.env.LIVE_ENABLED==='true'&&!!process.env.GROQ_API_KEY&&!!process.env.APP_ACCESS_TOKEN,models:models(),sourceType:'official-public-feeds'})}
