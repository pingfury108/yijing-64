#!/usr/bin/env python3
"""Reproducible topology diagrams, with source/data metadata and outlined labels.

Generation uses bottom-to-top tuples; new yao is appended ABOVE old yao.
Four-image labels follow the Shao/Zhu diagram convention, not every ancient
interpretation of the word 四象. Pairing is the received sequence, not prognosis.
"""
import json
from generate_hexagrams import ROOT, DATA, BITS, INK, MUTED, PAPER, ACCENT, text, start, outline, validate_data

TRIGRAMS=['乾','兑','离','震','巽','坎','艮','坤']
QUADS=[('太阳',(1,1)),('少阴',(1,0)),('少阳',(0,1)),('太阴',(0,0))]


def yao(x,y,value,width=70,height=5):
    gap=width*0.24;part=(width-gap)/2
    if value:return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{INK}"/>'
    return f'<rect x="{x}" y="{y}" width="{part}" height="{height}" fill="{INK}"/><rect x="{x+part+gap}" y="{y}" width="{part}" height="{height}" fill="{INK}"/>'


def glyph(x,y,bits,width=70,height=5,spacing=9):
    return ''.join(yao(x,y+(len(bits)-1-i)*spacing,b,width,height) for i,b in enumerate(bits))


def node(x,y,w,h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{PAPER}" stroke="#d7cfc2" stroke-width="1.5"/>'


def edge(a,b,color=MUTED,dashed=False):
    x1,y1=a;x2,y2=b;mid=(y1+y2)/2
    dash='stroke-dasharray="5 5"' if dashed else ''
    return f'<path d="M {x1} {y1} C {x1} {mid}, {x2} {mid}, {x2} {y2}" fill="none" stroke="{color}" stroke-width="1.5" {dash}/>'


def generation():
    p=start(960,930)
    p += [text(32,49,'卦画生成：从一画到六画',32),text(32,82,'实线：在旧画上方加一爻　　虚线：上下卦各选一种，相重成六爻卦',20,MUTED)]
    p += [edge((480,200),(240,250)),edge((480,200),(720,250))]
    for i in range(4):p.append(edge((240 if i<2 else 720,350),(120+i*240,420)))
    for i in range(8):p.append(edge((120+(i//2)*240,535),(60+i*120,625)))
    for i in range(8):p.append(edge((60+i*120,745),(305+i*50,825),dashed=True))
    p += [node(360,125,240,75),text(480,173,'太极 · 未分',28,INK,'middle')]
    for cx,name,b in [(240,'阳',(1,)),(720,'阴',(0,))]:
        p += [node(cx-95,250,190,100),text(cx,287,name,26,INK,'middle'),glyph(cx-45,315,b,90,7)]
    for i,(name,bits) in enumerate(QUADS):
        cx=120+i*240
        p += [node(cx-91,420,182,115),text(cx,453,name,25,INK,'middle'),glyph(cx-43,469,bits,86,6,15),text(cx,517,'下'+('阳' if bits[0] else '阴')+'上'+('阳' if bits[1] else '阴'),18,MUTED,'middle')]
    for i,name in enumerate(TRIGRAMS):
        cx=60+i*120
        p += [node(cx-49,625,98,120),text(cx,659,name,25,INK,'middle'),glyph(cx-34,677,BITS[name],68,6,15),text(cx,731,str(i+1)+' · 三画',16,MUTED,'middle')]
    p += [node(210,825,540,74),text(480,860,'八卦 × 八卦 = 六十四卦',29,INK,'middle'),text(480,886,'下三爻选下卦，上三爻选上卦',18,MUTED,'middle'),
          text(480,922,'四象命名采用加爻图式；不概括“四象”全部古注。',17,MUTED,'middle'),'</svg>']
    model={'type':'generation','quads':[[n,list(b)] for n,b in QUADS], 'trigrams':[[n,list(BITS[n])] for n in TRIGRAMS], 'newYao':'above','count':64}
    return '\n'.join(p),'卦画生成图。每次在已有卦画上方加阴或阳一爻，从两仪生四象、四象生八卦；上下各选八卦之一相重，共六十四卦。此为加爻图式解释。',model


def relation(i,j):
    a=BITS[DATA[i-1][2]]+BITS[DATA[i-1][1]]
    b=BITS[DATA[j-1][2]]+BITS[DATA[j-1][1]]
    rev=a[::-1]==b;comp=tuple(1-x for x in a)==b
    assert rev or comp
    return '综·错' if rev and comp else '综' if rev else '错'


def hexnode(x,y,number,w=112,h=72):
    name,u,l=DATA[number-1]
    return node(x,y,w,h)+text(x+w/2,y+22,f'{number:02d} {name}',18,INK,'middle')+glyph(x+(w-66)/2,y+30,BITS[l]+BITS[u],66,4,6)


def pairing():
    p=start(640,1550)
    p += [text(24,44,'通行卦序 · 三十二组相邻配对',27),text(24,76,'综：上下倒转　错：阴阳全反　综·错：二者兼有',18,MUTED),
          text(24,101,'28组综对与4组专以错配对；编号为通行卦序，不是预测顺序。',17,MUTED)]
    pairs=[]
    for k in range(32):
        col=k//16;row=k%16;x=22+col*318;y=125+row*86
        a,b=2*k+1,2*k+2;kind=relation(a,b)
        p += [f'<path d="M {x+112} {y+42} H {x+164}" stroke="{ACCENT if kind=="错" else MUTED}" stroke-width="1.5" fill="none"/>',
              hexnode(x,y,a),hexnode(x+164,y,b),text(x+138,y+33,kind,14,ACCENT if kind=='错' else MUTED,'middle')]
        pairs.append({'left':a,'right':b,'relation':kind})
    p += [text(24,1522,'图列完整相邻配对，不穷尽全部卦际关系；连线不是人生必然转换。',17,MUTED),'</svg>']
    return '\n'.join(p),'六十四卦按通行卦序相邻两两配对。二十八组互为综卦，另四组上下对称的卦以阴阳全反配对；部分综对同时互错。',{'type':'pairing','pairs':pairs}


def comparisons():
    groups=[(11,12,'通与塞','泰：无平不陂　｜　否：倾否，先否后喜'),
            (23,24,'护根与纠偏','剥：硕果不食　｜　复：不远复'),
            (41,42,'减省与增益','损：惩忿窒欲　｜　益：见善则迁，有过则改'),
            (49,50,'旧与新','《杂卦》：革，去故也；鼎，取新也'),
            (63,64,'已成与未成','既济：思患豫防　｜　未济：慎辨物居方')]
    p=start(640,855)
    p += [text(28,45,'关系对读：五组主题',30),text(28,77,'结构连线是比较依据；主题是阅读归纳，不表示固定生命周期。',17,MUTED)]
    rows=[]
    for k,(a,b,theme,citation) in enumerate(groups):
        y=110+k*137
        p += [text(28,y+20,theme,21),f'<path d="M 248 {y+62} H 390" fill="none" stroke="{MUTED}" stroke-width="1.5"/>',
              hexnode(136,y+29,a),hexnode(390,y+29,b),text(319,y+53,relation(a,b),17,MUTED,'middle'),text(320,y+124,citation,17,MUTED,'middle')]
        rows.append({'left':a,'right':b,'relation':relation(a,b),'theme':theme})
    p += [text(320,832,'可比较不同处境；不能只凭图中位置决定现实进退。',18,MUTED,'middle'),'</svg>']
    return '\n'.join(p),'五组卦的结构与主题对读：泰否、剥复、损益、革鼎、既济未济。连线表示综或错关系，不表示必然的时间转换。',{'type':'comparisons','pairs':rows}


def save(name,factory):
    svg,desc,model=factory();target=ROOT/'图'/name
    outline(svg,target,desc)
    out=target.read_text(encoding='utf-8');i=out.index('</svg>')
    # JSON has no angle brackets and is contained in accessible SVG metadata.
    out=out[:i]+'<metadata id="structure-data">'+json.dumps(model,ensure_ascii=False)+'</metadata>'+out[i:]
    target.write_text(out,encoding='utf-8')


if __name__=='__main__':
    validate_data()
    assert [BITS[n][:2] for n in TRIGRAMS]==[b for _,b in QUADS for _ in range(2)]
    save('01-生成链.svg',generation)
    save('02-人事循环.svg',comparisons)
    save('03-卦序配对.svg',pairing)
    print('三张结构图已重画；加爻方向、八卦序与完整32组配对通过校验。')
