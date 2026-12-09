#!/usr/bin/env python3
"""Compare deployed chapter main text and SVG assets against the local build."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen
from manuscript_stats import ROOT, MainText

BASE='https://pingfury108.github.io/yijing-64/'
BOOK=ROOT/'book'


def normalized_main(data):
    parser=MainText();parser.feed(data.decode('utf-8'))
    assert parser.parts,'找不到正文main'
    return re.sub(r'\s+',' ',''.join(parser.parts)).strip()


def check_item(item):
    path,kind=item
    local=path.read_bytes();relative=path.relative_to(BOOK).as_posix()
    with urlopen(BASE+quote(relative),timeout=30) as response:
        assert response.status==200,(relative,response.status)
        remote=response.read()
    if kind=='chapter':assert normalized_main(local)==normalized_main(remote),(relative,'正文不是本次构建版本')
    if kind in ('svg','css'):assert sha256(local).digest()==sha256(remote).digest(),(relative,'文件与本次构建不同')
    return relative


if __name__=='__main__':
    sources=sorted(p for p in ROOT.glob('*.md') if p.name[:2].isdigit())+[ROOT/'术语表.md',ROOT/'README.md']
    chapters=[BOOK/(p.stem+'.html') if p.name!='README.md' else BOOK/'index.html' for p in sources]
    images=list((BOOK/'图').rglob('*.svg'))
    styles=list(BOOK.glob('book-theme-*.css'))
    assert len(chapters)==32 and len(images)==69 and len(styles)==1
    items=[(p,'chapter') for p in chapters]+[(p,'svg') for p in images]+[(p,'css') for p in styles]
    with ThreadPoolExecutor(max_workers=4) as executor:results=list(executor.map(check_item,items))
    print(f'线上{len(results)}项检查通过：32篇正文与本地一致、69幅SVG与样式字节一致。')
    print('HTTP、内容与文件一致性检查，不替代文献解释或浏览器交互检查。')
