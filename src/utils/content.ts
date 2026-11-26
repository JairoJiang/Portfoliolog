import {getCollection} from 'astro:content';
export const groups=['essays','projects','books','notes','knowledge','about','now'] as const;
export const path=(value='')=>`${import.meta.env.BASE_URL.replace(/\/$/,'')}/${value.replace(/^\//,'')}`;
export const route=(lang:string,page='')=>path(`${lang==='zh'?'zh/':''}${page?`${page}/`:''}`);
export const href=(entry:any,lang=entry.data.lang)=>route(lang,`${entry.collection}/${entry.data.slug}`);
export const minutes=(body='')=>Math.max(1,Math.ceil(((body.match(/[\u3400-\u9fff]/g)||[]).length+(body.match(/[a-zA-Z]+/g)||[]).length)/250));
export async function entries(group:any){return (await getCollection(group,({data})=>!data.draft)).sort((first,second)=>second.data.date.valueOf()-first.data.date.valueOf());}
export function localized(items:any[],lang:string){return items.filter(entry=>entry.data.lang===lang||!items.some(other=>other.data.translationKey===entry.data.translationKey&&other.data.lang===lang));}
