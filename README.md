# Twitter/X 视频下载器

解析推文（Tweet）中的视频，选择清晰度下载。支持网页、安卓原生 App、Bookmarklet 一键解析三种使用方式。

**在线地址**：https://x.tiamix.cn

## 功能

- 粘贴推文链接（`x.com` / `twitter.com`），解析出视频的各清晰度（按码率降序）与封面预览
- 按推文 ID 精确匹配焦点推文——链接指向评论时不会误取同线程其他推文的视频
- 下载文件名自动带上推文 ID：`用户名_推文ID_1280p.mp4`，便于溯源
- 输入框一键清空
- **登录 Cookie**（可选）：填入 `auth_token` + `ct0` 后可解析敏感内容等需要登录态的推文；Cookie 仅存于本设备浏览器 localStorage，每次请求随头部发送，服务端不落盘
- **Bookmarklet**：在 x.com 推文页一键解析（使用浏览器自身登录态），自动选最高码率并触发下载，见 https://x.tiamix.cn/bookmarklet.html
- **安卓原生 App**（`android/`）：**原生界面**（Material 3 暗色主题，非 WebView），启动即渲染；解析直接 HTTP 调用 `/api/parse` 接口，与网页端共用服务端逻辑：
  - 系统分享接收：任何 App 分享推文链接进来自动填入（不依赖 Google 服务框架，无 GMS 设备也可用）
  - 原生下载：系统 DownloadManager 执行——通知栏进度、自动存入「电影」目录、支持断点续传；设置面板的「服务器中转」开关在 App 内同样生效
  - Cookie 设置（auth_token / ct0）存本机 SharedPreferences，含填反自动纠正与格式校验
- 下载代理仅允许 `video.twimg.com` 域名（防 SSRF）；多媒体推文（图+视频混排）自动定位视频项

## 架构

```
src/twitter_downloader/
├── api.py          # 解析逻辑（TweetDetail GraphQL 调用、焦点推文匹配、variant 提取）
├── web.py          # 本地版路由（Flask，端口 5100）
└── static/         # 前端单页 + PWA 资源（manifest/sw.js/图标/bookmarklet 页）
api/index.py        # Vercel 部署版路由（薄适配层，复用 src/ 的代码）
android/            # 安卓原生 App（原生界面 + 分享接收 + DownloadManager 下载）
```

解析逻辑与前端只有一份（`src/`），本地版和部署版共享；`api/index.py` 仅做路径适配和下载代理。App 界面为原生实现，解析/下载代理等逻辑层仍复用服务端接口。

## 本地开发

```bash
uv run twitter-downloader   # 启动后访问 http://127.0.0.1:5100
```

依赖：Python ≥ 3.12、Flask、Requests（`uv sync` 可自动安装）。

## 部署（Vercel）

项目使用 Flask 框架预设（链接项目时自动检测），整个仓库会打进部署包：

```bash
vercel deploy --prod --yes
```

自定义域名 `x.tiamix.cn` 通过 CNAME 指向 Vercel 边缘节点。

## 安卓 App 构建

```bash
cd android && ./gradlew assembleDebug    # 产物：app/build/outputs/apk/debug/app-debug.apk
```

要求 Android Studio（含 SDK Platform 36）或本机 Android SDK；`local.properties` 为本机路径配置，不入库。

## 凭据说明

- **游客模式**：游客 Token 在运行时通过 `guest/activate.json` 动态领取（进程内缓存），无需手动维护；公开的 Bearer Token 与 queryId 为 X 前端公开值，若 X 更新前端可能需要重新抓取
- **登录 Cookie**：在网页「Cookie 设置」面板中填入 x.com 的 `auth_token` 和 `ct0`。注意 `auth_token` 等同账号登录凭据——本项目的传输方式是"仅存本设备、随请求携带、服务端不落盘"，请勿将其填入任何来路不明的第三方解析网站
- **敏感内容**：需要登录 Cookie，且账号需在 X 设置中开启「显示可能包含敏感内容的媒体」

## 已知限制

- TweetDetail 接口的 queryId / Bearer Token 为 X 前端公开值，若 X 更新前端可能失效，需从 x.com 请求中重新抓取
- Bookmarklet 内嵌的接口地址同理，失效时更新 `static/bookmarklet.html` 中的脚本
- PWA 分享面板依赖 Chrome 系浏览器的 WebAPK 铸造（需要 Google 服务框架），部分国行设备不支持；安卓设备建议直接使用原生 App（`android/`，不依赖 GMS）
