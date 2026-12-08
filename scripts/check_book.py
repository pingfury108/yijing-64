#!/usr/bin/env python3
"""Check built assets and selected editorial regressions, not source authenticity.

Run after `mdbook build`. This script never labels the whole book proofread.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import json
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "book"


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(value for key, value in attrs if key == "id" and value)
        self.links.extend(value for key, value in attrs
                          if key in ("href", "src") and value)


def check_assets():
    files = list(BOOK.rglob("*.html"))
    assert files, "先运行 mdbook build"
    count, fragments, broken = 0, 0, []
    parsed = {}
    for page in files:
        parser = AssetParser()
        parser.feed(page.read_text(encoding="utf-8"))
        parsed[page.resolve()] = parser
    for page in files:
        parser = parsed[page.resolve()]
        for link in parser.links:
            url = urlsplit(link)
            if url.scheme or url.netloc or url.path.startswith("/"):
                continue
            if not url.path and not url.fragment:
                continue
            target = (page.parent / unquote(url.path)).resolve() if url.path else page.resolve()
            if target.is_dir():
                target = target / "index.html"
            count += 1
            if not target.exists():
                broken.append((str(page.relative_to(BOOK)), link))
            elif url.fragment and target in parsed:
                fragments += 1
                if unquote(url.fragment) not in parsed[target].ids:
                    broken.append((str(page.relative_to(BOOK)), link, "锚点不存在"))
    assert not broken, f"失效的本地资源或锚点: {broken}"
    print(f"生成 HTML: {len(files)} 页；本地链接: {count} 处，含 {fragments} 处有效锚点")


def check_table():
    text = (ROOT / "27-六十四卦速查总表.md").read_text(encoding="utf-8")
    rows = [line.strip().strip("|").split("|") for line in text.splitlines()
            if re.match(r"^\|\s*\d+\s*\|", line)]
    data = json.loads((ROOT / "scripts/hexagrams.json").read_text(encoding="utf-8"))
    assert len(rows) == len(data) == 64
    for number, (row, (name, upper, lower)) in enumerate(zip(rows, data), 1):
        cells = [cell.strip() for cell in row]
        assert len(cells) == 7, (number, cells)
        assert cells[:5] == [str(number), chr(0x4DC0 + number - 1), name, lower, upper], (number, cells)
        links = re.findall(r"\]\(<([^>]+)>\)", cells[-1])
        assert len(links) == 1, (number, "应有一个正文入口")
        chapter = ROOT / links[0]
        assert chapter.is_file()
        assert re.search(r"(?m)^## " + re.escape(name) + "：", chapter.read_text(encoding="utf-8")), (number, chapter)
    print("速查表64/64：序号、Unicode、卦名、上下卦与正文入口一致（不是义理准确性的自动证明）")


def check_regressions():
    checks = {
        "23-忧患九卦.md": ["知以9卦之德"],
        "24-时位观.md": ["无应则一切靠自己", "此刻的最优动作", "一台把情绪转换成判断的机器"],
        "06-时位中应.md": ["无应 = 孤军", "一半由你自己决定，一半由你的关系网决定"],
        "05-观象玩辞.md": ["它来自《系辞》的原文，也经受了两千多年"],
    }
    for filename, forbidden in checks.items():
        text = (ROOT / filename).read_text(encoding="utf-8")
        for phrase in forbidden:
            assert phrase not in text, (filename, phrase)
    assert "阳、阴、阴、阴、阳、阴" in (ROOT / "28-卦序的逻辑.md").read_text(encoding="utf-8")
    assert "核心人生算法" not in (ROOT / "SUMMARY.md").read_text(encoding="utf-8")
    assert not (BOOK / "校核记录.html").exists(), "编辑工作记录不应成为在线章节"
    print("选定编辑回归检查: 通过；尚未证明全书引文或解释准确")


if __name__ == "__main__":
    check_assets()
    check_table()
    check_regressions()
    from check_hexagram_images import check as check_diagrams
    check_diagrams()
    from check_structure import check as check_structure_diagrams
    check_structure_diagrams()
