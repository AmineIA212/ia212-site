"""Crée les 4 visuels du jour (chiffre, mot, top3, et astuce pour Facebook) (1080 x 1350) à partir de news.json.
Usage : python3 tools/visuels.py <dossier de sortie>
jour.top3 (facultatif) : 3 titres français exacts de "une" ou "items"."""
import json,sys,html,asyncio,base64,os
from playwright.async_api import async_playwright
import re
E=lambda t:re.sub(r'(\d) (MW|GW|%|millions?|milliards?)','\\1\u00a0\\2',html.escape(t)).replace('W-Adviser','W\u2011Adviser')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
d=json.load(open(ROOT+'/news.json',encoding='utf-8')); J=d['jour']
MO="janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
y,m,dd=J['d'].split('-'); DATE=f"{int(dd)} {MO[int(m)-1]} {y}"
f=lambda p:base64.b64encode(open(ROOT+'/tools/fonts/'+p,'rb').read()).decode()
CSS=f"""@font-face{{font-family:K;src:url(data:font/woff2;base64,{f('reem-kufi-latin-700-normal.woff2')})}}
@font-face{{font-family:F;font-weight:500;src:url(data:font/woff2;base64,{f('figtree-latin-500-normal.woff2')})}}
@font-face{{font-family:F;font-weight:700;src:url(data:font/woff2;base64,{f('figtree-latin-700-normal.woff2')})}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1080px;height:1350px;font-family:F;font-weight:500;padding:84px;display:flex;flex-direction:column;background:#000;color:#fff}}
.top,.bot{{display:flex;justify-content:space-between;align-items:center;font-size:32px}}
.logo{{font:700 60px/1 K}} .logo b{{color:#eaff00}}
main{{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center}}
h1{{word-spacing:.1em;font:700 56px/1.15 K;margin-bottom:24px}}
.big{{font:700 330px/1 K;color:#eaff00;white-space:nowrap;margin-bottom:44px;width:max-content}}
p{{font-size:46px;line-height:1.38}}
.ti{{font:700 104px/1.08 K;color:#eaff00;margin:6px 0 44px;text-wrap:balance}} .ou{{align-self:flex-start;margin-top:40px;background:#eaff00;color:#000;font-weight:700;font-size:38px;border-radius:99px;padding:14px 36px}}
.src{{font-size:30px;margin-top:36px;opacity:.7}}
.bot{{font-weight:700;border-top:3px solid currentColor;padding-top:32px}}
.y{{background:#eaff00;color:#000}} .y .logo b,.y .big{{color:#000}}
ol{{list-style:none}} li{{display:flex;gap:40px;padding:30px 0;border-top:2px solid #333}} li:first-child{{border:0}}
li i{{font:700 104px/.95 K;color:#eaff00;width:74px;flex:none}} li b{{font:700 43px/1.25 F;display:block}} li span{{display:block;font-size:29px;color:#a9a9a9;margin-top:12px}}
"""
def page(cls,main): return f"""<!doctype html><meta charset=utf-8><style>{CSS}</style><body class="{cls}"><div class=top><div class=logo><b>IA</b>212</div><div>{DATE}</div></div><main>{main}</main><div class=bot><span>L'IA au Maroc et dans le monde</span><span>ia212.news</span></div>"""
c=J['chiffre']; w=J['mot']
by={i['t']['fr']:i for i in [d['une']]+d['items']}
top=[by[t] for t in J.get('top3',[]) if t in by]
if len(top)!=3: top=[d['une']]+[i for i in sorted(d['items'],key=lambda x:x['d'],reverse=True) if i['t']['fr']!=d['une']['t']['fr']][:2]
P={'chiffre':page('',f"<h1>Le chiffre du jour</h1><div class=big>{E(c['v']['fr'])}</div><p>{E(c['l']['fr'])}</p><div class=src>Source : {E(c['u'][0])}</div>"),
'mot':page('y',f"<h1>Le mot du jour</h1><div class=big>{E(w['w']['fr'])}</div><p>{E(w['def']['fr'])}</p>"),
'astuce':page('',f"<h1>L'astuce du jour</h1><div class=ti>{E(J['prompt']['titre']['fr'])}</div><p>Un texte tout prêt, à copier dans ChatGPT, Gemini ou un autre assistant.</p><p class=ou>Il est dans la publication</p>"),
'top3':page('',"<h1>3 actus IA à retenir</h1><ol>"+"".join(f"<li><i>{n}</i><div><b>{E(t['t']['fr'])}</b><span>{'Maroc' if t['c']=='maroc' else 'International'} · {E(t['u'][0][0])}</span></div></li>" for n,t in enumerate(top,1))+"</ol>")}
async def go():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1080,'height':1350})
    for k,h in P.items():
      await pg.set_content(h); await pg.evaluate("document.fonts.ready")
      o=await pg.evaluate("""()=>{const g=document.querySelector('.big');if(g){let s=330;while(g.offsetWidth>912&&s>60)g.style.fontSize=(s-=4)+'px'}
       const m=document.querySelector('main');
       let z=1;while(m.scrollHeight>m.clientHeight&&z>.6){z-=.04;m.style.zoom=z}
       return [m.scrollHeight-m.clientHeight,document.body.scrollWidth]}""")
      await pg.screenshot(path=f"{OUT}/ia212-{J['d']}-{k}.png"); print(k,o)
      if o[0]>0 or o[1]>1080: sys.exit(f"{k} : texte trop long, raccourcis-le")
    await b.close()
asyncio.run(go())
