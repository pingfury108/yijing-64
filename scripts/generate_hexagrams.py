#!/usr/bin/env python3
"""Generate actual six-line diagrams; outline labels without losing alt metadata.

Data rows: [hexagram name, upper trigram, lower trigram].
Bit tuples are always bottom-to-top. SVG display reverses that order.
Requires installed rsvg-convert and pdftocairo, not a downloaded browser.
"""
from html import escape
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'scripts/hexagrams.json').read_text(encoding='utf-8'))
BITS = {'乾':(1,1,1), '坤':(0,0,0), '震':(1,0,0), '巽':(0,1,1),
        '坎':(0,1,0), '离':(1,0,1), '艮':(0,0,1), '兑':(1,1,0)}
NATURE = dict(zip('乾坤震巽坎离艮兑', ('天','地','雷','风','水','火','山','泽')))
INK, MUTED, PAPER, ACCENT = '#25231f', '#6c665d', '#faf8f3', '#8a2b21'
FONT = 'Songti SC,STSong,Noto Serif CJK SC,serif'


def text(x,y,value,size=22,color=INK,anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT}" font-size="{size}" fill="{color}">{escape(value)}</text>'


def line(x,y,value,width=190,height=16):
    if value:
        return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{INK}"/>'
    part=(width-34)/2
    return f'<rect x="{x}" y="{y}" width="{part}" height="{height}" fill="{INK}"/><rect x="{x+part+34}" y="{y}" width="{part}" height="{height}" fill="{INK}"/>'


def label(position,value):
    word='九' if value else '六'
    return '初'+word if position==0 else '上'+word if position==5 else word+'二三四五'[position-1]


def start(w,h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
            f'<rect width="{w}" height="{h}" rx="8" fill="{PAPER}"/>']


def figure(number,name,upper,lower,teaching=False):
    bits=BITS[lower]+BITS[upper]
    p=start(640,420)
    p += [text(38,56,'六爻读法 · 以需卦为例' if teaching else f'{name}卦',32),
          text(600,55,'下乾上坎' if teaching else f'{number:02d} / 64',18,MUTED,'end'),
          '<path d="M 38 80 H 600" stroke="#ddd5c8" fill="none"/>']
    # Lowest yao is first bit but appears lowest in the SVG.
    for i,value in enumerate(bits):
        y=330-i*44
        p += [text(174,y+17,label(i,value),24,INK,'end'),line(220,y,value)]
    p += [f'<path d="M 441 110 H 452 V 214 H 441 M 441 242 H 452 V 346 H 441" fill="none" stroke="{MUTED}" stroke-width="1.5"/>',
          text(479,156,'上卦 · 外卦',20,MUTED),text(479,186,f'{upper} · {NATURE[upper]}',26),
          text(479,288,'下卦 · 内卦',20,MUTED),text(479,318,f'{lower} · {NATURE[lower]}',26),
          f'<path d="M 71 342 V 116 L 65 127 M 71 116 L 77 127" fill="none" stroke="{ACCENT}" stroke-width="2"/>',
          text(38,390,'从下往上读：初 → 二 → 三 → 四 → 五 → 上',20,MUTED),'</svg>']
    desc=f'{name}卦，上卦{upper}，下卦{lower}。六爻自下而上：'+ '、'.join(label(i,v) for i,v in enumerate(bits))+'。阳爻为整线，阴爻为两段线。'
    return '\n'.join(p),desc,bits


def basics():
    p=start(720,260)
    p += [text(34,48,'爻：组成卦画的线',30),text(34,77,'先认线条，再认名称；阴阳不表示好坏。',18,MUTED)]
    p += [line(64,120,1,232,18),line(424,120,0,232,18),
          text(180,181,'阳爻：一条完整的线',22,INK,'middle'),
          text(540,181,'阴爻：中间断开',22,INK,'middle'),
          text(180,218,'爻名中用「九」',20,MUTED,'middle'),
          text(540,218,'爻名中用「六」',20,MUTED,'middle'),'</svg>']
    return '\n'.join(p),'阳爻是一条完整的线，爻名用九；阴爻是中间断开的两段线，爻名用六。'


def validate_data():
    assert len(DATA)==64
    values=[]
    for name,upper,lower in DATA:
        values.append(BITS[lower]+BITS[upper])
    assert len(set(values))==64, '64卦应覆盖所有六爻组合'
    reverse_pairs=0
    for i in range(0,64,2):
        a,b=values[i:i+2]
        if a[::-1]==b:reverse_pairs+=1
        else:assert a==a[::-1] and b==b[::-1] and tuple(1-v for v in a)==b
    assert reverse_pairs==28
    assert values[2]==(1,0,0,0,1,0)  # 屯
    assert values[62]==(1,0,1,0,1,0)  # 既济
    assert values[63]==(0,1,0,1,0,1)  # 未济


def outline(svg,path,desc,bits=None):
    # Paths are generated files. No existing output is removed or moved.
    with tempfile.TemporaryDirectory(prefix='yijing-yao-') as tmp:
        src=Path(tmp)/'source.svg'; pdf=Path(tmp)/'labels.pdf'; out=Path(tmp)/'outlined.svg'
        src.write_text(svg,encoding='utf-8')
        subprocess.run(['rsvg-convert','-f','pdf','-o',str(pdf),str(src)],check=True)
        subprocess.run(['pdftocairo','-svg',str(pdf),str(out)],check=True)
        result=out.read_text(encoding='utf-8')
    assert '<text' not in result
    pos=result.index('>',result.index('<svg'))
    metadata=f'<title>{escape(desc.split("。")[0])}</title><desc>{escape(desc)}</desc>'
    if bits is not None:metadata += '<metadata>bottom-to-top:'+''.join(map(str,bits))+'</metadata>'
    result=result[:pos+1]+metadata+result[pos+1:]
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(result,encoding='utf-8')


if __name__=='__main__':
    validate_data()
    for n,(name,upper,lower) in enumerate(DATA,1):
        svg,desc,bits=figure(n,name,upper,lower)
        outline(svg,ROOT/f'图/卦画/{n:02d}-{name}.svg',desc,bits)
    svg,desc=basics(); outline(svg,ROOT/'图/00-阴阳爻.svg',desc)
    svg,desc,bits=figure(5,'需','坎','乾',teaching=True)
    outline(svg,ROOT/'图/00-六爻读法.svg',desc,bits)
    print('已生成64卦画和2张基础图；64组合、28对综卦与4对错卦校验通过。')
