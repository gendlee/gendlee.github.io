import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_posts  # noqa: E402
import import_notion  # noqa: E402
from bloglib import BlogError  # noqa: E402


PNG = b"\x89PNG\r\n\x1a\n" + b"small-test-image"


class NotionImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.inbox = self.root / "inbox"
        self.content = self.root / "content" / "posts"
        self.inbox.mkdir(parents=True)
        self.content.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def run_import(self, *extra):
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = import_notion.main(
                [str(self.inbox), "--content-dir", str(self.content), *extra]
            )
        return code, output.getvalue() + errors.getvalue()

    def test_imports_bundle_rewrites_image_and_is_idempotent(self):
        (self.inbox / "architecture diagram.png").write_bytes(PNG)
        (self.inbox / "我的文章 0123456789abcdef0123456789abcdef.md").write_text(
            "# 我的第一篇文章\n\n"
            "这是正文。\n\n"
            "![架构图](architecture%20diagram.png)\n",
            encoding="utf-8",
        )

        code, output = self.run_import("--date", "2026-12-29", "--publish")
        self.assertEqual(code, 0, output)
        bundle = self.content / "我的第一篇文章"
        article = (bundle / "index.md").read_text(encoding="utf-8")
        self.assertIn('title: "我的第一篇文章"', article)
        self.assertIn("draft: false", article)
        self.assertIn("![架构图](images/01-architecture-diagram.png)", article)
        self.assertNotIn("\n# 我的第一篇文章", article)
        self.assertEqual((bundle / "images" / "01-architecture-diagram.png").read_bytes(), PNG)

        report = check_posts.run_checks(self.content)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])

        before = (bundle / "index.md").read_bytes()
        code, output = self.run_import("--date", "2026-12-29", "--publish")
        self.assertEqual(code, 0, output)
        self.assertIn("未变化", output)
        self.assertEqual((bundle / "index.md").read_bytes(), before)

    def test_notion_property_header_becomes_clean_front_matter(self):
        (self.inbox / "lru.md").write_text(
            "# 0002 LRU算法浅析\n\n"
            "date: 2021/10/14\n"
            "summary: LRU（Least Recently Used)，最近最少使用原则算法浅析。\n"
            "status: Published\n"
            "tags: 算法\n"
            "type: Post\n"
            "slug: lru\n"
            "category: CS基础\n\n"
            "这是文章正文。\n",
            encoding="utf-8",
        )

        code, output = self.run_import()
        self.assertEqual(code, 0, output)
        article_path = self.content / "lru" / "index.md"
        self.assertTrue(article_path.is_file())
        article = article_path.read_text(encoding="utf-8")
        self.assertIn("date: 2021-10-14", article)
        self.assertIn("draft: false", article)
        self.assertIn('slug: "lru"', article)
        self.assertIn('tags: ["算法"]', article)
        self.assertIn('categories: ["CS基础"]', article)
        self.assertIn(
            'summary: "LRU（Least Recently Used)，最近最少使用原则算法浅析。"',
            article,
        )
        body = article.split("---", 2)[2]
        self.assertIn("这是文章正文。", body)
        self.assertNotIn("status: Published", body)
        self.assertNotIn("type: Post", body)
        self.assertNotIn("category: CS基础", body)

    def test_default_is_draft_and_strict_check_rejects_it(self):
        (self.inbox / "draft.md").write_text("# 草稿标题\n\n尚未检查。\n", encoding="utf-8")
        code, output = self.run_import()
        self.assertEqual(code, 0, output)
        article = (self.content / "草稿标题" / "index.md").read_text(encoding="utf-8")
        self.assertIn("draft: true", article)
        date_match = re.search(r"^date: (.+)$", article, re.MULTILINE)
        self.assertIsNotNone(date_match)
        self.assertRegex(
            date_match.group(1),
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$",
        )
        report = check_posts.run_checks(self.content)
        self.assertTrue(any("仍是草稿" in warning for warning in report.warnings))

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = check_posts.main(["--posts-dir", str(self.content), "--strict"])
        self.assertEqual(exit_code, 1)

    def test_existing_changed_article_requires_force(self):
        source = self.inbox / "article.md"
        source.write_text("# Existing\n\nFirst version.\n", encoding="utf-8")
        self.assertEqual(self.run_import("--date", "2026-12-29")[0], 0)
        source.write_text("# Existing\n\nSecond version.\n", encoding="utf-8")
        code, output = self.run_import("--date", "2026-12-29")
        self.assertEqual(code, 2)
        self.assertIn("--force", output)
        self.assertEqual(self.run_import("--date", "2026-12-29", "--force")[0], 0)
        article = (self.content / "existing" / "index.md").read_text(encoding="utf-8")
        self.assertIn("Second version.", article)

    def test_rewrites_image_filenames_containing_parentheses(self):
        (self.inbox / "diagram_(1).png").write_bytes(PNG)
        (self.inbox / "drawing.md").write_text(
            "# Drawing with Parentheses\n\n"
            "![diagram](diagram_(1).png)\n",
            encoding="utf-8",
        )

        code, output = self.run_import("--date", "2026-12-29", "--publish")
        self.assertEqual(code, 0, output)
        article = (self.content / "drawing-with-parentheses" / "index.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("![diagram](images/01-diagram_-1.png)", article)
        self.assertTrue(
            (self.content / "drawing-with-parentheses" / "images" / "01-diagram_-1.png").is_file()
        )

    def test_imports_multiple_zip_archives_from_directory(self):
        for slug, title, body in (
            ("alpha", "Alpha Article", "Alpha body."),
            ("beta", "Beta Article", "Beta body."),
        ):
            archive = self.inbox / (slug + ".zip")
            with zipfile.ZipFile(str(archive), "w") as zipped:
                zipped.writestr(
                    title + ".md",
                    "# " + title + "\n\n"
                    "date: 2021/01/02\n"
                    "summary: " + title + " summary.\n"
                    "status: Published\n"
                    "tags: 测试\n"
                    "type: Post\n"
                    "slug: " + slug + "\n"
                    "category: 测试分类\n\n"
                    + body + "\n",
                )

        shutil.copyfile(str(self.inbox / "alpha.zip"), str(self.inbox / "alpha-copy.zip"))

        code, output = self.run_import("--publish")
        self.assertEqual(code, 0, output)
        self.assertIn("3 个 ZIP", output)
        self.assertIn("忽略内容完全相同的重复导出", output)
        for slug, body in (("alpha", "Alpha body."), ("beta", "Beta body.")):
            article = (self.content / slug / "index.md").read_text(encoding="utf-8")
            self.assertIn(body, article)
            self.assertIn("draft: false", article)
            self.assertIn('categories: ["测试分类"]', article)

    def test_zip_path_traversal_is_rejected(self):
        archive = self.root / "unsafe.zip"
        with zipfile.ZipFile(str(archive), "w") as zipped:
            zipped.writestr("../escape.md", "# Unsafe")
        destination = self.root / "extract"
        destination.mkdir()
        with self.assertRaises(BlogError):
            import_notion._extract_zip_safely(archive, destination)
        self.assertFalse((self.root / "escape.md").exists())


class CheckPostsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.posts = self.root / "posts"
        self.posts.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write_article(self, dirname, front_matter, body="正文。\n"):
        folder = self.posts / dirname
        folder.mkdir(parents=True)
        (folder / "index.md").write_text(
            "---\n" + front_matter + "---\n\n" + body,
            encoding="utf-8",
        )
        return folder

    def test_detects_missing_image_bad_front_matter_and_duplicate_url(self):
        self.write_article(
            "one",
            'title: "One"\ndate: 2026-12-29\ndraft: false\nslug: "shared"\n',
            "![missing](images/missing.png)\n",
        )
        self.write_article(
            "two",
            'title: "Two"\ndate: 2026-12-29\ndraft: false\nslug: "shared"\n',
            "```md\n![code example](does-not-exist.png)\n```\n",
        )
        report = check_posts.run_checks(self.posts)
        joined = "\n".join(report.errors)
        self.assertIn("找不到图片", joined)
        self.assertIn("URL 重复", joined)
        self.assertNotIn("does-not-exist.png", joined)

    def test_detects_unclosed_fence_malformed_image_and_corrupt_image(self):
        folder = self.write_article(
            "broken",
            "title: Broken\ndate: 2026-12-29\ndraft: false\n",
            "![corrupt](images/fake.png)\n\n"
            "![bad](images/fake.png\n\n```powershell\nWrite-Host hi\n",
        )
        image_dir = folder / "images"
        image_dir.mkdir()
        (image_dir / "fake.png").write_bytes(b"not a png")
        report = check_posts.run_checks(self.posts)
        joined = "\n".join(report.errors)
        self.assertIn("图片 Markdown 语法未闭合", joined)
        self.assertIn("代码围栏没有闭合", joined)
        self.assertIn("图片文件为空、损坏", joined)

    def test_valid_article_with_diagram_and_code_example_passes(self):
        folder = self.write_article(
            "valid",
            'title: "Valid"\ndate: 2026-12-29T10:00:00+08:00\ndraft: false\nslug: "valid"\nsummary: >\n  folded summary\n',
            "![diagram](images/diagram.png)\n\n"
            "Use `![ignored](missing.png)` in code.\n\n"
            "```md\n![ignored too](missing.png)\n```\n",
        )
        (folder / "images").mkdir()
        (folder / "images" / "diagram.png").write_bytes(PNG)
        report = check_posts.run_checks(self.posts)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])
        self.assertEqual(report.images, 1)


if __name__ == "__main__":
    unittest.main()
