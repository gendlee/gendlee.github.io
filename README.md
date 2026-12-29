# gendlee 的 Hugo 博客

这是一个完全免费、尽量自动化的个人博客：Notion 负责写作和导出 Markdown，Hugo + PaperMod 负责生成静态站点，Python 脚本负责整理文章和发布前检查，GitHub Actions 负责自动构建和发布到 GitHub Pages。

线上地址：<https://gendlee.github.io/>  
仓库地址：<https://github.com/gendlee/gendlee.github.io>

## 目录结构

```text
.
├── .github/workflows/deploy.yml   # 检查、构建并部署到 GitHub Pages
├── archetypes/posts.md            # 手工新建文章的模板
├── content/
│   ├── about.md
│   └── posts/
│       └── hello-world/
│           ├── index.md
│           └── images/           # 该文章自己的图片
├── inbox/                         # 放入 Notion 导出，内容不提交到 Git
├── scripts/
│   ├── bloglib.py                 # 共用的 Markdown/Front Matter 功能
│   ├── check_posts.py             # 发布前检查
│   ├── import_notion.py           # Notion 导出归档
│   ├── install-hugo.ps1           # 下载并校验便携版 Hugo
│   ├── preview.ps1                # 本地预览
│   ├── publish.ps1                # 一键整理、检查、提交、推送
│   └── setup.ps1                  # 初始化 PaperMod 子模块
├── static/
├── themes/PaperMod               # Git 子模块，固定到指定提交
└── hugo.yaml
```

每篇文章是一个 Hugo leaf bundle。正文固定叫 `index.md`，图片放在同目录的 `images/` 中，Markdown 使用 `images/example.png` 这样的相对路径。这样文章迁移或删除时，其图片也会一起保留或删除。

## 一次性准备

本机需要 Git 和 Python 3（3.8 或更高版本）。Hugo 无需手工安装：`preview.ps1` 或 `setup.ps1` 首次运行时会下载官方 64 位 Windows 便携版 Hugo 0.173.2 到被 Git 忽略的 `.tools/hugo/`，校验 SHA-256 后直接使用；如果全局已经安装 Hugo，则优先使用全局版本。GitHub Actions 同样固定使用 Hugo 0.173.2，避免构建结果随时间漂移。

进入仓库后，先获取主题：

```powershell
git submodule update --init --recursive
```

也可以运行 `\.\scripts\setup.ps1`，它会初始化主题并检查 Hugo 是否已安装。

首次推送到 GitHub 前，在仓库的 **Settings → Pages → Build and deployment → Source** 中选择 **GitHub Actions**。工作流已经声明 `pages: write` 和 `id-token: write` 权限，不需要额外购买服务或配置访问令牌。

如果当前目录还没有关联远程仓库，执行：

```powershell
git remote add origin https://github.com/gendlee/gendlee.github.io.git
git push -u origin main
```

## 日常写作与一键发布

1. 在 Notion 页面右上角选择 **Export → Markdown & CSV**，下载 ZIP。单篇文章也可以只导出 Markdown 和图片目录。
2. 把 ZIP、导出的 Markdown 文件，或解压后的整个目录放进 `inbox/`。可以一次放多篇。
3. 在项目根目录运行：

```powershell
.\scripts\publish.ps1 -Push
```

脚本会依次完成这些工作：

- 读取 `inbox/` 中的 Markdown/ZIP，安全解压 ZIP，拒绝包含 `..` 路径或符号链接的压缩包。
- 把 Notion 的页面标题转成文章 `title`，按标题生成可读 URL，并写入 `date`、`slug`、标签、分类等 Front Matter。
- 创建 `content/posts/<slug>/index.md`，删除正文开头重复的 H1 标题。
- 复制每张本地图片到 `content/posts/<slug>/images/`，校验图片文件头，并把 Markdown/HTML 中的引用改写成短而稳定的相对路径。
- 运行严格检查：必填字段、日期、Markdown 围栏、错误图片引用、图片是否存在、URL 是否重复，以及是否仍有草稿。
- 检查全部通过后，把原始导出移动到 `inbox/_processed/` 留档。`inbox/` 已被 Git 忽略，原始导出不会进入线上仓库。
- 提交 `content/posts` 并推送到当前 Git 分支；随后 GitHub Actions 自动构建和部署。

不带 `-Push` 时，脚本只整理和检查，不会提交或推送：

```powershell
.\scripts\publish.ps1
```

如果同名文章已经存在且内容发生变化，导入器默认拒绝覆盖，防止手写修改被误删。确认需要以导出内容替换时使用：

```powershell
.\scripts\publish.ps1 -Push -Force
```

## 本地预览与手动导入

`preview.ps1` 会先检查 `inbox/`；如果发现待处理导出，会自动导入 `content/posts/`（标记为 `draft: false`，但不会提交或推送），把原始导出移入 `inbox/_processed/`，然后启动服务器。因此以后可以直接运行预览脚本，不必先单独执行导入命令。

Hugo 是真实站点构建工具。发布前建议检查一次：

```powershell
.\scripts\preview.ps1 -IncludeDrafts
```

等价于在项目根目录运行 `hugo server -D`，然后在浏览器打开 <http://localhost:1313>。重点查看文章、图片、目录、代码块和移动端排版。

只想整理或导入草稿时，可以直接使用 Python：

```powershell
# 默认把文章标记为 draft: true，便于先本地检查
python scripts/import_notion.py inbox/文章导出.zip

# 指定日期、URL 和发布状态；--slug 仅适用于处理单篇 Markdown
python scripts/import_notion.py inbox/文章导出.md --date 2026-12-29 --slug my-article --publish

# 手工编写文章
hugo new content posts/my-new-post/index.md
```

`import_notion.py` 支持 `--tags`、`--categories`（英文逗号分隔）、`--draft`、`--publish`、`--force` 和 `--date`。不带 `--publish` 或 `--draft` 时，已有 Front Matter 的 `draft` 值会保留；没有该字段时默认作为草稿，避免意外发布未检查内容。

### Notion 数据库属性

从 Notion 数据库导出的 Markdown 有时会在标题后附带一段属性文本：

```text
date: 2021/10/14
summary: 文章摘要
status: Published
tags: 算法
type: Post
slug: lru
category: CS基础
```

当这类属性块出现在正文开头时，导入器会自动完成转换并从正文删除：`date` 转为 ISO 日期，`summary` 转为摘要，`status: Published` 转为 `draft: false`（其他状态作为草稿），`tags` 和 `category` 转为列表，`slug` 决定文章 URL。`type: Post` 等 Notion 内部字段不会出现在最终页面中。

### 手工写 Front Matter

```yaml
---
title: "文章标题"
date: 2026-12-29T20:00:00+08:00
draft: false
slug: "article-url"
tags: ["Hugo", "工程"]
categories: ["教程"]
summary: "文章摘要"
showToc: true
TocOpen: false
---
```

正文中的本地图片写成 `![图片说明](images/diagram.png)`。引用的文件必须位于当前文章的 `images/` 内。放在 `static/` 中的全站资源可以用 `/images/logo.png` 引用。外链图片会被检查器给出警告，因为离线检查无法保证它以后仍然有效；严格发布模式会拒绝外链图片。

## 单独运行检查

```powershell
# 本地检查：错误会阻止命令，草稿和外部图片只显示警告
python scripts/check_posts.py

# 与 GitHub Actions 相同的发布门槛
python scripts/check_posts.py --strict
```

检查器不依赖 PyYAML 等第三方包。它检查 Front Matter、`title`、`date`、草稿状态、重复 URL、未闭合代码围栏、明显错误的图片语法、图片路径越界、缺失/损坏/伪装扩展名的图片。为了让 Notion 导出的提示块（如 aside 标签）和原生 HTML 正常显示，Hugo 已允许渲染原始 HTML；只应导入你信任的导出内容。

## GitHub Actions 如何工作

向 `main` 推送或在 Actions 页面手动触发工作流时：

1. `actions/checkout` 递归检出仓库和 PaperMod 子模块。
2. 运行 `python3 scripts/check_posts.py --strict`；任何错误、警告或草稿都会停止发布。
3. `actions/configure-pages` 配置 Pages 地址。
4. 从 Hugo 官方 GitHub Release 安装固定版本的 Hugo。
5. 运行 `hugo build --gc --minify` 生成 `public/`。
6. 上传 Pages artifact，由 `actions/deploy-pages` 部署到 <https://gendlee.github.io/>。

构建产物 `public/` 和 Hugo 缓存不进入 Git。GitHub-hosted runner、GitHub Actions、GitHub Pages、Hugo、PaperMod 和 Python 标准库均在本方案中免费使用。

## 处理边界

- 这是导出驱动的工作流，不调用 Notion API，也不需要安装 Notion 集成。
- Notion 的数据库视图、同步块、复杂多栏和部分嵌入内容在 Markdown 导出时可能退化；导出后应以本地预览为准。
- Notion 的 Callout、折叠块等富文本可能变成普通引用或文本。此类页面发布前应人工检查一次。
- 图片归档名按文章内首次出现顺序生成，例如 `01-architecture.png`。同一张源图被多次引用时只归档一次。
- 原始导出会留在本机 `inbox/_processed/`。需要找回时可以从那里重新导入，但 Git 只保存整理后的文章和图片。
- 发布脚本不会修改网站模板、配置或正文以外的代码；首次建立本方案后，日常发布通常只需要 `.\.\scripts\publish.ps1 -Push`。

## 常见问题

**提示找不到 PaperMod 或 `theme.toml`**  
运行 `git submodule update --init --recursive`，确认 `themes/PaperMod` 不为空。

**提示 `hugo` 不是内部或外部命令**  
直接运行 `.\scripts\preview.ps1 -IncludeDrafts` 或 `.\scripts\setup.ps1`，脚本会自动下载便携版到 `.tools/hugo/`，不需要修改系统 PATH 或重新打开终端。若自动下载失败，请检查 github.com 的网络连接。

**提示 `Branch "main" is not allowed to deploy to github-pages`**  
打开 **Settings → Environments → github-pages**，在 **Deployment branches and tags** 中删除旧的 `master` 自定义规则，添加 `main`。如果只有 `main` 一个规则，也可以选择 **Protected branches**，但要先确保 `main` 已启用分支保护。保存后，在 Actions 页面重新运行失败的部署。

**`git push` 失败**  
确认已经登录 GitHub、远程地址正确，并且对 `gendlee/gendlee.github.io` 有推送权限。`gh` 不是必需工具。

**文章导入后没有出现在首页**  
默认导入状态是草稿。发布时使用 `.\.\scripts\publish.ps1 -Push`，它会把新导入文章标记为可发布；手工导入时加 `--publish`。

**Pages 显示 404 或没有触发部署**  
确认仓库 Settings → Pages 的 Source 是 **GitHub Actions**，并检查 Actions 中 `Build and deploy Hugo site` 工作流是否成功。
