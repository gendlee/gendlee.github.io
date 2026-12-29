---
title: "0008 如何为静态博客添加评论功能？"
date: 2022-05-08
draft: false
slug: "blog-comment"
tags: ["notablog"]
categories: ["CS基础"]
summary: "通过开源工具 utterances为github.io的静态博客增加评论功能"
showToc: true
TocOpen: false
---

# 1、如何白嫖一个静态博客系统

众所周知，在github中可以创建自己的静态博客，其原理是用户自行上传自己的静态博客资源到：`你的github名称/github.io`，即可实现静态博客的访问。

为了实现优美的排版，开源作者 @**dragonman225**实现了Notion排版自动生成静态资源，上传到github.io项目中就可以访问了。具体操作方法我的第一个博客（搬运上面作者的）详见：

- [*0001 How I Build This*](https://app.notion.com/p/0001-How-I-build-this-64f89f053f6b4d8f83ce7ac99a143beb?pvs=21)

但是静态博客（也就是静态页面）存在一个问题：阅读者无法留下痕迹，实现与作者的沟通交流。

那么，我们如何为这个静态博客增加评论功能呢？

# 2、如何白嫖一个评论系统

开源的世界里不乏各种奇人，只有你想不到，没有他们做不到！

开源作者@[**jdanyow**](https://github.com/jdanyow)提出了一个清奇的想法：

<aside>
🧠 github的每个项目都有一个 Issues 栏目，只要是github用户都可以在该栏目提issues（提bug或提建议），该区域作者与读者之间可以进行交流。因此这个栏目本质上就是一个评论系统，如果将Issues 评论的API接口拉取并集成到静态页面中，不就白嫖一个评论系统！？

</aside>

于是，一个名叫[**utterances**](https://github.com/utterance)的开源项目就问世了。

## 2.1 utterances的特点

- 开源：[https://github.com/utterance](https://github.com/utterance)
- 没有跟踪，没有广告，永远免费
- 没有锁定。存储在 GitHub Issues中的所有数据。
- [使用Primer](http://primer.style/)进行样式化，这是为 GitHub 提供支持的 css 工具包。
- dark主题。
- 轻量级。不需要字体下载、JavaScript 框架或 polyfill。

## 2.2 工作机制

当utterances加载的时候，github的issue搜索API用于寻找基于页面的URL、路径名或标题的相关问题。如果没有搜到问题也没关系，作者提供了一个工具[**utterance-bot**](https://github.com/utterances-bot)来为第一个评论的人自动创建一个issue，反映到博客视觉上就是有一个评论输入框，因为没有issue是不会有评论交互的。

用户要评论的话，必须先授权 [**utterances app**](https://github.com/apps/utterances) 代替用户发布，使用的是github的授权OAuth应用程序。授权时会跳转到时授权页面，授权完成即可评论。

## **2.3 怎么来创建这个issue**

通常的做法是直接使用github.io项目的issue栏目，比如我的是：

[Issues · gendlee/gendlee.github.io](https://github.com/gendlee/gendlee.github.io/issues)

issue所在项目repo的选择有三点要求：

- 必须是public的项目，不能是私有项目的。
- 必须要先将 [**utterances app**](https://github.com/apps/utterances)  安装到到该repo上，进入该链接后点击 install，可以全部repo都授权安装，也可以只授权要使用issue栏目所在的repo。安装完成用户才能正常评论。
- 如果你的 repo 是一个 fork项目，请到设置中确认issue功能是打开的。

以上操作完成后，将下面代码拷贝到你的html文件中，通常放到文章末尾的地方，就能在你的页面中出现评论的交互。由于这个是一个固定的代码，因此我将它放在文件`comment.script`中，其中代码为：

```html
<script src="https://utteranc.es/client.js"
        repo="gendlee/gendlee.github.io"
        issue-term="pathname"
        theme="github-light"
        crossorigin="anonymous"
        async>
</script>
```

其中 `repo="gendlee/gendlee.github.io"`为你的issue所在的repo地址。

**详细设置步骤进入以下地址**：

[utterances](https://utteranc.es/)

## 2.4 自动化为静态博客加评论功能代码

如果是用notablog开源工具生成的博客，每次生成都会覆盖式更新，手动添加的评论脚本就会丢失（notablog作者尚未实现这一功能，将来应该会有，可关注我给作者提的issue：https://github.com/dragonman225/notablog/issues/37）。

为了自动为每个博客的html文件加评论代码，我写了一个Python工具`addComment.py`自动化实现这一步骤供参考使用：

```python
import os

comment_scrpit = open('comment.script','r')
comment_scrpit_str = comment_scrpit.read()
keyword = '</article>'
keyword_before = '<span>Home</span>'
keyword_after_replace = '<span>回到主页</span>'

file_dir = '.\\public\\'

def file_name(file_dir):   
    my_blog_files=[]   
    for root, dirs, files in os.walk(file_dir):  
        for file in files:  
            if os.path.splitext(file)[1] == '.html' and os.path.splitext(file)[0].startswith('0'):  
                my_blog_files.append(file)  
    return my_blog_files;

my_blog_files = file_name(file_dir)

print(my_blog_files)

def replace(file, old_content, new_content):
    content = read_file(file)
    content = content.replace(old_content, new_content)
    rewrite_file(file, content)

# 读文件内容
def read_file(file):
    with open(file, 'r', encoding='UTF-8') as f:
        read_all = f.read()
        f.close()

    return read_all

# 写内容到文件
def rewrite_file(file, data):
    with open(file, 'w', encoding='UTF-8') as f:
        f.write(data)
        f.close()

# 将Home换成回到主页
for blog_file_name in my_blog_files:
    file_path = file_dir+blog_file_name
    replace(file_path, keyword_before, keyword_after_replace)

# 文章尾部添加评论脚本
for blog_file_name in my_blog_files:
    file_path = file_dir+blog_file_name
    file = open(file_path,'r', encoding='utf-8')
    content = file.read()
    post = content.find(keyword)
    if post != -1:
        content = content[:post+len(keyword)]+comment_scrpit_str+content[post+len(keyword):]
        file = open(file_path,'w', encoding='utf-8')
        file.write(content)
        file.close()
```

文件存放路径：

- `comment.script`是需要添加的评论代码所在文件，放置在notablog开源项目的 `notablog-starter` 目录下。
- `addComment.py`同样放置在 `notablog-starter` 目录下。

这个脚本使用时需要注意特殊性：

- 由于我的博客html文件名（标题名）目前都是以0开头的，所以使用了`startswith('0')`，这里具体根据自己的名字规律去正则抓取。
- 使用notablog生成的博客html文件，在关键字`</article>`之后插入评论功能的代码，注意其他博客系统的区别。

# 3、关于Notablog的补充

在`Notion`中写好博客后，我发布的步骤如下：

- 在`notablog-starter/`  打开`config.json`，将url替换为你的Notion博客主页（列表）url（这一步通常一劳永逸，第一次添加完后边就不会再变了，除非你的`Notion`主页变化）
- 在`notablog-starter/` 内执行：`notablog generate .`
或
    - `win + R`打开`cmd`（以下是我的路径）：
    `notablog generate D:\code\[gendlee.io](http://gendlee.io/)\notablog-starter\.`
- 自动为所有博客添加评论功能代码：在`notablog-starter/` 内打开`Power Shell` 执行： `python addComment.py`
- 进入`notablog-starter/public/`  打开`index.html`预览生成的页面
- 在 `notablog-starter/public/` 中用push所有文件到你的github.io项目中，博客发布即完成。

 

# 4、效果展示

如下。

---
