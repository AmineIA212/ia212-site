"""Crée les 3 visuels du jour (1080 x 1350) à partir de news.json.
Usage : python3 tools/visuels.py <dossier de sortie> [ar]   (ar : visuels en arabe, fichiers en -ar.png)
jour.top3 (facultatif) : 3 titres français exacts de "une" ou "items"."""
import json,sys,html,asyncio,base64,os
from playwright.async_api import async_playwright
import re
E=lambda t:re.sub(r'(\d) (MW|GW|%|millions?|milliards?)','\\1\u00a0\\2',html.escape(t)).replace('W-Adviser','W\u2011Adviser')
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=sys.argv[1]; LG='ar' if 'ar' in sys.argv[2:] else 'fr'; AR=LG=='ar'; os.makedirs(OUT,exist_ok=True)
d=json.load(open(ROOT+'/news.json',encoding='utf-8')); J=d['jour']
MO="janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
if AR: MO="يناير فبراير مارس أبريل ماي يونيو يوليوز غشت شتنبر أكتوبر نونبر دجنبر".split()
W=dict(ch="رقم اليوم",mo="كلمة اليوم",t3="3 أخبار للذكاء الاصطناعي لا تفوتك",src="المصدر:",ma="المغرب",w="دولي",bot="الذكاء الاصطناعي في المغرب والعالم") if AR else dict(ch="Le chiffre du jour",mo="Le mot du jour",t3="3 actus IA à retenir",src="Source :",ma="Maroc",w="International",bot="L'IA au Maroc et dans le monde")
B=(lambda t:f"<bdi>{E(t)}</bdi>") if AR else E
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
h1{{font:700 56px/1.15 K;margin-bottom:24px}}
.big{{font:700 330px/1 K;color:#eaff00;white-space:nowrap;margin-bottom:44px;width:max-content}}
p{{font-size:46px;line-height:1.38}}
.src{{font-size:30px;margin-top:36px;opacity:.7}}
.bot{{font-weight:700;border-top:3px solid currentColor;padding-top:32px}}
.y{{background:#eaff00;color:#000}} .y .logo b,.y .big{{color:#000}}
ol{{list-style:none}} li{{display:flex;gap:40px;padding:30px 0;border-top:2px solid #333}} li:first-child{{border:0}}
li i{{font:700 104px/.95 K;color:#eaff00;width:74px;flex:none}} li b{{font:700 43px/1.25 F;display:block}} li span{{display:block;font-size:29px;color:#a9a9a9;margin-top:12px}}
"""
if AR: CSS+=f"""@font-face{{font-family:KA;src:url(data:font/woff2;base64,{f('reem-kufi-arabic-700-normal.woff2')})}}
@font-face{{font-family:PA;font-weight:500;src:url(data:font/woff2;base64,{f('ibm-plex-sans-arabic-arabic-500-normal.woff2')})}}
@font-face{{font-family:PA;font-weight:700;src:url(data:font/woff2;base64,{f('ibm-plex-sans-arabic-arabic-700-normal.woff2')})}}
body{{font-family:F,PA}} h1,.big{{font-family:K,KA}} .big{{line-height:1.3}} li b{{font-family:F,PA;line-height:1.4}} p{{line-height:1.6}} .logo{{direction:ltr}}
"""
def page(cls,main): return f"""<!doctype html><meta charset=utf-8><style>{CSS}</style><body class="{cls}"{" dir=rtl lang=ar" if AR else ""}><div class=top><div class=logo><b>IA</b>212</div><div>{DATE}</div></div><main>{main}</main><div class=bot><span>{W['bot']}</span><span>ia212.news</span></div>"""
c=J['chiffre']; w=J['mot']
by={i['t']['fr']:i for i in [d['une']]+d['items']}
top=[by[t] for t in J.get('top3',[]) if t in by]
if len(top)!=3: top=[d['une']]+[i for i in sorted(d['items'],key=lambda x:x['d'],reverse=True) if i['t']['fr']!=d['une']['t']['fr']][:2]
P={'chiffre':page('',f"<h1>{W['ch']}</h1><div class=big>{B(c['v'][LG])}</div><p>{E(c['l'][LG])}</p><div class=src>{W['src']} {B(c['u'][0])}</div>"),
'mot':page('y',f"<h1>{W['mo']}</h1><div class=big>{B(w['w'][LG])}</div><p>{E(w['def'][LG])}</p>"),
'top3':page('',f"<h1>{W['t3']}</h1><ol>"+"".join(f"<li><i>{n}</i><div><b>{E(t['t'][LG])}</b><span>{W['ma'] if t['c']=='maroc' else W['w']} · {B(t['u'][0][0])}</span></div></li>" for n,t in enumerate(top,1))+"</ol>")}
async def go():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1080,'height':1350})
    for k,h in P.items():
      await pg.set_content(h); await pg.evaluate("document.fonts.ready")
      o=await pg.evaluate("""()=>{const g=document.querySelector('.big');if(g){let s=330;while(g.offsetWidth>912&&s>60)g.style.fontSize=(s-=4)+'px'}
       const m=document.querySelector('main');
       let z=1;while(m.scrollHeight>m.clientHeight&&z>.6){z-=.04;m.style.zoom=z}
       return [m.scrollHeight-m.clientHeight,document.body.scrollWidth]}""")
      await pg.screenshot(path=f"{OUT}/ia212-{J['d']}-{k}{'-ar' if AR else ''}.png"); print(k,o)
      if o[0]>0 or o[1]>1080: sys.exit(f"{k} : texte trop long, raccourcis-le")
    await b.close()
asyncio.run(go())
