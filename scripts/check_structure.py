#!/usr/bin/env python3
"""Check diagram metadata and actual computed relations, not historical claims."""
import json
import xml.etree.ElementTree as ET
from collections import Counter
from generate_structure import ROOT, DATA, BITS, QUADS, TRIGRAMS, relation

NS={'s':'http://www.w3.org/2000/svg'}


def metadata(filename):
    root=ET.parse(ROOT/'图'/filename).getroot()
    assert root.find('s:title',NS) is not None
    assert root.find('s:desc',NS) is not None
    assert not root.findall('.//s:text',NS), '中文标签应已转轮廓'
    m=root.find("s:metadata[@id='structure-data']",NS);assert m is not None
    return json.loads(m.text)


def check():
    gen=metadata('01-生成链.svg')
    assert gen['newYao']=='above' and gen['count']==64
    assert gen['quads']==[[n,list(b)] for n,b in QUADS]
    assert gen['trigrams']==[[n,list(BITS[n])] for n in TRIGRAMS]
    assert [BITS[n][:2] for n in TRIGRAMS]==[bits for _,bits in QUADS for _ in range(2)]
    pairs=metadata('03-卦序配对.svg')['pairs']
    assert len(pairs)==32
    assert [x for p in pairs for x in (p['left'],p['right'])]==list(range(1,65))
    for p in pairs:assert p['relation']==relation(p['left'],p['right'])
    kinds=Counter(p['relation'] for p in pairs)
    assert kinds['错']==4 and kinds['综']+kinds['综·错']==28
    comp=metadata('02-人事循环.svg')['pairs']
    assert [(p['left'],p['right']) for p in comp]==[(11,12),(23,24),(41,42),(49,50),(63,64)]
    for p in comp:assert p['relation']==relation(p['left'],p['right'])
    text=(ROOT/'02-从太极到六十四卦.md').read_text(encoding='utf-8')
    assert '| 少阴 | 阳、阴 | 下阳上阴 |' in text
    assert '| 少阳 | 阴、阳 | 下阴上阳 |' in text
    assert '图/02-人事循环.svg' in (ROOT/'25-人事循环.md').read_text(encoding='utf-8')
    print('结构图校验：四象与加爻方向一致；完整32配对为28综、4错；5组关系数据正确。')


if __name__=='__main__':check()
