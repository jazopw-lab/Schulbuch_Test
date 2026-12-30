#!/usr/bin/env python3
"""Builds the book from book.json.
Needs: staticrypt@3 (npm), CLASS_PW (class password) and MATERIALS (folder with the unencrypted
reading-labs from the private repo). Neither the password nor the source files belong in this public repo."""
import json,os,re,base64,html,subprocess,shutil,tempfile
from pathlib import Path
ROOT=Path(__file__).parent; PW=os.environ['CLASS_PW']; MAT=Path(os.environ['MATERIALS'])
SALT='4df14e2bc153f7dbb286271d7df7b505'  # same salt as the Class 12 apps: one login works for all
B=json.loads((ROOT/'book.json').read_text('utf8')); e=html.escape
CSS=(ROOT/'style.css').read_text('utf8'); LOGO='data:image/png;base64,'+base64.b64encode((ROOT/'logo.png').read_bytes()).decode()
js=lambda o:json.dumps(o,ensure_ascii=False).replace('</','<\\/')
def page(title,up,body,inline=False,script=''):
    css=f'<style>{CSS}</style>' if inline else f'<link rel="stylesheet" href="{up}style.css">'
    img=LOGO if inline else up+'logo.png'
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>{e(title)}</title><link rel="icon" href="{img}">{css}</head><body>
<header><div class="in"><a href="{up or './'}"><img src="{img}" alt="Fachschaft Englisch"></a><div><div class="k">FOSBOS Weiden · Fachschaft Englisch</div><a class="b" href="{up or './'}">{e(B['title'])}</a></div></div></header>
<main class="in">{body}</main><footer class="in">Fachschaft Englisch · FOSBOS Weiden · Test version</footer>{script}</body></html>'''
def write(p,t): p=ROOT/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t,'utf8')
def encrypt(title,doc):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'p.html'; f.write_text(doc,'utf8')
        subprocess.run(['staticrypt',str(f),'-p',PW,'-s',SALT,'-d',d+'/o','--short'],check=True,capture_output=True)
        c=re.search(r'staticryptConfig = (\{.*?\});',(Path(d)/'o/p.html').read_text('utf8'),re.S).group(1)
    c=re.sub(r'"rememberDurationInDays":\d+','"rememberDurationInDays":60',c)
    return (ROOT/'login-template.html').read_text('utf8').replace('{{TITLE}}',e(title)).replace('{{CONFIG}}',c)
SCRIPT='''<script>
// pass the book login on to the Reading Labs (same site), so nobody has to log in twice
document.querySelectorAll("[data-lab]").forEach(a=>["pointerdown","click"].forEach(ev=>a.addEventListener(ev,()=>{try{for(const k of ["passphrase","expiration"]){const v=localStorage.getItem("book12_"+k);if(v)localStorage.setItem("staticrypt_"+k,v)}}catch(e){}})));
const PDFS=%s, SET=%s;
const save=(name,blob)=>{const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1500)};
document.querySelectorAll("[data-pdf]").forEach(b=>b.onclick=()=>{const p=PDFS[+b.dataset.pdf];save(p[0],new Blob([Uint8Array.from(atob(p[1]),c=>c.charCodeAt(0))],{type:"application/pdf"}))});
const msg=t=>{document.getElementById("msg").textContent=t};
if(SET){const txt=JSON.stringify(SET);
document.getElementById("copy").onclick=async()=>{try{await navigator.clipboard.writeText(txt);msg("Copied. Open the Vocab Trainer and paste the words there.")}catch(e){msg("Copying is blocked here. Use “Share file” instead.")}};
document.getElementById("share").onclick=async()=>{const n=SET.set.replace(/[^\\w]+/g,"_")+".txt",f=new File([txt],n,{type:"text/plain"});
if(navigator.canShare&&navigator.canShare({files:[f]})){try{await navigator.share({files:[f],title:SET.set});return}catch(e){if(e.name==="AbortError")return}}
save(n,f);msg("File saved. Import it in the Vocab Trainer.")}}
</script>'''
for d in ROOT.glob('unit-*'): shutil.rmtree(d)
# contents
rows=''
for u in B['units']:
    k=len(u['modules']); soon='' if k else ' soon'; info=f"{k} modules" if k else 'Coming soon'
    rows+=f'<a class="unit{soon}" href="unit-{u["n"]}/"><span class="n">{u["n"]}</span><span><strong>{e(u["title"])}</strong><span>{e(u["topics"])}<br>{info}</span></span></a>'
write('index.html',page(B['title']+' – digital textbook','',f'<h1>Contents</h1><p class="mute">Choose a unit. You enter the class password once. This device then remembers it for 60 days.</p>{rows}<h2>Toolbox</h2><div class="btns"><a class="btn" href="{B["apps"]}vocab-trainer/">Vocab Trainer</a></div>'))
# units and modules
for i,u in enumerate(B['units']):
    n=u['n']; mods=u['modules']
    body=f'<nav class="crumb"><a href="../">Contents</a> › Unit {n}</nav><h1>Unit {n}: {e(u["title"])}</h1><p class="mute">{e(u["topics"])}</p>'
    if mods:
        body+=f'<div class="goal"><b>At the end of this unit:</b> {e(u["goal"])}</div><h2>Modules</h2>'
        body+=''.join(f'<a class="mod" href="{m["id"]}/"><span class="lab">{e(m["label"])} · {e(m["kind"])}</span><strong>{e(m["title"])}</strong><span>{e(m["text"])}</span></a>' for m in mods)
    else: body+='<div class="goal">There are no modules in this unit yet.</div>'
    P=lambda j,lab:f'<a href="../unit-{B["units"][j]["n"]}/">{lab}</a>'
    body+='<div class="pager">'+(P(i-1,f'‹ Unit {n-1}') if i else '<span></span>')+(P(i+1,f'Unit {n+1} ›') if i+1<len(B['units']) else '<span></span>')+'</div>'
    write(f'unit-{n}/index.html',page(f'Unit {n}: {u["title"]}','../',body))
    for j,m in enumerate(mods):
        pd=m.get('pdfs',[]); V=json.loads((MAT/m['vocab']).read_text('utf8')) if m.get('vocab') else None
        b=f'<nav class="crumb"><a href="../../">Contents</a> › <a href="../">Unit {n}</a> › {e(m["label"])}</nav><h1>{e(m["title"])}</h1><p class="mute">{e(m["text"])}</p>'
        b+='<div class="goal"><b>In this module you will learn to</b><ul>'+''.join(f'<li>{e(a)}</li>' for a in m['aims'])+f'</ul></div><h2>Work on the text</h2><div class="btns"><a class="btn p" data-lab href="{B["apps"]}{m["app"]}">Open the {e(m["kind"])}</a>'
        b+=''.join(f'<button class="btn" data-pdf="{q}">{e(l)} (PDF)</button>' for q,(l,_) in enumerate(pd))+'</div>'
        if V:
            b+='<h2>Vocabulary</h2><div class="btns"><button class="btn" id="copy">Copy words</button><button class="btn" id="share">Share file</button>'+f'<a class="btn" href="{B["apps"]}vocab-trainer/">Open the Vocab Trainer</a></div><p id="msg" class="mute" aria-live="polite"></p>'
            b+='<table><tr><th>English</th><th>German</th><th>Definition</th></tr>'+''.join(f'<tr><td><b>{e(w["en"])}</b></td><td>{e(w["de"])}</td><td>{e(w["def"])}</td></tr>' for w in V['words'])+'</table>'
        else: b+=f'<h2>Vocabulary</h2><p>You find and collect the words for this module in the {e(m["kind"])}.</p>'
        L=lambda q,t:f'<a href="../{mods[q]["id"]}/">{t}</a>'
        b+='<div class="pager">'+(L(j-1,'‹ '+e(mods[j-1]['title'])) if j else '<span></span>')+(L(j+1,e(mods[j+1]['title'])+' ›') if j+1<len(mods) else '<span></span>')+'</div>'
        s=SCRIPT%(js([[os.path.basename(f),base64.b64encode((MAT/f).read_bytes()).decode()] for _,f in pd]),js(V))
        write(f'unit-{n}/{m["id"]}/index.html',encrypt(m['title'],page(m['title'],'../../',b,True,s)))
print('built')
