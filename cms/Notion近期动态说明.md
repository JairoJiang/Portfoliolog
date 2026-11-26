# 近期动态改用 Notion

前台已撤下本地计划列表和 Markdown 动态正文，原数据库数据保留。当前显示用户提供的 Notion 原链接。该链接的公开可访问性尚未验证，不应承诺访客一定能查看。

要在网站内展示：在 Notion 中发布打算公开的页面，检查数据库和子页面是否含私人内容；在发布页面选择 Embed this page → Copy this code。把官方生成代码中的 iframe src 填入 src/config/notion.ts 的 embedUrl，再重新构建。不要猜测或手工拼接嵌入地址。

访问控制在 Notion 中完成：公共访问只读（Can view），不要给所有人编辑权限；自己的账号保留编辑权。所有者在 Notion 登录后可打开原页面进行增删和排列。公开嵌入是否支持直接编辑需实际验证；不能承诺把 Notion 编辑器和登录页面放入任意 iframe。

本网站不能用前端密码替代 Notion 账号，也不能设置 Notion 登录会话为 20 分钟。若未来必须在本站编辑并使用 20 分钟会话，需要另建服务端授权和 Notion API 编辑界面，不是原生 Notion 视图，集成密钥不得进入 GitHub Pages 前端。

官方说明：https://www.notion.com/help/public-pages-and-web-publishing
权限说明：https://www.notion.com/help/sharing-and-permissions
