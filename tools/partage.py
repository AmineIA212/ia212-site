"""Crée les images de partage (1200 x 630) dans partage/ : lectures longues et articles du jour en
français, anglais et arabe, brèves en français seulement (les autres utilisent og.png).
Usage : python3 tools/partage.py [--tout]   (lancé automatiquement par build.py ; ne refait pas une image existante)"""
import asyncio, base64, html, json, os, re, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = lambda p: base64.b64encode(open(ROOT + "/polices/" + p, "rb").read()).decode()
FF = lambda n, p: f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{f(p)})}}"
CSS = FF("K", "reem-kufi-latin-700-normal.woff2") + FF("F", "figtree-latin-700-normal.woff2") + FF("A", "ibm-plex-sans-arabic-arabic-700-normal.woff2") + """
*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;background:#000;color:#fff;font:700 32px F,A;padding:54px 62px;display:flex;flex-direction:column;border:14px solid #eaff00}
.k{background:#eaff00;color:#000;align-self:flex-start;border-radius:99px;padding:10px 28px;font-size:30px}
h1{font:700 82px/1.1 K,A;margin:auto 0;text-wrap:balance;word-spacing:.09em}[dir=rtl] h1{font-family:A;line-height:1.3;word-spacing:0}.b{display:flex;justify-content:space-between;align-items:center}.l{font:700 56px/1 K}.l b{color:#eaff00}"""
KL = {"fr": "Comprendre l'IA", "en": "Understanding AI", "ar": "لنفهم الذكاء الاصطناعي"}
NB = lambda t: re.sub(r" ([:;?!%»])", "\u00a0\\1", t).replace("« ", "«\u00a0")


def jobs():
    J = lambda n: json.load(open(f"{ROOT}/{n}", encoding="utf-8"))
    for x in J("lectures.json")["lectures"]:
        for lg in KL:
            yield x["id"], lg, KL[lg], x["t"][lg]
    for a in J("articles.json")["articles"]:
        if a.get("type") == "analyse":
            for lg in KL:
                yield a["slug"], lg, (a.get("tag") or {}).get(lg) or "IA212", a["t"][lg]
        else:
            yield a["slug"], "fr", ("Maroc" if a["c"] == "maroc" else "International") + " · Actualité IA", a["t"]["fr"]


async def main():
    os.makedirs(ROOT + "/partage", exist_ok=True)
    todo = [j for j in jobs() if "--tout" in sys.argv or not os.path.exists(f"{ROOT}/partage/{j[0]}-{j[1]}.png")]
    if not todo:
        return
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1200, "height": 630})
        for i, lg, k, t in todo:
            t = NB(t) if lg == "fr" else t
            await pg.set_content(f"<html dir={'rtl' if lg == 'ar' else 'ltr'}><meta charset=utf-8><style>{CSS}</style><div class=k>{html.escape(k)}</div><h1>{html.escape(t)}</h1><div class=b><span class=l dir=ltr><b>IA</b>212</span><span dir=ltr>ia212.news</span></div>")
            await pg.evaluate("async()=>{await document.fonts.ready;const h=document.querySelector('h1');let s=82;while((h.scrollHeight>370||h.scrollWidth>h.clientWidth)&&s>40){s-=3;h.style.fontSize=s+'px'}}")
            out = f"{ROOT}/partage/{i}-{lg}.png"
            await pg.screenshot(path=out)
            try:  # fichier 3 à 4 fois plus léger si Pillow est présent
                from PIL import Image
                Image.open(out).convert("RGB").quantize(32).save(out, optimize=True)
            except ImportError:
                pass
        await b.close()
    print(f"{len(todo)} images de partage créées")

asyncio.run(main())
