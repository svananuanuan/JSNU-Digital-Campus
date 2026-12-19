<div align="center">

<img src="docs/images/web08-01.webp" alt="云上师大首页三维渲染截图，钟楼与教学区全景" width="100%">

# 云上师大 · CLOUD JSNU

**江苏师范大学数字校园 · Jiangsu Normal University Digital Campus**

[![在线体验](https://img.shields.io/badge/进入校园-在线体验-106450?style=for-the-badge)](https://svananuanuan.github.io/JSNU-Digital-Campus/)
[![下载](https://img.shields.io/badge/下载模型-v1.0.0-204875?style=for-the-badge)](model/README.md)
[![使用说明](https://img.shields.io/badge/使用手册-漫游与导航-704325?style=for-the-badge)](web/USER_GUIDE.md)

![Blender](https://img.shields.io/badge/Blender-5.0.1-E87D0D?logo=blender&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-r180-222222?logo=threedotjs)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)
![WebGL](https://img.shields.io/badge/WebGL-2-990000?logo=webgl)
![Vite](https://img.shields.io/badge/Vite-6.4.6-6142AC?logo=vite&logoColor=white)

[**浏览器直接访问**](https://svananuanuan.github.io/JSNU-Digital-Campus/) · [模型与动画](model/) · [网页源码](web/) · [版本与下载](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/tag/v1.0.0)

</div>

> [!WARNING]
> **模型与地图来源说明**
>
> 本项目使用 AI 在网上搜索和整理公开资料，据此制作校园三维模型和地图，未在校园实地拍摄建模。**模型和地图与实际校园有很多出入**，包括建筑外观、位置、道路走向和出入口等。本项目仅供虚拟漫游，请勿用于实地导航。实际出行请以学校官方信息和现场标识为准。

## 从钟楼出发

<a href="https://svananuanuan.github.io/JSNU-Digital-Campus/"><img src="docs/images/website-qr.png" align="right" width="148" alt="扫描二维码进入云游师大"></a>

在泉山校区，钟楼、玉泉河和敬文图书馆之间的距离，怎样才能在屏幕上被感知？这个个人项目从公开资料和建筑轮廓出发，用 Blender 重建校园，再把场景转换为可交互的网页。你可以俯看河道与教学区的关系，也可以走到楼前，抬头看一眼钟楼。

第一次体验，建议先点「进入校园」，搜索「敬文图书馆」，选择「导航到这里」。想看校园入夜的样子，可以在环境面板切到黄昏，沿河自动巡游。手机可扫描右侧二维码。

**个人数字校园开源实践，非学校官方网站或官方授权项目。** 模拟导航仅用于虚拟漫游，不接入 GPS。

<br clear="right">

![泉山校区全景](docs/images/web08-03.webp)

## 同一座校园，两种视角

| Blender · 东门轴线 | Blender · 钟楼 |
|:---:|:---:|
| ![东门轴线](docs/images/blender-01.webp) | ![钟楼](docs/images/blender-02.webp) |
| **Three.js · 黄昏** | **Three.js · 夜景** |
| ![黄昏](docs/images/web08-10.webp) | ![夜景](docs/images/web08-11.webp) |
| **雨天 · 玉泉河** | **自动巡游** |
| ![雨天](docs/images/web08-12.webp) | ![自动巡游](docs/images/web08-13.webp) |
| **第一人称行走** | **步行导航** |
| ![行走](docs/images/web08-05.webp) | ![导航](docs/images/web08-09.webp) |

<div align="center">
<img src="docs/images/web08-17.webp" width="18%" alt="手机竖屏导航">
<img src="docs/images/web08-18.webp" width="78%" alt="手机横屏漫游">
</div>

以上展示来自 Blender 交付效果图和 WEB08 浏览器实测，手机画面为触屏模拟。[查看 WEB09 公网验收](docs/reports/WEB09.md)。

## 可以做什么

| 体验 | 操作与数据 |
|---|---|
| 浏览校园 | 全景旋转、缩放、点击建筑、观看 60 秒影片 |
| 查找地点 | 105 条名录，94 个已定位地点支持搜索、详情和收藏，11 条未定位或归档记录不提供路线 |
| 第一人称漫游 | WASD 行走、Shift 加速、E 识别、Esc 暂停，支持地面高度与碰撞检测 |
| 步行导航 | 实时小地图、M 键全屏地图、A* 规划、偏航重算 |
| 时间与天气 | 昼夜切换、天气变化、四条自动巡游路线 |
| 设备适配 | 自动或手动画质、多级细节、触屏摇杆、横竖屏布局 |

## 从场景到浏览器

```mermaid
flowchart LR
  A[Blender 场景与程序化材质] --> B[Python 提取与烘焙]
  B --> C[65 GLB · 17 KTX2]
  C --> D[Three.js · WebGL 2]
  E[地点名录与导航图] --> F[TypeScript · A*]
  F --> D
  G[HLS 影片] --> H[浏览器播放器]
  D --> I[Vite 构建]
  H --> I
  I --> J[GitHub Pages]
```

场景按需加载，使用 Meshopt 和 Basis 转码器。模型按三档细节组织，植被通过 10,655 个实例复用几何体。网站从已导出的资源构建，无需在部署时安装 Blender。

```text
model/              场地、分栋模型、材质、制作脚本、渲染与动画
  10_Delivery/      资源清单、附件校验值与校验工具
web/                浏览器应用
  public/           模型、纹理、地点、导航、解码器与影片
  src/              场景、交互与界面
  scripts/          资产处理及校验
docs/               展示图片、维护指南与验收记录
.github/workflows/  只部署 web/dist 的 Pages 工作流
```

## 本地运行

安装 Node.js 22.17.0 和 npm 后执行以下命令。

```sh
git clone https://github.com/svananuanuan/JSNU-Digital-Campus.git
cd JSNU-Digital-Campus/web
npm ci
npm run dev
```

浏览器打开 http://127.0.0.1:5173/ 。Windows 也可双击 `start.bat`。生产版依次执行 `npm run typecheck`、`npm run build`、`npm run verify`，再双击 `preview.bat`。[完整运行指南](web/README.md) · [自动部署与回滚](docs/guides/DEPLOY_UPDATE.md)

## 打开 Blender 工程

从 [v1.0.0](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/tag/v1.0.0) 下载 **JSNU-Scenes-v1.0.0.zip**，按[校验值](model/10_Delivery/SHA256SUMS.txt)核对后，将其中的 model 合并到仓库根目录的同名文件夹，用 Blender 5.0.1 打开 `model/03_Model/JSNU_Campus_TASK06_2.blend`。阶段工程与影片可按需另下。[全部附件与依赖](model/README.md)

## 性能与验收

WEB08 在本机回环地址测得以下数据。可交互耗时取三轮中位数，帧率取全景稳定视图。公网表现受网络、浏览器缓存和 GPU 影响。

| WEB08 环境 | 首页可交互 | 首屏传输 | 全景平均帧率 |
|---|---:|---:|---:|
| 桌面 | 715.4 ms | 25.89 MiB | 165 FPS |
| 触屏模拟 | 793.9 ms | 23.98 MiB | 165 FPS |

[WEB09 公网实测与边界](docs/reports/WEB09.md) · [版本记录](CHANGELOG.md) · [贡献指南](CONTRIBUTING.md) · [GitHub 使用说明](docs/guides/GITHUB_GUIDE.md)

## 使用与署名

自有代码和脚本适用 [MIT](LICENSE)，自有三维作品和原创资源适用 [CC BY 4.0](LICENSE-ASSETS)。转载时请标注「云上师大 · svananuanuan」、项目地址、许可和修改情况。校徽、学校标识、参考资料、第三方图像及库均排除在自有授权之外。请阅读[第三方声明](THIRD_PARTY_NOTICES.md)。

[仓库二维码](docs/images/github-qr.png) · CLOUD JSNU · Digital Campus
