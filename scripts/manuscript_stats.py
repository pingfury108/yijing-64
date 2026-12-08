#!/usr/bin/env python3
"""Count visible Han characters in built main text, excluding URLs and images.

Includes headings, tables, quotations and visible source-link labels. Excludes
navigation, link destinations, image alt/outlined labels, script/style and code.
Counts the 30 numbered content files plus glossary, not the editorial log/plan.
"""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
HAN=re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')


class MainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.main=0;self.skip=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag=='main':self.main+=1
        if self.main and tag in ('script','style','pre','code'):self.skip+=1
    def handle_endtag(self,tag):
        if self.main and tag in ('script','style','pre','code'):self.skip-=1
        if tag=='main':self.main-=1
    def handle_data(self,data):
        if self.main and not self.skip:
            self.parts.append(re.sub(r'https?://\S+', '', data))


def statistics():
    sources=sorted(p for p in ROOT.glob('*.md') if p.name[:2].isdigit())+[ROOT/'术语表.md']
    counts={}
    for source in sources:
        page=ROOT/'book'/(source.stem+'.html');assert page.exists(),page
        parser=MainText();parser.feed(page.read_text(encoding='utf-8'))
        assert parser.parts,(source.name,'未找到正文main')
        counts[source.name]=len(HAN.findall(''.join(parser.parts)))
    return counts


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--require-range',action='store_true');args=p.parse_args()
    counts=statistics()
    for name,n in counts.items():print(name,n)
    total=sum(counts.values());print('可见正文及术语表汉字合计:',total)
    print('口径：含标题、表格、引文与可见来源标签；不含URL、导航、图片文字/替代文字及代码。')
    if args.require_range:assert 90000<=total<=100000,('尚未满足约9–10万字的严格校验',total)
