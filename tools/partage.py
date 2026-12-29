"""Crée les images de partage (1200 x 630, français et anglais) des lectures longues dans partage/.
Usage : python3 tools/partage.py   (ne recrée pas une image existante, sauf avec --tout)
L'arabe utilise l'image générale du site (og.png), faute de police arabe dans tools/fonts."""
import asyncio, base64, html, json, os, re, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = lambda p: base64.b64encode(open(ROOT + "/tools/fonts/" + p, "rb").read()).decode()
CSS = f"""@font-face{{font-family:K;src:url(data:font/woff2;base64,{f('reem-kufi-latin-700-normal.woff2')})}}
@font-face{{font-family:F;src:url(data:font/woff2;base64,{f('figtree-latin-700-normal.woff2')})}}
*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:630px;background:#000;color:#fff;font:700 32px F;padding:56px 64px;display:flex;flex-direction:column;border:14px solid #eaff00}}
.k{{background:#eaff00;color:#000;align-self:flex-start;border-radius:99px;padding:10px 28px;font-size:30px}}
h1{{font:700 82px/1.08 K;margin:auto 0;text-wrap:balance;word-spacing:.09em}}.b{{display:flex;justify-content:space-between;align-items:center}}.l{{font:700 56px/1 K}}.l b{{color:#eaff00}}"""
K = {"fr": "Comprendre l'IA", "en": "Understanding AI"}
NB = lambda t: re.sub(r" ([:;?!%»])", "\u00a0\\1", t).replace("« ", "«\u00a0")


async def main():
    os.makedirs(ROOT + "/partage", exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        for x in json.load(open(ROOT + "/lectures.json", encoding="utf-8"))["lectures"]:
            for lg in K:
                out = f"{ROOT}/partage/{x['id']}-{lg}.png"
                if os.path.exists(out) and "--tout" not in sys.argv:
                    continue
                await pg.set_content(f"<meta charset=utf-8><style>{CSS}</style><div class=k>{html.escape(K[lg])}</div><h1>{html.escape(NB(x['t'][lg]))}</h1><div class=b><span class=l><b>IA</b>212</span><span>ia212.news</span></div>")
                await pg.evaluate("async()=>{await document.fonts.ready;const h=document.querySelector('h1');let s=82;while((h.scrollHeight>370||h.scrollWidth>h.clientWidth)&&s>40){s-=3;h.style.fontSize=s+'px'}}")
                await pg.screenshot(path=out)
                print(out)
        await b.close()

asyncio.run(main())
