"""Crée un organigramme IA212 (1080 x 1350) : 2 à 4 branches, 2 à 3 organisations par branche (8 à 9 au total).
Usage : python3 tools/organigramme.py donnees.json sortie.png
donnees.json : {"titre","jaune":"mots du titre en jaune","sous","date","branches":[{"nom","orgs":[{"n","u","s":1 (en service) ou 0 (en test ou en déploiement)}]}],"sources","statut":false (facultatif : masque la légende en service / en test)}"""
import json,sys,html,asyncio,base64,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f=lambda p:base64.b64encode(open(ROOT+'/tools/fonts/'+p,'rb').read()).decode()
d=json.load(open(sys.argv[1],encoding='utf-8')); E=html.escape
t=E(d['titre']).replace(E(d.get('jaune','')) or '\0',f"<b>{E(d.get('jaune',''))}</b>",1)
B=''.join(f"<section><div class=br><span>{E(b['nom'])}</span></div><div class=lv>"+''.join(f"<div class=o><i class={'on' if o.get('s',1) else 'off'}></i><div><h2>{E(o['n'])}</h2><p>{E(o['u'])}</p></div></div>" for o in b['orgs'])+"</div></section>" for b in d['branches'])
H=f"""<!doctype html><meta charset=utf-8><style>
@font-face{{font-family:K;src:url(data:font/woff2;base64,{f('reem-kufi-latin-700-normal.woff2')})}}
@font-face{{font-family:F;font-weight:500;src:url(data:font/woff2;base64,{f('figtree-latin-500-normal.woff2')})}}
@font-face{{font-family:F;font-weight:700;src:url(data:font/woff2;base64,{f('figtree-latin-700-normal.woff2')})}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1350px;background:#000;color:#fff;font:500 28px/1.3 F;padding:46px 54px 38px;display:flex;flex-direction:column}}
.top{{display:flex;justify-content:space-between;align-items:center;font-size:26px;color:#bbb}}
.logo{{font:700 48px/1 K;color:#fff}} .logo b,h1 b{{color:#eaff00;font-weight:700}}
h1{{font:700 58px/1.1 K;word-spacing:.08em;margin:20px 0 8px;text-wrap:balance}} .sous{{color:#cfcfcf;font-size:29px}}
main{{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-between;margin:22px 0 18px;padding-left:30px;position:relative}}
main>s{{position:absolute;left:0;width:4px;background:#eaff00}}
section{{display:flex;align-items:center;position:relative}}
.br{{width:176px;flex:none;position:relative}} .br span{{display:flex;align-items:center;justify-content:center;text-align:center;min-height:86px;background:#eaff00;color:#000;font:700 26px/1.12 F;border-radius:14px;padding:10px 12px}}
.br:before{{content:"";position:absolute;left:-30px;width:30px;top:50%;height:4px;margin-top:-2px;background:#eaff00}}
.lv{{flex:1;margin-left:56px;position:relative}} .lv:before{{content:"";position:absolute;left:-56px;width:26px;top:50%;height:3px;margin-top:-1px;background:#777}}
.o{{position:relative;padding:calc(7px*var(--z,1)*var(--z,1)*var(--z,1)) 0;display:flex;align-items:center}}
.o:before{{content:"";position:absolute;left:-30px;width:30px;top:50%;height:3px;margin-top:-1px;background:#777}}
.o:after{{content:"";position:absolute;left:-30px;width:3px;top:0;bottom:0;background:#777}} .o:first-child:after{{top:50%}} .o:last-child:after{{bottom:50%}}
.o i{{width:24px;height:24px;border-radius:50%;flex:none;margin-right:20px;border:4px solid #eaff00;position:relative;z-index:1;background:#000}} .o i.on,.lg i.on{{background:#eaff00}}
h2{{font:700 calc(35px*var(--z,1))/1.12 F}} .o p{{font-size:calc(27px*var(--z,1));line-height:1.22;text-wrap:balance;color:#d2d2d2;margin-top:3px}}
.lg[hidden]{{display:none!important}} .lg{{display:flex;gap:44px;font-size:25px;align-items:center}} .lg span{{display:flex;align-items:center;gap:12px}} .lg i{{width:20px;height:20px;border-radius:50%;border:4px solid #eaff00}}
.src{{font-size:21px;line-height:1.35;color:#a8a8a8;margin:14px 0 18px}} .bot{{display:flex;justify-content:space-between;border-top:3px solid #fff;padding-top:20px;font-weight:700;font-size:27px}}
</style><div class=top><div class=logo><b>IA</b>212</div><div>{E(d['date'])}</div></div><h1>{t}</h1><div class=sous>{E(d['sous'])}</div><main><s></s>{B}</main>
<div class=lg{'' if d.get('statut',True) else ' hidden'}><span><i class=on></i>En service</span><span><i></i>En test ou en déploiement</span></div><div class=src>{E(d['sources'])}</div><div class=bot><span>L'IA au Maroc et dans le monde</span><span>ia212.news</span></div>"""
async def go():
  async with async_playwright() as p:
    b=await p.chromium.launch(); g=await b.new_page(viewport={'width':1080,'height':1350})
    await g.set_content(H); await g.evaluate("document.fonts.ready")
    o=await g.evaluate("""()=>{const m=document.querySelector('main');let z=1.5;const R=document.documentElement.style;R.setProperty('--z',z);const over=()=>[...m.children].reduce((a,e)=>e.tagName=='SECTION'?a+e.offsetHeight+22:a,0)>m.clientHeight||[...document.querySelectorAll('.o p')].some(e=>e.scrollWidth>e.clientWidth);while(over()&&z>1){z=Math.max(1,z-.02);R.setProperty('--z',z)} const r=[...document.querySelectorAll('.br')].map(e=>{const q=e.getBoundingClientRect();return q.top+q.height/2-m.getBoundingClientRect().top}),s=m.querySelector('s');s.style.top=r[0]-2+'px';s.style.height=r[r.length-1]-r[0]+4+'px';return [m.scrollHeight-m.clientHeight,document.documentElement.scrollHeight-1350,document.documentElement.scrollWidth-1080]}""")
    await g.screenshot(path=sys.argv[2]); print(o); await b.close()
    if max(o)>0: sys.exit("texte trop long, raccourcis-le")
asyncio.run(go())
