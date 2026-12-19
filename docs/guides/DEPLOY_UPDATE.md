# 更新与回滚

[自动部署工作流](../../.github/workflows/pages.yml)在 main 收到 web/ 下的变更时启动。只修改模型、文档或工作流不发布。需要手动部署时，打开 [Actions](https://github.com/svananuanuan/JSNU-Digital-Campus/actions/workflows/pages.yml)，选择 Run workflow 和 main。Pages 的 Source 应为 GitHub Actions。

1. 在 web 目录执行 `npm ci`、`npm run typecheck`、`npm run build`、`npm run verify`。静态资源变更后，用 `node scripts/manifest.mjs` 生成摘要并人工复核资源差异。不得单纯为了让失败检查通过而刷新清单。
2. 用 `npm run preview -- --base /JSNU-Digital-Campus/` 在本机检查项目子路径。Vite base 使用 ./，资源 URL 应从 BASE_URL 或相对地址解析。
3. 提交相关文件并合并到 main。在 Actions 查看 build 与 deploy。构建仅有代码读取权限，部署使用 pages:write 和 id-token:write。无需长期令牌，新增私密配置应由 GitHub Secrets 提供，禁止写进前端包。
4. 构建失败将跳过部署，保留上一版。部署后用无登录窗口刷新首页，测试进入校园、影片、搜索及导航。Pages 控制响应头和缓存，检查网络面板中的 HTTPS、内容类型和 404。更换同名大型资源时请使用新文件名，并同步修改引用。
5. 回退单次网站提交时使用 `git revert <提交号>`。混合变更可在干净的分支执行 `git restore --source=<稳定提交号> -- web`，测试后提交，合并至 main 即可重新部署。禁止强推，不要改动已发布标签。

## 容量监控

[Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)规定发布内容不超过 1 GB，月流量软限 100 GB，部署限时 10 分钟。避免频繁改写大型二进制。标准公共仓库托管运行器[免 Actions 分钟费](https://docs.github.com/en/billing/concepts/product-billing/github-actions)。[Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)每个附件小于 2 GiB，每版至多 1,000 个附件。GitHub Free 的 [LFS](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)含 10 GiB 存储和每月 10 GiB 下载量，[单文件限 2 GB](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)。本版本不通过 LFS 分发大文件。
