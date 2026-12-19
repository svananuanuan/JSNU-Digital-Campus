# 泉山校区 · Blender 源工程

> [!WARNING]
> **模型与地图来源说明**
>
> 本项目使用 AI 在网上搜索和整理公开资料，据此制作校园三维模型和地图，未在校园实地拍摄建模。**模型和地图与实际校园有很多出入**，包括建筑外观、位置、道路走向和出入口等。本项目仅供虚拟漫游，请勿用于实地导航。实际出行请以学校官方信息和现场标识为准。

![玉泉河与校园](../docs/images/blender-01.webp)

**先克隆仓库，再下载所需附件。** GitHub 的 Source code 压缩包只包含 Git 文件。保留根目录及 model 下的相对位置。建议使用 Blender 5.0.1，无需运行内嵌脚本。

| 下载 | 内容 | 如何使用 |
|---|---|---|
| [Scenes · 391 MB](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/download/v1.0.0/JSNU-Scenes-v1.0.0.zip) | 当前主场景、精修建筑与两代动画工程 | 首次体验选此包 |
| [History · 607 MB](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/download/v1.0.0/JSNU-History-v1.0.0.zip) | 场地、建筑、景观、早期总装与阶段模型 | 对照模型演进 |
| [Films · 471 MB](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/download/v1.0.0/JSNU-Films-v1.0.0.zip) | 原版、重制版和终剪版 MP4 | 单独观看或研究运镜 |

1. 在仓库根目录运行 `Get-FileHash .\JSNU-Scenes-v1.0.0.zip -Algorithm SHA256`，与[压缩包校验值](10_Delivery/SHA256SUMS.txt)比对。
2. 将各包中的 model 文件夹合并至仓库根目录下的 model。压缩包另含许可声明。勿覆盖自己编辑过的版本。
3. 用 Blender 打开 `03_Model/JSNU_Campus_TASK06_2.blend`。在 DAY 场景查看，使用小键盘 0 进入相机。单位为米，几何位置按网络资料估算。
4. 动画工程为同目录的 TASK07 与 TASK07_2。音轨与标题卡从 09_Animations 的 Assets、Storyboard、Audio 相对加载。用「文件 → 外部数据 → 报告缺失文件」检查引用。独立材质库位于 05_Materials/TASK06，可通过 Append 追加。

Git 内有 94 份 Blender 文件，附件补齐 15 份，共 109 份。完整清单含[逐文件大小与 SHA-256](10_Delivery/assets.json)。使用 Python 3.10+ 在仓库根目录执行 `python model/10_Delivery/verify.py`，验证 Git 内及已解压的模型资源。加 `--all` 要求全部附件到位。

| 路径 | 用途 |
|---|---|
| 00_Reference | 来源与建筑判读索引。原始照片、VR、底图、高程样本不公开 |
| 01_Site · 02_Buildings | 总平面、功能分区与建筑清单 |
| 03_Model · 05_Materials | 分栋建筑、总装、景观、程序化材质 |
| 06_Scripts | 各阶段制作脚本。历史重建需自备获授权资料、字体及相关工具 |
| 08_Renders · 09_Animations | 14 张原始效果图、动画素材、音频、剪辑脚本和时间轴 |
| 10_Delivery | 发布清单与校验工具 |

公开副本保留原模型的地形与建筑细节，移除了隐藏的 Esri 影像、原始 DEM 参考网格与本机追加路径。既有工程内的来源记录和部分说明保留原制作阶段的文件名。无权公开的参考资料仅列索引。参见[第三方声明](../THIRD_PARTY_NOTICES.md)。
