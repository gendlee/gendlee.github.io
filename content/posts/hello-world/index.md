---
title: "欢迎来到我的博客"
date: 2026-12-29T22:44:05+08:00
draft: false
slug: "hello-world"
tags: ["Hugo", "PaperMod"]
categories: ["站点公告"]
summary: "全新的写作与发布流程已经就绪。"
showToc: true
TocOpen: false
---

这个博客使用 **Hugo + PaperMod** 构建，并由 GitHub Actions 自动部署到 GitHub Pages。

## 写作与发布

日常文章在 Notion 中完成，随后导出为 Markdown 和图片。把导出文件或 ZIP 放进项目根目录的 `inbox/`，运行发布脚本即可完成图片归档、路径转换、文章检查和发布。

## 本地预览

发布前可以在项目根目录运行：

```powershell
hugo server -D
```

然后打开 <http://localhost:1313> 检查文章、目录、图片与代码块。
