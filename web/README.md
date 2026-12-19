# 云游师大 · Web

> [!WARNING]
> **模型与地图来源说明**
>
> 本项目使用 AI 在网上搜索和整理公开资料，据此制作校园三维模型和地图，未在校园实地拍摄建模。**模型和地图与实际校园有很多出入**，包括建筑外观、位置、道路走向和出入口等。本项目仅供虚拟漫游，请勿用于实地导航。实际出行请以学校官方信息和现场标识为准。

Node.js 22.17.0、npm 10、支持 WebGL 2 的现代浏览器。在本目录执行以下命令。

```sh
npm ci
npm run typecheck
npm run build
npm run verify
node scripts/preview.mjs
```

开发用 npm run dev。Windows 可双击 start.bat（5173）或 preview.bat（4173）。后者复用 dist，源码变化后需重新 build。在非 Windows 上可用 npm run preview。请使用 HTTP 服务。

src 管理场景、步行、导航、天气和界面。public 包含模型、KTX2、Basis 解码器、导航图和 HLS 分片。Vite 的相对 base 支持项目子目录。仅发布 dist 目录内容，详见[部署说明](../docs/guides/DEPLOY_UPDATE.md)与[操作手册](USER_GUIDE.md)。

reports/source.json 保存原始私有来源的 SHA-256。公开场景已拆除隐藏的参考数据，哈希会变化。verify 对照 public-sha256.json 检查运行资产、生产副本并解码校验模型。模型包独立校验。早期制作和 WEB08 验收脚本留作研究，依赖历史中间文件、Python 环境或本地测试服务器，不参与部署。npm 包版本 8.0.0 对应 WEB08 阶段，统一仓库首发版本为 v1.0.0。
