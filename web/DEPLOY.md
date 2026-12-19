# 云上师大部署准备

只发布 **dist 内部文件**。也可以直接解压 JSNU_WEB_CAMPUS_DIST.zip，顶层即为 index.html。源码、报告、原始工程和压缩包不进入网站目录。此次交付仅在本机验证。

## 文件校验与本地试运行

在 release 目录中执行以下 PowerShell 命令，将三个压缩包与随附清单比对。

```powershell
Get-Content -LiteralPath .\SHA256SUMS.txt | ForEach-Object {
  $expected, $name = $_ -split '  ', 2
  $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash
  if ($actual -ne $expected) { throw "校验失败 $name" }
  Write-Output "通过 $name"
}
```

将生产包解压到空目录。源码工程内可执行 `node scripts/preview.mjs "解压目录" 4188`，访问 http://127.0.0.1:4188/ 和 http://127.0.0.1:4188/campus/ 。这只是回环地址上的预览服务。也可用 `python -m http.server 8000 --bind 127.0.0.1 --directory "解压目录"` 快速试开根路径，正式服务器仍须检查 MIME。

## 普通静态站点

1. 选择一个空的站点版本目录。根目录发布时直接放入 index.html 及相邻的 assets、data、models、textures、views、film、basis 等文件和目录。子目录发布时将这一整套内容置于 campus 文件夹下。
2. 项目按相对路径构建。子目录入口使用 /campus/，把无尾斜杠的 /campus 重定向到 /campus/。保留目录大小写及 HLS 播放列表与分片之间的相对位置。缺失文件返回 404，避免把 HTML 当成模型、脚本或纹理返回。
3. 为生产域名配置 HTTPS。站点不需要 Node 运行时、数据库、付费地图服务或定位授权。浏览器需支持 WebGL 2。
4. 检查 HTTPS、静态响应、缓存和访问日志。影片分片较大，评估带宽和存储后再开放访问。

## Nginx 示例

参考 [deploy/nginx-campus.conf](deploy/nginx-campus.conf)。示例是独立的 server 块，放入 Nginx 的 http 上下文，按实际环境修改 root、server_name 和监听端口。示例监听 8080，未包含正式域名及证书。站点根目录示例为 /srv/jsnu/current，子目录模式下入口为 /srv/jsnu/current/campus/index.html。先运行 `nginx -t`，再由运维人员按现场流程加载配置。

| 文件 | 响应要求 |
|---|---|
| JS、CSS、JSON、WASM | text/javascript、text/css、application/json、application/wasm |
| GLB、KTX2、WOFF2 | model/gltf-binary、image/ktx2、font/woff2 |
| m3u8、mp4、m4s | application/vnd.apple.mpegurl、video/mp4、video/iso.segment |
| 带内容哈希的 assets 文件 | 一年缓存，immutable |
| HTML、固定文件名的模型、地图、纹理和影片等 | no-cache 配合 ETag 或 Last-Modified，更新后重新验证 |
| 文本、JSON、WASM | 可压缩，按 Accept-Encoding 区分缓存。避免再次压缩已压缩纹理、图片和视频 |

## GitHub Pages 准备

在获得发布授权后，可选择独立静态分支，在其根目录放置 dist 的内容和一个空的 `.nojekyll`，不放源码和交付包。在仓库 Settings → Pages 中选择 Deploy from a branch，指定该分支和根目录。项目站点通常以仓库名作为路径前缀，入口保留尾斜杠。也可按站点维护方已有的 Pages 工作流发布构建产物。

Pages 的响应头、容量及流量限制由平台管理，不能直接复用本地 Nginx 配置。发布前查阅 [GitHub Pages 发布来源](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) 和 [使用限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)，确认影片和完整站点适合该平台。此交付未创建仓库、推送文件或配置线上站点。

## 验证与回退

- 打开首页并强制刷新，检查首页图标、中文字体、进度与首次引导。确认影片播放、拖动与关闭正常。
- 检查浏览器网络面板中脚本、JSON、GLB、KTX2、WASM、图片与影片无 404、跨域或 MIME 错误。服务端支持 Range 时用影片分片确认 206。
- 从东门规划到敬文图书馆，检查地图、导航和步行，再切换夜景与巡游。至少使用一台手机验证触控与方向切换。
- 每版使用单独目录，校验后再切换当前版本。保留上一版的入口和哈希资源，避免旧页面引用失效。异常时切回旧目录，并让入口和固定名称资源重新验证。
