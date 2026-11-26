export function GET({site}){return new Response(`User-agent: *\nAllow: /\nSitemap: ${new URL('sitemap-index.xml',new URL(import.meta.env.BASE_URL,site))}\n`);}
