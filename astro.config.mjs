import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import imageBase from './src/utils/remark-image-base.mjs';
export default defineConfig({site:process.env.SITE_URL || 'https://example.com',base:process.env.BASE_PATH || '/',output:'static',trailingSlash:'always',markdown:{remarkPlugins:[[imageBase,{base:process.env.BASE_PATH||'/'}]]},integrations:[sitemap()],vite:{server:{watch:{ignored:['**/.cms/**']}}}});
