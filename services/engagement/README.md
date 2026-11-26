# 阅读与点赞服务（待配置启用）

网站仍部署 GitHub Pages；此目录单独部署 Cloudflare Worker + D1。未配置 PUBLIC_ENGAGEMENT_URL 时页面隐藏统计，不显示伪造数字。

1. 在 Cloudflare 创建 D1 数据库，执行 schema.sql。
2. 在 wrangler.toml 填写 database_id 和 ALLOWED_ORIGINS（网站完整 origin，如 https://用户名.github.io；本机测试可额外加入 http://127.0.0.1:4323，以逗号分隔）。
3. 安装并登录官方 Wrangler 后，在此目录执行 `wrangler deploy`，得到服务 HTTPS 地址。
4. 本机环境设置 PUBLIC_ENGAGEMENT_URL 为该地址后重新构建。GitHub Pages 部署时在仓库 Variables 添加同名变量。
5. 部署后验证两个独立浏览器的共享计数及重复点赞不增长。

浏览器随机生成 visitor ID，通过本地存储保存。数据库只存 page、visitor、事件种类；代码不收集 IP。阅读表示页面加载记录，每浏览器每内容一次，不代表读完。首页和 About 共享自我介绍的 translationKey；译文同样共享计数。

唯一键保障重复请求不会重复计数。清除本地存储、不同设备会被视为新访客。此基础接口不是防刷系统，Origin 白名单也不是身份认证；公开上线前应按需求配置 Cloudflare 限流或 Turnstile。未进行线上服务验收，也未自动创建账号或计费资源。

接口：POST JSON `{ "page":"essays:example", "visitor":"浏览器随机标识", "action":"view或like" }`；返回 `{ "views":1, "likes":0, "liked":0 }`。错误状态不当作零计数展示。

参考：https://developers.cloudflare.com/d1/worker-api/d1-database/
