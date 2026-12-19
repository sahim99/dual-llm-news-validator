import {news} from '../../../lib/feed.mjs';
export const dynamic='force-dynamic';
export async function GET(){return Response.json(await news(),{headers:{'Cache-Control':'s-maxage=1800, stale-while-revalidate=120'}})}
