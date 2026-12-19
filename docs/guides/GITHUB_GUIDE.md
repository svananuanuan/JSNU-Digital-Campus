# 从克隆到提交

仓库使用 main，模型与应用共享历史。匿名浏览可从 [web](https://github.com/svananuanuan/JSNU-Digital-Campus/tree/main/web)、[model](https://github.com/svananuanuan/JSNU-Digital-Campus/tree/main/model) 和 [Release](https://github.com/svananuanuan/JSNU-Digital-Campus/releases/tag/v1.0.0) 开始。

```sh
git clone https://github.com/svananuanuan/JSNU-Digital-Campus.git
cd JSNU-Digital-Campus
git switch -c update-campus
```

仅体验网页无需下载 Release。建模请按[打开说明](../../model/README.md)解压附件。二进制附件独立于 Git，直接 Clone 不会下载它们。不要将 web/public 转成 LFS 指针。提交前检查 git status、git diff 及 git diff --cached，确认没有参考原件、私人路径、凭据或缓存。

维护者可在当前仓库推送分支并向 main 创建 PR。已有历史应通过新提交修订。新版本应使用新标签，生成独立附件、更新 SHA-256 和下载说明，再核对 Release 的文件名、大小和摘要。保留原版本及已发布资产。

项目按[双许可范围](../../THIRD_PARTY_NOTICES.md)接受贡献，问题反馈请附复现步骤及浏览器版本。
