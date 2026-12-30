# zion 的 Hugo 博客

博客地址：<https://gendlee.github.io/>  
源码仓库：<https://github.com/gendlee/gendlee.github.io>

写作在 Notion 中完成。把 Notion 导出的 Markdown 放进项目后，本地脚本会整理文章和图片，Hugo 生成网站，GitHub Actions 自动部署。

## 如何使用

Windows 使用 PowerShell，macOS 使用“终端（Terminal）”。日常只需要记住下面三件事：

| 用途 | Windows PowerShell | macOS 终端 |
| --- | --- | --- |
| 第一次使用：准备主题和 Hugo | `.\scripts\setup.ps1` | `bash scripts/setup.sh` |
| 写完后先在本地看效果 | `.\scripts\preview.ps1 -IncludeDrafts` | `bash scripts/preview.sh --include-drafts` |
| 确认无误后发布到线上 | `.\scripts\publish.ps1 -Push` | `bash scripts/publish.sh --push` |

### 第一次使用

第一次在新电脑上使用时，按顺序做一次下面的准备。

1. 打开终端并进入博客项目目录。

   **Windows PowerShell：**

   ~~~powershell
   cd E:\AI\github博客方案
   ~~~

   **macOS 终端：**

   ~~~bash
   cd ~/github博客方案
   ~~~

   如果 Mac 上还没有项目，可在安装 Git 后先克隆：

   ~~~bash
   git clone --recurse-submodules git@github.com:gendlee/gendlee.github.io.git ~/github博客方案
   cd ~/github博客方案
   ~~~

2. 准备 PaperMod 主题和 Hugo。

   **Windows PowerShell：**

   ~~~powershell
   .\scripts\setup.ps1
   ~~~

   这个命令会自动下载 PaperMod 主题和便携版 Hugo，不需要手动配置环境变量，也不需要重新打开终端。

   **macOS 终端：**

   macOS 需要提前安装 Hugo 和 Python 3。先安装 Homebrew（<https://brew.sh/>），再执行：

   ~~~bash
   brew install git python hugo
   bash scripts/setup.sh
   ~~~

   已经安装过这些工具时可以跳过 `brew install`。`setup.sh` 会初始化 PaperMod 主题，并检查 Git、Python 3 和 Hugo 是否可用。

3. 在 GitHub 仓库中确认两项设置：

   - **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
   - **Settings → Environments → github-pages → Deployment branches and tags** 中只允许分支 **main**。

4. 如果项目还没有连接 GitHub，执行（Windows PowerShell 和 macOS 终端相同）：

   ~~~bash
   git remote add origin git@github.com:gendlee/gendlee.github.io.git
   git push -u origin main
   ~~~

   已经连接过 GitHub 的项目不需要重复这一步。

### 每次写文章并发布

每次新增文章，按下面五步操作。

**第 1 步：从 Notion 导出**

在 Notion 页面右上角选择：

**Export → Markdown & CSV**

下载后会得到一个 ZIP 文件。一篇文章对应一个 ZIP。

**第 2 步：把 ZIP 放进 inbox**

把本次要发布的一个或多个 ZIP 全部放进：

~~~text
inbox/
~~~

不需要解压，文件名也不需要修改。

**第 3 步：在本地预览**

运行：

**Windows PowerShell：**

~~~powershell
.\scripts\preview.ps1 -IncludeDrafts
~~~

**macOS 终端：**

~~~bash
bash scripts/preview.sh --include-drafts
~~~

脚本会自动完成这些准备：

- 解压 inbox 里的 ZIP。
- 把 Notion 属性转换成 Hugo 文章信息。
- 把图片整理到每篇文章自己的 images 目录。
- 把 Markdown 和图片生成为 content/posts/文章地址/。
- 把原始 ZIP 移到 inbox/_processed/ 留档。
- 启动本地网站。

看到“本地预览”后，用浏览器打开：

<http://localhost:1313>

检查标题、正文、目录、图片、代码块和手机排版。检查完成后，在终端中按 **Ctrl+C** 停止预览。

**第 4 步：一键发布**

确认文章没有问题后运行：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Push
~~~

**macOS 终端：**

~~~bash
bash scripts/publish.sh --push
~~~

脚本会自动完成：

1. 导入 inbox 中尚未处理的内容。
2. 检查文章标题、日期、图片和重复 URL。
3. 把通过检查的文章提交到 Git。
4. 推送到 GitHub 的 main 分支。

**第 5 步：确认线上结果**

打开 GitHub Actions 页面：

<https://github.com/gendlee/gendlee.github.io/actions>

等待 **Build and deploy Hugo site** 显示绿色成功，然后打开：

<https://gendlee.github.io/>

确认线上文章和图片正常显示。

### 常用操作

| 我想做什么 | Windows PowerShell | macOS 终端 |
| --- | --- | --- |
| 第一次准备环境 | `.\scripts\setup.ps1` | `bash scripts/setup.sh` |
| 从 inbox 导入并本地预览 | `.\scripts\preview.ps1 -IncludeDrafts` | `bash scripts/preview.sh --include-drafts` |
| 导入、检查、提交并推送 | `.\scripts\publish.ps1 -Push` | `bash scripts/publish.sh --push` |
| 只导入和检查，不提交、不推送 | `.\scripts\publish.ps1` | `bash scripts/publish.sh` |
| 重新导出后覆盖已有文章 | `.\scripts\publish.ps1 -Push -Force` | `bash scripts/publish.sh --push --force` |
| 只检查已有文章 | `python scripts\check_posts.py --strict` | `python3 scripts/check_posts.py --strict` |

### 更新已经发布过的文章

如果 Notion 导出更新了同一篇文章，导入器默认不会覆盖已有内容，防止误删手工修改。

确认要用新的导出完整替换旧文章时运行：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Force
~~~

先本地检查，确认无误后再运行：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Push
~~~

也可以直接覆盖并发布：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Push -Force
~~~

**macOS 终端：**

~~~bash
# 只导入和检查，不提交、不推送
bash scripts/publish.sh --force

# 导入、检查、提交并推送
bash scripts/publish.sh --push

# 直接覆盖并发布
bash scripts/publish.sh --push --force
~~~

### 发布前必须知道

- **不要只把文件放进 inbox 后执行普通 git push。** inbox 是本地处理区，不会直接进入网站。Windows 请运行 `.\scripts\publish.ps1 -Push`，macOS 请运行 `bash scripts/publish.sh --push`。
- 可以一次把一个或多个 Notion ZIP 放进 inbox，批量导入支持一次多篇。
- 内容完全相同的重复 ZIP 会自动跳过；不同文章使用了同一个 slug 时会报错。
- 预览命令会把新文章标记为可发布，但不会提交或推送。只有运行带 `-Push`（Windows）或 `--push`（macOS）的命令才会更新线上网站。
- 推送完成后需要等待 GitHub Actions 完成部署，通常不会立刻出现在线上。

## 附录：详细说明

下面内容用于了解原理、手动操作和排查问题。日常写作不需要全部记住。

### 目录结构

~~~text
.
├── .github/workflows/deploy.yml   # 检查、构建并部署到 GitHub Pages
├── archetypes/posts.md            # 手工新建文章的模板
├── content/
│   ├── about.md
│   └── posts/
│       └── hello-world/
│           ├── index.md
│           └── images/           # 该文章自己的图片
├── inbox/                         # 待处理的 Notion 导出，不提交到 Git
│   └── _processed/                # 已处理的原始导出，本地留档
├── scripts/
│   ├── bloglib.py                 # 共用的 Markdown 和 Front Matter 功能
│   ├── check_posts.py             # 发布前检查
│   ├── import_notion.py           # Notion 导出归档
│   ├── install-hugo.ps1           # 下载并校验便携版 Hugo
│   ├── preview.sh                 # macOS：自动导入并启动本地预览
│   ├── preview.ps1                # 自动导入并启动本地预览
│   ├── publish.sh                 # macOS：一键整理、检查、提交、推送
│   ├── publish.ps1                # 一键整理、检查、提交、推送
│   ├── setup.sh                   # macOS：检查环境并初始化主题
│   └── setup.ps1                  # 初始化主题和 Hugo
├── tests/                         # 自动化测试
├── static/
├── themes/PaperMod               # Git 子模块，固定到指定提交
└── hugo.yaml
~~~

每篇文章是一个 Hugo leaf bundle。正文固定叫 index.md，图片放在同目录的 images/ 中，Markdown 使用 images/example.png 这样的相对路径。文章迁移或删除时，图片会一起移动或删除。

### 第一次使用需要安装什么

本机需要 Git 和 Python 3，推荐 Python 3.8 或更高版本。

**Windows：** Hugo 无需手工安装。`preview.ps1` 或 `setup.ps1` 第一次运行时会下载官方 64 位 Windows 便携版 Hugo 0.173.2 到被 Git 忽略的 `.tools/hugo/`，校验 SHA-256 后直接使用。如果电脑已经安装全局 Hugo，则优先使用全局版本。

**macOS：** 需要安装 Hugo。推荐先安装 Homebrew，再运行：

~~~bash
brew install git python hugo
~~~

`setup.sh` 和 `preview.sh` 会使用 PATH 中的 `hugo`；未找到时会提示安装方法。安装完成后可用 `hugo version` 查看版本。

GitHub Actions 固定使用 Hugo 0.173.2，本地建议安装相同版本后再发布。

### 一键发布具体做了什么

运行 Windows 的 `.\scripts\publish.ps1 -Push` 或 macOS 的 `bash scripts/publish.sh --push` 时，脚本会：

- 读取 inbox 中的 Markdown 文件和 ZIP，一次可以处理多篇。
- 安全解压 ZIP，拒绝包含越界路径或符号链接的压缩包。
- 识别文章开头的 Notion 数据库属性，并转换成标准 Hugo Front Matter。
- 删除正文开头与标题重复的 H1。
- 把图片复制到 content/posts/<slug>/images/，校验文件头，并改写图片引用。
- 检查标题、日期、草稿状态、重复 URL、代码围栏、错误图片引用和缺失图片。
- 把通过检查的内容提交并推送到当前 main 分支。
- 把原始导出移动到 inbox/_processed/ 留档。

### Notion 数据库属性的自动处理

从 Notion 数据库导出的 Markdown 可能在标题后带有下面这段文本：

~~~text
date: 2021/10/14
summary: LRU（Least Recently Used)，最近最少使用原则算法浅析。
status: Published
tags: 算法
type: Post
slug: lru
category: CS基础
~~~

当这段固定属性出现在正文开头时，导入器会自动转换并从正文删除：

| Notion 属性 | 生成的 Hugo 配置 |
| --- | --- |
| `date: 2021/10/14` | `date: 2021-10-14` |
| `summary` | `summary` |
| `status: Published` | `draft: false` |
| `tags: 算法` | `tags: ["算法"]` |
| `category: CS基础` | `categories: ["CS基础"]` |
| `slug: lru` | `slug: "lru"` |
| `type: Post` | 删除，不显示在正文中 |

其他 status 会作为草稿处理。tags 和分类支持用逗号、中文逗号、顿号或分号分隔多个值。

### 本地预览的工作原理

`preview.ps1`（Windows）和 `preview.sh`（macOS）会先检查 inbox。如果发现待处理导出，会自动导入 content/posts，把原始文件移入 inbox/_processed，然后启动服务器。

等价的手动预览命令是：

~~~bash
hugo server -D
~~~

本地地址固定为：

<http://localhost:1313>

### 手动导入与草稿

如果不想立即把文章标记为可发布，可以直接调用 Python 导入器：

**Windows PowerShell：**

~~~powershell
# 默认按草稿导入，便于继续检查
python scripts/import_notion.py inbox/文章导出.zip

# 指定日期和 URL 后直接发布
python scripts/import_notion.py inbox/文章导出.md --date 2026-12-29 --slug my-article --publish

# 使用数据库属性中的日期、slug、标签和分类
python scripts/import_notion.py inbox/文章导出.zip --publish
~~~

**macOS 终端：**

~~~bash
# 默认按草稿导入，便于继续检查
python3 scripts/import_notion.py inbox/文章导出.zip

# 指定日期和 URL 后直接发布
python3 scripts/import_notion.py inbox/文章导出.md --date 2026-12-29 --slug my-article --publish

# 使用数据库属性中的日期、slug、标签和分类
python3 scripts/import_notion.py inbox/文章导出.zip --publish
~~~

导入器支持 `--tags`、`--categories`、`--draft`、`--publish`、`--force` 和 `--date`。

### 手工写 Front Matter

~~~yaml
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
~~~

正文中的本地图片写成：

~~~markdown
![图片说明](images/diagram.png)
~~~

引用的文件必须位于当前文章的 images 目录。全站共用图片放在 static/，使用 /images/logo.png 引用。外链图片会被检查器警告，严格发布模式会拒绝外链图片。

### 单独运行检查

**Windows PowerShell：**

~~~powershell
# 本地检查：错误会阻止命令，草稿和外部图片只显示警告
python scripts\check_posts.py

# 与 GitHub Actions 相同的发布门槛
python scripts\check_posts.py --strict
~~~

**macOS 终端：**

~~~bash
# 本地检查：错误会阻止命令，草稿和外部图片只显示警告
python3 scripts/check_posts.py

# 与 GitHub Actions 相同的发布门槛
python3 scripts/check_posts.py --strict
~~~

检查器不依赖 PyYAML 等第三方包。它会检查：

- Front Matter 和必填字段。
- 日期是否有效。
- 是否仍有草稿。
- 是否存在重复文章 URL。
- Markdown 代码围栏是否闭合。
- 图片 Markdown 语法和路径是否合法。
- 图片是否存在、是否为空或损坏、扩展名是否与实际格式一致。

为了让 Notion 导出的提示块和原生 HTML 正常显示，Hugo 已允许渲染原始 HTML。因此只应导入你信任的导出内容。

### 更换主题

当前主题在 hugo.yaml 中配置：

~~~yaml
theme:
  - PaperMod
~~~

主题文件位于 themes/PaperMod，它是 Git 子模块。

只调整 PaperMod 外观时，建议在项目根目录新增覆盖文件，不要直接修改主题子模块：

~~~text
assets/css/extended/custom.css   # 自定义 CSS
layouts/                          # 覆盖模板
static/                           # 图片、字体等静态资源
~~~

更换其他主题时，先把主题加入 themes，例如：

~~~bash
git submodule add https://github.com/主题作者/主题仓库.git themes/NewTheme
~~~

然后修改 hugo.yaml：

~~~yaml
theme:
  - NewTheme
~~~

当前 hugo.yaml 中有不少 PaperMod 专用参数，例如 homeInfoParams、socialIcons 和 ShowToc。换主题后要参考新主题文档调整这些配置，并运行本地预览确认效果。

### GitHub Actions 如何工作

向 main 推送或在 Actions 页面手动触发工作流时：

1. 检出仓库和 PaperMod 子模块。
2. 运行严格文章检查。
3. 配置 GitHub Pages。
4. 安装固定版本 Hugo。
5. 运行 `hugo build --gc --minify` 生成 public/。
6. 上传 Pages artifact，并部署到 GitHub Pages。

public/、Hugo 缓存和 .tools/ 不进入 Git。

### 处理边界

- 这是导出驱动的工作流，不调用 Notion API，也不需要安装 Notion 集成。
- Notion 的数据库视图、同步块、复杂多栏和部分嵌入内容在 Markdown 导出时可能退化。
- 提示块、折叠块等富文本发布前应在本地预览中检查。
- 图片归档名按文章内首次出现顺序生成，例如 01-architecture.png。同一张源图被多次引用时只归档一次。
- 原始导出会留在本机 inbox/_processed/，Git 只保存整理后的文章和图片。
- 日常发布在 Windows 上只需要 `.\scripts\publish.ps1 -Push`，在 macOS 上只需要 `bash scripts/publish.sh --push`。

### 常见问题

**本地提示找不到 Hugo**  
Windows 直接运行 `.\scripts\preview.ps1 -IncludeDrafts` 或 `.\scripts\setup.ps1`，脚本会自动下载便携版 Hugo，不需要修改系统 PATH。

macOS 先运行 `brew install hugo`（Git 和 Python 可用 `brew install git python` 安装），重新打开终端后再运行 `bash scripts/setup.sh`。

**本地提示找不到 PaperMod 或 theme.toml**  
运行：

~~~powershell
git submodule update --init --recursive
~~~

**inbox 放进文章后本地还是看不到**  
Windows 重新运行 `.\scripts\preview.ps1 -IncludeDrafts`，macOS 重新运行 `bash scripts/preview.sh --include-drafts`。它们会先导入 inbox，再启动网站。打开 <http://localhost:1313> 查看。

**远程仓库或线上博客没有新文章**  
通常是只执行了普通 git push，没有提交整理后的 content/posts。运行：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Push
~~~

**macOS 终端：**

~~~bash
bash scripts/publish.sh --push
~~~

这个命令会检查并推送已有本地提交，也会处理 inbox 中尚未导入的内容。

**同一篇文章重新导出后提示已存在**  
确认要用新导出完整替换旧文章时运行：

**Windows PowerShell：**

~~~powershell
.\scripts\publish.ps1 -Push -Force
~~~

**macOS 终端：**

~~~bash
bash scripts/publish.sh --push --force
~~~

**提示 Branch "main" is not allowed to deploy to github-pages**  
打开 **Settings → Environments → github-pages**，在 **Deployment branches and tags** 中删除旧的 master 规则，添加 main。保存后重新运行失败的 Actions。

**提示 git push 失败**  
确认已经登录 GitHub、远程地址正确，并且对 gendlee/gendlee.github.io 有推送权限。项目使用 SSH：

~~~bash
git remote -v
~~~

正常应显示：

~~~text
origin  git@github.com:gendlee/gendlee.github.io.git
~~~

**Pages 显示 404 或没有触发部署**  
确认仓库 Settings → Pages 的 Source 是 GitHub Actions，并检查 Actions 中 Build and deploy Hugo site 是否成功。

**Hugo 自动下载失败（Windows）**

检查电脑能否访问 github.com。也可以手动安装 Hugo 0.173.2 或更高版本并加入 PATH，脚本会优先使用全局 Hugo。

**macOS 提示 Permission denied 或 bash: command not found**

确认命令是在项目根目录执行，并使用 `bash scripts/setup.sh`、`bash scripts/preview.sh --include-drafts`、`bash scripts/publish.sh --push`。如果提示找不到 `bash`，检查系统环境或重新打开终端。
