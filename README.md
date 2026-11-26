# Personal Website 2.0

## 本地内容后台

双击 `启动内容后台.cmd`，浏览器打开 http://127.0.0.1:4322 。支持 SQLite 内容管理、Markdown 编辑、草稿、历史版本、导出及构建。详见 `cms/使用说明.md`，包含 Mac 迁移步骤。数据库和备份保存在项目内 `.cms`，不上传 GitHub。

Astro 5 静态网站；英文默认路径，中文 `/zh/`。内容存于 Markdown Collections；无数据库、服务器表单或追踪脚本。

## 运行与构建

安装 Node.js 24 和 pnpm 11，然后执行 `pnpm install`、`pnpm dev`。`pnpm build` 输出 `dist/`；`pnpm preview` 预览构建结果。依赖版本由 pnpm-lock.yaml 固定。不要直接以 file:// 打开构建结果。

## 结构

- `src/content.config.ts`：内容校验。
- `src/content/`：essays、projects、books、notes、knowledge、about、now。
- `src/config/site.ts`：个人资料、导航、界面翻译。
- `src/components/Card.astro`：共享内容卡片。
- `src/layouts/Layout.astro`：SEO、导航、页脚。
- `src/pages/[...path].astro`：双语静态列表和详情路由。
- `src/styles/global.css`：全局设计变量及响应式排版。
- `public/images/`：图片。

## 新增内容

在对应目录添加 `.md` 文件，至少填写：

```yaml
---
title: 文章名称
description: 内容摘要
slug: unique-url
translationKey: unique-content-key
lang: zh
date: 2026-11-17
updated: 2026-11-17
category: life-reflections
tags: [阅读, 思考]
featured: false
draft: true
---
```

正文使用标准 Markdown，支持标题、图片、表格、引用与代码块。slug 同一集合及语言中必须唯一；translationKey 用于匹配中英文，译文的 key 相同、lang 不同。缺译文时另一语言界面保留原文并提示，不自动翻译。新增后重新构建即可生成详情与列表。发布前设置 `draft: false`；草稿不生成路由、不参与精选或推荐，但不要将私人草稿推送至公开仓库。

项目支持 `status`（planned、in-progress、completed、maintaining、archived）、`techStack` 数组、`demoUrl` 和 `sourceUrl`。正文按简介、动机、问题、方案、截图、开发记录和反思组织；未写的章节不会自动出现。精选由 `featured: true` 控制。

书籍支持 author、status（to-read、reading、finished）、cover、rating（0–5）、started、finished。notes 的 `book` 填写书籍 translationKey，自动建立关联。knowledge 存放概念和专题笔记。三个目录均提供不发布的示例草稿。

分类与标签来自 frontmatter，修改后自动更新筛选项。当前分类名称直接使用内容中的 category，尚需补齐分类 ID 的双语显示配置。

## 个人信息与样式

修改 `src/config/site.ts` 中的 profile，邮箱和社交链接为空时隐藏。原站邮箱、微信、社交链接均为占位，未迁移为真实联系方式。About 和 Now 正文分别编辑相应目录的 Markdown；Now 更新日期使用 updated。

修改 global.css 的 `:root` 可统一调整颜色、字体、间距、内容宽度、圆角与动画时长。使用本机衬线字体，不依赖远程字体请求。

图片放在 public/images，cover 写 `/images/name.webp`，正文图片使用部署路径适配后的地址；部署到仓库子路径时不要直接使用根路径正文图片。推荐 WebP/AVIF、正文宽度不超过 1600px，上传前压缩并填写有意义的 alt。头像暂保留原始 JPG；卡片非首屏图片延迟加载。

## Obsidian 工作流

在 Obsidian 编辑标准 Markdown，补齐 frontmatter 后复制至对应集合，使用相对内容结构而非 Obsidian 私有 wikilink，预览、构建、提交并推送。不要上传私人笔记或密钥。

## GitHub Pages

将本项目目录作为仓库根目录推送至 main。在 Settings → Pages 中选择 GitHub Actions。工作流根据 configure-pages 返回的 origin 和 base_path 设置站点地址，支持用户站点和项目子路径。自定义域名在 Pages 设置中配置。

本地正式构建应设置 SITE_URL 为实际域名、BASE_PATH 为仓库路径（用户站点用 `/`），否则 canonical 使用 example.com 占位。PowerShell 示例：`$env:SITE_URL='https://username.github.io'; $env:BASE_PATH='/repository'; pnpm build`。

本交付未连接或发布至 GitHub，需提供目标仓库并完成 Pages 设置后才能验证线上部署。

## 迁移与验证状态

原 ZIP 完整备份于相邻 backup/original.zip，SHA256：1470C786ED37EEB75958389ED4FFBBE952D1DCD0A12E6A3BBD6D649D8DF00D78，与用户原包一致。原文件没有覆盖。原站头像、个人介绍已复用；冬日随想仅有摘要，按节选标注；其他旧内容仍完整保留在备份中，尚未逐条迁移。未虚构全文、阅读状态或联系方式。

本地 Astro 构建通过，生成 18 个页面。尚未完成全部 MVP 验收：浏览器桌面/平板/手机视觉检查、键盘及筛选交互检查、全部旧内容迁移、分类与状态双语显示、图片优化、自动化新增内容回归和线上部署检查。当前交付为可构建的开发版本，不应标记为已全部验收。
