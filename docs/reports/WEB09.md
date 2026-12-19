# WEB09 · 统一开源与公网验收

[公开仓库](https://github.com/svananuanuan/JSNU-Digital-Campus) · [网站](https://svananuanuan.github.io/JSNU-Digital-Campus/) · [版本](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/tag/v1.0.0)

## 来源与整理

| 整理前 | 文件数 | 字节数 | 最大文件 |
|---|---:|---:|---|
| JSNU_DIGITAL_CAMPUS | 11,550 | 13,546,001,569 | work/blender.zip，401,385,182 B |
| JSNU_WEB_CAMPUS | 16,426 | 3,298,029,633 | JSNU_WEB_CAMPUS_REPORTS.zip，368,644,581 B |

两份原工程按只读来源处理，保留原交付包、历史测试及中间产物。单独复制公开版本，未带入 .git、环境配置、缓存、原帧、安装包、无关备份或重复交付件。Git 2.45.1、LFS 3.5.1、gh 2.96.0。创建前同名仓库查询返回 404，创建后核对所有者、Public、main 及十项 Topics。

[公开资源清单](../../model/10_Delivery/assets.json)列出 249 项模型资源，共 1,613,364,580 B，附 SHA-256。Git 含 94 份 Blender 文件。另 15 份总装、精修及历史工程和 3 部影片通过同仓库附件分发。[附件校验值](../../model/10_Delivery/SHA256SUMS.txt)对应三个 ZIP，共 1,468,945,618 B。无需 LFS 带宽。普通 Git [单文件硬限制 100 MiB](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)，[单次推送上限 2 GB](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits)。额度与更新方法见[部署说明](../guides/DEPLOY_UPDATE.md)。

源文件批量检查了常见密钥格式、私人路径及第三方资源。未公开原始高程点、卫星影像、外部摄影、校徽素材或系统字体。13 个总装及阶段文件以 Blender 5.0.1 在禁用自动脚本下重新打开，外链缺失数为 0。TASK06_2 去掉隐藏底图对象和 DEM 后，保留 15,434 个对象、5,862,583 个网格顶点、3,473,395 个面和 111 个材质。没有简化建成几何。历史脚本及原始资料索引保留来源名称，复现历史阶段仍需授权资料。详见[权利边界](../../THIRD_PARTY_NOTICES.md)。

## 构建与自动发布

- Windows 上 start.bat 与 preview.bat 分别从 5173 和 4173 返回 places.json，均 HTTP 200。
- 本地与 [GitHub Actions 自动构建](https://github.com/svananuanuan/JSNU-Digital-Campus/actions/runs/50461380123)依次完成 npm ci、typecheck、build、verify。仅发布 web/dist。第二次 [main 推送](https://github.com/svananuanuan/JSNU-Digital-Campus/actions/runs/50461839468)包含 web/scripts 的相对路径适配。
- 本地生产目录有 227 个文件，共 279,644,730 B，最大单文件为 shot01.m4s（22,421,484 B）。Vite base 为 ./。校验 65 个 GLB，17 张 KTX2，3 个导航 JSON，91 组建筑碰撞数据，10,655 个植被实例。glTF 校验 0 错误。验证器另报告 243 条图片格式未识别和 263 条运行时生成切线空间警告，KTX2 文件头及字节摘要另行核验。
- Pages 源分支为 main，站点使用 github-pages 环境。构建端只读，发布端仅 pages 与 OIDC 写权限。未申请收费服务。

## 匿名公网测试

全新 Playwright Chrome 上下文访问真实 HTTPS 地址，无 GitHub 登录，未开启应用本地 QA 接口。启用减少动态效果偏好。桌面 1440 × 900。触屏模拟 390 × 844、844 × 390、768 × 1024，画布宽度与视口一致。未验证实体手机、平板或指定中国大陆网络。

| 场景 | 证据及观察 |
|---|---|
| 启动与影片 | 观察到中间进度、[首页](../images/online-home.png)与[全景](../images/online-campus.png)。60 秒影片起播，播放进度超过 1 秒，未逐秒审片 |
| 第一人称 | [行走](../images/online-walk.png)、暂停和退出。向钟楼持续前进时，通过 Chrome 代码覆盖率记录到碰撞推离分支执行 105 次。[碰撞位置](../images/online-collision.png) |
| 地点 | 画布点选钟楼。对 94 个已定位地点逐项搜索、点击结果、核对详情和导航目标、收藏。刷新后仍有 94 项 |
| 地图与路线 | 小地图与全屏地图打开，敬文图书馆 [A* 导航](../images/online-navigation.png)显示剩余 78 米、约 56 秒，启动步行后退出。未穷举所有起终点 |
| 环境与巡游 | 切换黄昏、正午雨天与[夜景](../images/online-night.png)。四条路线分别启动、切镜和退出，未全程播放。[巡游](../images/online-tour.png) |
| 画质与布局 | 低、中、高、自动依次切换，自动选高。[手机竖屏](../images/online-mobile.png) · [横屏](../images/online-844.png) · [平板](../images/online-768.png) |
| 错误 | 上述流程无 HTTP 4xx/5xx、HTTPS、CORS、控制台错误、页面异常或非主动中止的请求失败 |

### 性能

从导航开始计时，load 表示页面 load 事件结束，可交互取 body 切换到首页后的首个动画帧。传输为此时 Resource Timing 的 transferSize 总和，含导航请求。帧率按触发 WebGL 绘制的动画帧计数，取约 4 秒样本。数值仅代表当次机器与网络。

| 样本 | load | 可交互 | 传输 | 三维全景 |
|---|---:|---:|---:|---:|
| 首次桌面，与大文件上传并行 | 8.080 s | 58.632 s | 12,261,693 B | 刷新后测 |
| 同标签刷新 | 0.463 s | 1.156 s | 300 B | 165.07 FPS |
| 新触屏模拟上下文 | 3.465 s | 21.754 s | 11,385,406 B | 未测 |

匿名 HTTPS 下载公开站点的全部 214 个 public 静态文件，共 277,920,120 字节。与源清单逐项比对 SHA-256，214 项完全匹配，没有 LFS 指针。89 个响应启用内容压缩。模型、纹理、WASM、播放列表及视频分片分别返回 model/gltf-binary、image/ktx2、application/wasm、application/vnd.apple.mpegurl 和 video/iso.segment。抽查 JSON 的缓存周期为 600 秒。

### 上传结束后的独立复测

重新启动无登录 Chrome，使用同一公网网址。首次 load 5.393 秒，可交互 27.279 秒，78 个请求，传输 12,261,693 字节。刷新 load 0.388 秒，可交互 3.588 秒，传输 300 字节。全景实测 164.97 FPS，未记录错误。冷启动耗时较长，是后续优化重点。

## 分发与复现

升级至 Pages Actions v5 后，[手动部署](https://github.com/svananuanuan/JSNU-Digital-Campus/actions/runs/50462009890)构建、发布成功。[部署页面截图](../images/deployment.png) · [模型目录](../images/github-model.png) · [网页目录](../images/github-web.png)。

从独立目录禁用 Git 凭据助手进行 HTTPS Clone。检出 d24f809 后，git fsck、npm ci、typecheck、build 和 verify 均成功。Git 内 231 项模型资源通过逐文件校验。按压缩包摘要校验本地附件并解压到独立克隆后，249 项全部通过。GitHub 返回的 5 个 Release 附件摘要和大小也逐一匹配，共 1,468,994,671 字节。未再次从公网整包回下载。两个 1536 像素二维码均已用 jsQR 独立解码并核对网址。

本次未购买服务或开启付费项目。使用 GitHub Pages、标准公共仓库 Actions 和 Release，LFS 新增用量为 0。首次访问受网络吞吐影响，影片和大包会产生额外流量。注意 Pages 月流量软限。

## 正式发布

[v1.0.0](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/tag/v1.0.0) 于 2026-12-19 发布，标签指向 65271e9。发布后的匿名浏览器访问仓库主页、两个工程目录、Actions 运行页与 Release 均返回 200。主页和 Release 截图在发布后以文档提交补入 main。

[公开仓库截图](../images/github-home.png) · [Release 截图](../images/github-release.png) · [站点二维码](../images/website-qr.png) · [仓库二维码](../images/github-qr.png)
