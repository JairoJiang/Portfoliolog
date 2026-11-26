export default {
 async fetch(request,env){
  const origin=request.headers.get('Origin');
  if(!origin||!env.ALLOWED_ORIGINS.split(',').map(value=>value.trim()).includes(origin))return new Response('Forbidden',{status:403});
  const headers={'Access-Control-Allow-Origin':origin,'Vary':'Origin','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type','Cache-Control':'no-store'};
  if(request.method==='OPTIONS')return new Response(null,{status:204,headers});
  if(request.method!=='POST')return new Response('Method not allowed',{status:405,headers});
  try{
   const raw=await request.text();if(raw.length>2048)return new Response('Too large',{status:413,headers});
   const {page,visitor,action}=JSON.parse(raw);
   if(typeof page!=='string'||page.length>200||!/^[-a-zA-Z0-9_:/]+$/.test(page)||typeof visitor!=='string'||!/^[-a-zA-Z0-9]{16,64}$/.test(visitor)||!['view','like'].includes(action))return new Response('Invalid input',{status:400,headers});
   await env.DB.prepare('INSERT OR IGNORE INTO events(page,visitor,kind) VALUES (?,?,?)').bind(page,visitor,action).run();
   const result=await env.DB.prepare("SELECT COALESCE(SUM(kind='view'),0) views, COALESCE(SUM(kind='like'),0) likes, COALESCE(MAX(visitor=? AND kind='like'),0) liked FROM events WHERE page=?").bind(visitor,page).first();
   return Response.json(result,{headers});
  }catch{return Response.json({error:'Service unavailable'},{status:503,headers});}
 }
};
