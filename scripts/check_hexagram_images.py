#!/usr/bin/env python3
"""Verify diagram coverage, bottom-to-top bits, and optional raster samples.

Default uses only Python's standard library (also run in CI).
--pixels additionally requires installed rsvg-convert and ImageMagick.
"""
import argparse
from collections import Counter
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from generate_hexagrams import ROOT, DATA, BITS, validate_data, label

NS={'s':'http://www.w3.org/2000/svg'}


def check(pixels=False):
    validate_data(); seen=[]
    for f in ROOT.glob('*.md'):
        if not f.name[:2].isdigit() or not 8<=int(f.name[:2])<=22:continue
        for part in re.split(r'(?m)^## ',f.read_text(encoding='utf-8'))[1:]:
            name=part.split('：',1)[0]
            if name not in {row[0] for row in DATA}:continue
            n,upper,lower=next((i,u,l) for i,(v,u,l) in enumerate(DATA,1) if v==name)
            path=f'图/卦画/{n:02d}-{name}.svg'
            assert path in part.split('\n\n',2)[1], (f.name,name,'卦图应紧接卦标题')
            seen.append(name)
            svg=ROOT/path; element=ET.parse(svg).getroot()
            bits=BITS[lower]+BITS[upper]
            rows=re.findall(r'(?m)^\|\s*(初[九六]|[九六][二三四五]|上[九六])\s*\|',part)
            assert rows==[label(i,value) for i,value in enumerate(bits)],(name,'六条爻辞表必须与卦图一致',rows)
            meta=element.find('s:metadata',NS)
            assert meta is not None and meta.text=='bottom-to-top:'+''.join(map(str,bits)),name
            assert element.find('s:title',NS) is not None,name
            assert element.find('s:desc',NS) is not None,name
            assert not element.findall('.//s:text',NS), '图中文字必须已转轮廓'
    assert Counter(seen)==Counter(row[0] for row in DATA),'每卦应有一个标题下对应图'
    for f in ('01-易经是什么.md','03-一卦的解剖.md'):
        text=(ROOT/f).read_text(encoding='utf-8')
        assert '图/00-阴阳爻.svg' in text and '图/00-六爻读法.svg' in text,f
    print('64卦一一配图且384条爻辞表的爻位/阴阳名称与图一致；基础篇配图和无字体依赖通过。')
    if pixels:
        with tempfile.TemporaryDirectory(prefix='yijing-pixels-') as tmp:
            for n,(name,upper,lower) in enumerate(DATA,1):
                png=f'{tmp}/diagram.png'
                subprocess.run(['rsvg-convert','-o',png,str(ROOT/f'图/卦画/{n:02d}-{name}.svg')],check=True)
                for i,value in enumerate(BITS[lower]+BITS[upper]):
                    y=338-i*44
                    fmt=f'%[pixel:p{{245,{y}}}]|%[pixel:p{{315,{y}}}]'
                    actual=subprocess.check_output(['magick',png,'-format',fmt,'info:'],text=True)
                    nums=[tuple(map(int,m)) for m in re.findall(r'\((\d+),(\d+),(\d+)(?:,[^)]*)?\)',actual)]
                    assert nums==[(37,35,31),(37,35,31) if value else (250,248,243)],(name,i,actual)
        print('64幅渲染图共384爻像素检查通过：阳爻整线，阴爻中央留空。')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pixels',action='store_true')
    check(p.parse_args().pixels)
