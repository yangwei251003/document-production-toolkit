import argparse,shutil
from pathlib import Path

import re
from html import escape
from docx import Document

def comparison(folder):
    editions=[]
    for i,file in enumerate(sorted((folder/'downloads').glob('*.docx'))):
        lines=[p.text.strip() for p in Document(file).paragraphs if p.text.strip()]
        editions.append((file.stem.split('_')[2],lines))
    if len(editions)<2:
        return ''
    options=''.join(f'<option value="{i}">{escape(name)}</option>' for i,(name,_) in enumerate(editions))
    topics=['国家奖学金','示例科技单位','能策','智能出纸机','云游地图','动态技能路由器']
    cards=[]
    for i,(name,lines) in enumerate(editions):
        items=[]
        section='页首'
        for n,line in enumerate(lines,1):
            if line in ('教育背景','项目经历','实习经历','代表荣誉','技能与资格','组织与实践'):
                section=line
            for tag in topics:
                if tag in line:
                    items.append(f'<li data-topic="{tag}"><b>{tag}</b> · {section} 第 {n} 段<br>{escape(line)}</li>')
        cards.append(f'<template id="cv{i}"><h3>{escape(name)}</h3><ul>{"".join(items)}</ul><a href="#doc-{i}">阅读对应样张</a></template>')
    return """
    <section id="diff"><h2>选两版看变化</h2>
    <p>按非空正文段落计数。青绿色标出两版都有的事实，琥珀色仅在这一版命中。仅对比六个示例关键词。</p>
    <div class="versions">""" + ''.join(f'<div><select aria-label="第{i+1}版">{options}</select><div class="facts"></div></div>' for i in range(2)) + '</div>' + ''.join(cards) + """
    <style>
    #diff{max-width:1100px;margin:24px auto;padding:18px;background:#f5f7f3;color:#162d33}
    #diff .versions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
    #diff select{font:inherit;padding:8px;width:100%}#diff ul{list-style:none;padding:0}
    #diff li{background:#f9e6c4;margin:7px 0;padding:12px;overflow-wrap:anywhere}
    #diff li.both{background:#cfeee7}#diff a{color:#174952}
    @media(max-width:610px){#diff .versions{grid-template-columns:1fr}}
    </style>
    <script>
    (()=>{
      const picks=Array.from(document.querySelectorAll('#diff select'))
      picks[1].selectedIndex=picks[1].options.length-1
      function render(changed){
        if(changed&&picks[0].value===picks[1].value){
          picks.find(s=>s!==changed).selectedIndex=(changed.selectedIndex+1)%changed.options.length
        }
        const lists=picks.map(s=>{
          const el=s.nextElementSibling
          el.replaceChildren(document.querySelector('#cv'+s.value).content.cloneNode(true))
          return Array.from(el.querySelectorAll('li'))
        })
        lists.forEach((list,i)=>list.forEach(el=>el.classList.toggle('both',
          lists[1-i].some(row=>row.dataset.topic===el.dataset.topic))))
      }
      picks.forEach(s=>s.onchange=()=>render(s))
      render()
    })()
    </script></section>"""

def sheet_links(html):
    groups={}
    for target,book,title in re.findall(r'<section id="(workbook-(\d+)-sheet-\d+)" class="table-block"><h3>([^<]+)</h3>',html):
        groups.setdefault(book,[]).append(f'<a href="#{target}">{title}</a>')
    for book,links in groups.items():
        marker=f'<section id="workbook-{book}-sheet-1"'
        nav=f'<nav class="sheets" aria-label="工作簿 {book} 的工作表" style="display:flex;flex-wrap:wrap;gap:12px;padding:16px 0">'
        html=html.replace(marker,nav+''.join(links)+'</nav>'+marker,1)
    return html.replace('</head>','<style>.sheets a{color:#11565c;background:#ddf4ed;padding:8px}section.table-block:target{outline:3px solid #278b86;scroll-margin:20px}</style></head>',1)

def assemble(resume,session,output):
    resume,session,output=map(Path,(resume,session,output))
    if output.exists():raise ValueError('Preview output must be a new directory')
    if not (resume/'index.html').is_file() or not (session/'index.html').is_file():raise ValueError('Both verified review indexes are required')
    shutil.copytree(resume,output);shutil.copytree(session,output/'session')
    p=output/'index.html';s=p.read_text(encoding='utf-8').replace('<b>35</b>','<b>55</b>')
    s=s.replace('</nav>','<a href="session/index.html">新增20程序 · 工作簿与阅读转换示例 →</a></nav>')
    s=s.replace('</nav>','<a href="campus/index.html">校园材料与印刷检查 →</a></nav>'+comparison(output),1)
    p.write_text(s,encoding='utf-8')
    session_index=output/'session'/'index.html'
    session_html=session_index.read_text(encoding='utf-8')
    session_html=session_html.replace('<header>','<header><a class="button" href="../index.html">返回总览与简历</a>',1)
    session_index.write_text(sheet_links(session_html),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--resume',required=True);p.add_argument('--session',required=True);p.add_argument('--output',required=True);a=p.parse_args();assemble(a.resume,a.session,a.output)
