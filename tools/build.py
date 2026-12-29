#!/usr/bin/env python3
"""Génère une page par actu (fr, en, ar), la page Archives et les plans du site.

Usage : python3 tools/build.py   (depuis la racine du dépôt)
Les pages déjà créées ne sont jamais supprimées : articles.json garde
la liste de toutes les actus publiées, même après leur sortie du fil.
"""
import html, json, os, re, subprocess, sys, unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://ia212.news"
LANGS = ["fr", "en", "ar"]
PREFIX = {"fr": "", "en": "/en", "ar": "/ar"}
MONTHS = {
    "fr": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "ماي", "يونيو", "يوليوز", "غشت", "شتنبر", "أكتوبر", "نونبر", "دجنبر"],
}
T = {
    "home": {"fr": "Accueil", "en": "Home", "ar": "الرئيسية"},
    "maroc": {"fr": "Maroc", "en": "Morocco", "ar": "المغرب"},
    "monde": {"fr": "International", "en": "World", "ar": "العالم"},
    "src": {"fr": "Sources", "en": "Sources", "ar": "المصادر"},
    "more": {"fr": "Les dernières actus IA", "en": "Latest AI news", "ar": "آخر أخبار الذكاء الاصطناعي"},
    "all": {"fr": "Toutes les actus", "en": "All the news", "ar": "كل الأخبار"},
    "arch": {"fr": "Archives des actus IA", "en": "AI news archive", "ar": "أرشيف أخبار الذكاء الاصطناعي"},
    "archd": {"fr": "Toutes les actualités de l'intelligence artificielle publiées par IA212, au Maroc et dans le monde.",
              "en": "Every artificial intelligence story published by IA212, in Morocco and around the world.",
              "ar": "كل أخبار الذكاء الاصطناعي التي نشرها IA212، في المغرب والعالم."},
    "nl_t": {"fr": "Ne ratez plus aucune actu de l'IA", "en": "Never miss another AI story", "ar": "لا تفوّت أي خبر عن الذكاء الاصطناعي"},
    "nl_p": {"fr": "L'essentiel de l'IA au Maroc et dans le monde, chaque lundi dans votre boîte mail. Gratuit.",
             "en": "The essentials of AI in Morocco and around the world, every Monday in your inbox. Free.",
             "ar": "خلاصة الذكاء الاصطناعي في المغرب والعالم، كل يوم اثنين في بريدك. مجاناً."},
    "nl_b": {"fr": "S'abonner gratuitement", "en": "Subscribe for free", "ar": "اشترك مجاناً"},
    "share": {"fr": "Partager :", "en": "Share:", "ar": "شارك:"},
    "tag": {"fr": "L'actualité de l'IA au Maroc et dans le monde", "en": "AI news from Morocco and the world", "ar": "أخبار الذكاء الاصطناعي من المغرب والعالم"},
    "ess": {"fr": "L'essentiel", "en": "Key points", "ar": "باختصار"},
    "orig": {"fr": "Article IA212", "en": "IA212 article", "ar": "مقال IA212"},
    "by": {"fr": "Par la rédaction IA212, avec l'aide d'outils d'IA, à partir des sources citées.",
           "en": "By the IA212 newsroom, with the help of AI tools, based on the sources cited.",
           "ar": "بقلم هيئة تحرير IA212، بالاستعانة بأدوات الذكاء الاصطناعي، انطلاقاً من المصادر المذكورة."},
    "legal": {"fr": "Résumés rédigés par IA212 à partir des articles cités, qui restent la propriété de leurs auteurs.",
              "en": "Summaries written by IA212 from the articles cited, which remain the property of their authors.",
              "ar": "ملخصات من تحرير IA212 انطلاقاً من المقالات المذكورة، التي تبقى ملكاً لأصحابها."},
}
E = lambda s: re.sub(r" ([:;?!%»])", "\u00a0\\1", html.escape(str(s), quote=True)).replace("« ", "«\u00a0")


def slugify(d, title):
    s = unicodedata.normalize("NFD", title)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = s[:70].rstrip("-")
    return f"{d}-{s}"


def md(text):
    out, ul = [], []
    def flush():
        if ul:
            out.append("<ul>" + "".join(ul) + "</ul>")
            ul.clear()
    inline = lambda x: re.sub(r"\[([^\]]+)\]\((https://ia212\.news/[^)\s]*)\)", r'<a href="\2">\1</a>', re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", E(x)))
    for block in re.split(r"\n\s*\n", text.strip()):
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("- "):
                ul.append("<li>" + inline(line[2:]) + "</li>")
                continue
            flush()
            if line.startswith("## "):
                out.append("<h2>" + inline(line[3:]) + "</h2>")
            else:
                out.append("<p>" + inline(line) + "</p>")
        flush()
    return "\n".join(out)


def fdate(d, lg):
    y, m, dd = (int(x) for x in d.split("-"))
    return f"{dd} {MONTHS[lg][m - 1]} {y}"


def path(slug, lg):
    return f"{PREFIX[lg]}/a/{slug}.html"


def tx(o, lg):
    if isinstance(o, dict):
        return o.get(lg) or o.get("fr") or ""
    return o or ""


CSS = """:root{color-scheme:dark;--bg:#000;--ink:#fff;--txt:#ededed;--mut:#c4c4c4;--rule:#3a3a3a;--y:#eaff00;--acc:#eaff00;--card:#131313;--soft:#1c1c1c}
:root.clair{color-scheme:light;--bg:#fbfaf5;--ink:#0b0b0b;--txt:#1c1c1c;--mut:#4d4d4d;--rule:#cfcdc2;--acc:#0b0b0b;--card:#fff;--soft:#ecebe2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.6 Figtree,"IBM Plex Sans Arabic",system-ui,sans-serif}
[dir=rtl] body,[dir=rtl]{font-family:"IBM Plex Sans Arabic",Figtree,system-ui,sans-serif}
:focus-visible{outline:3px solid var(--acc);outline-offset:3px}
a{color:var(--acc);text-underline-offset:4px}.w{max-width:760px;margin:0 auto;padding:0 max(5vw,16px)}main.large{max-width:1080px}
html[data-z="1"] main{zoom:1.15}html[data-z="2"] main{zoom:1.32}
header{border-bottom:1px solid var(--rule)}header .w{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;padding-block:10px;max-width:1240px}
.logo{font:700 30px "Reem Kufi",Figtree,sans-serif;color:var(--ink);text-decoration:none;letter-spacing:.01em}.logo b{color:var(--acc)}
.mn{display:flex;flex-wrap:wrap;gap:0 4px;margin-inline-start:auto}.mn a{color:var(--ink);text-decoration:none;font-weight:600;font-size:17px;padding:10px;border-radius:8px}.mn a:hover{background:var(--soft)}.mn a[aria-current]{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:8px;text-decoration-color:var(--acc)}
.lg{display:flex;gap:4px;background:var(--soft);border-radius:10px;padding:4px}.lg a{color:var(--ink);text-decoration:none;font-weight:700;font-size:16px;padding:8px 12px;border-radius:7px}.lg a[aria-current]{background:var(--y);color:#000}
.lect{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0 0}.lect button{font:600 16px Figtree,"IBM Plex Sans Arabic",sans-serif;min-height:46px;padding:0 16px;border-radius:10px;border:1px solid var(--mut);background:transparent;color:var(--ink);cursor:pointer}.lect button:hover{border-color:var(--acc);background:var(--soft)}
@media(max-width:860px){header .w{padding-block:8px 4px;gap:4px 10px}.lg{margin-inline-start:auto}.mn{order:3;flex:1 0 100%;margin:0 -6px;flex-wrap:nowrap;justify-content:space-between;gap:0;overflow-x:auto;scrollbar-width:none}.mn a{font-size:16px;padding:11px 6px;flex:none}}@media(max-width:420px){.mn{margin:0 -12px}.mn a{font-size:15px;padding-inline:3px}}
nav.bc{font-size:16px;color:var(--mut);margin:22px 0 10px}nav.bc a{color:var(--mut)}
.meta{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:16px;color:var(--mut)}
.tag{font-weight:700;font-size:15px;padding:3px 12px;border-radius:999px;background:var(--y);color:#000}.tag.monde{background:transparent;color:var(--ink);border:1px solid var(--ink)}
h1,h2,h3{text-wrap:balance;word-spacing:.1em}[dir=rtl] h1,[dir=rtl] h2,[dir=rtl] h3{word-spacing:0}h1{font:700 clamp(32px,5vw,46px)/1.15 "Reem Kufi",Figtree,sans-serif;margin:14px 0 18px}[dir=rtl] h1{font-family:"IBM Plex Sans Arabic",sans-serif;line-height:1.35}
.lead{font-size:21px;line-height:1.5;color:var(--txt);margin:0 0 22px}
.body{font-size:20px;line-height:1.7;color:var(--txt)}.body h2{font:700 27px/1.25 "Reem Kufi",Figtree,sans-serif;color:var(--ink);margin:36px 0 10px}[dir=rtl] .body h2{font-family:"IBM Plex Sans Arabic",sans-serif}
.body p{margin:0 0 18px}.body ul{margin:0 0 18px;padding-inline-start:22px}.body li{margin:8px 0}.body strong{color:var(--ink)}
.ess{background:var(--card);border-inline-start:5px solid var(--y);border-radius:8px;padding:16px 20px;margin:0 0 24px;font-size:19px}.ess strong{color:var(--acc)}.ess ul{margin:8px 0 0;padding-inline-start:20px}.ess li{margin:6px 0}
.by{font-size:16px;color:var(--mut);margin:8px 0 18px}.tag.orig{background:var(--ink);color:var(--bg)}
.src{border-top:1px solid var(--rule);padding-top:14px;font-size:17px}.src ul{margin:6px 0 0;padding-inline-start:20px}.src li{padding:5px 0}
.share{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center;font-size:17px;color:var(--mut);margin:18px 0}.share a{color:var(--ink);font-weight:700;padding:10px 2px}
.nl{background:var(--card);border:1px solid var(--acc);border-radius:16px;padding:24px;margin:32px 0;text-align:center}.nl h2{margin:0 0 6px;font:700 27px/1.2 "Reem Kufi",Figtree,sans-serif}[dir=rtl] .nl h2{font-family:"IBM Plex Sans Arabic",sans-serif}
.nl p{margin:0 0 14px;color:var(--txt)}.go{display:inline-flex;align-items:center;min-height:54px;padding:0 28px;border-radius:12px;background:var(--y);color:#000;font-weight:700;font-size:18px;text-decoration:none}
h2.more{font:700 26px "Reem Kufi",Figtree,sans-serif;margin:38px 0 8px}[dir=rtl] h2.more{font-family:"IBM Plex Sans Arabic",sans-serif}
ul.list{list-style:none;margin:0;padding:0}ul.list li{border-top:1px solid var(--rule);padding:14px 0}ul.list a{color:var(--ink);text-decoration:none;font-weight:600;font-size:19px;line-height:1.4;display:block}ul.list a:hover{text-decoration:underline}ul.list time{display:block;font-size:16px;color:var(--mut);margin-top:4px}
footer{border-top:1px solid var(--rule);margin-top:44px;padding:24px 0 40px;font-size:16px;color:var(--mut)}
"""
MENU = {"actu": {"fr": "Actualités", "en": "News", "ar": "الأخبار"}, "lect": {"fr": "Comprendre", "en": "Understand", "ar": "لنفهم"}, "ia2030": {"fr": "Maroc IA 2030", "en": "Morocco AI 2030", "ar": "المغرب 2030"},
        "arch": {"fr": "Archives", "en": "Archive", "ar": "الأرشيف"}}
LECT = {"z": {"fr": "Agrandir le texte", "en": "Larger text", "ar": "تكبير النص"}, "zn": {"fr": "Taille normale", "en": "Normal size", "ar": "الحجم العادي"},
        "c": {"fr": "Lire sur fond clair", "en": "Light background", "ar": "خلفية فاتحة"}, "cn": {"fr": "Lire sur fond noir", "en": "Black background", "ar": "خلفية سوداء"}}


def menu(lg, cur=""):
    p = PREFIX[lg]
    hr = {"actu": home_url(lg) + "#actu", "lect": p + "/comprendre.html", "ia2030": p + "/maroc-ia-2030.html", "arch": p + "/archives.html"}
    return '<nav class="mn" aria-label="Menu">' + "".join(f'<a href="{hr[k]}"{" aria-current=page" if k == cur else ""}>{E(MENU[k][lg])}</a>' for k in hr) + "</nav>"


def lect(lg):
    d = {k: v[lg] for k, v in LECT.items()}
    return f"""<div class="lect"><button type="button" id="lz">{E(d['z'])}</button><button type="button" id="lc">{E(d['c'])}</button></div>
<script>{{const h=document.documentElement,T={json.dumps(d, ensure_ascii=False)},z=document.getElementById("lz"),c=document.getElementById("lc"),S=(k,v)=>{{try{{localStorage.setItem(k,v)}}catch(e){{}}}};
const u=()=>{{z.textContent=h.dataset.z==="2"?T.zn:T.z;c.textContent=h.classList.contains("clair")?T.cn:T.c}};
z.onclick=()=>{{h.dataset.z=((+h.dataset.z||0)+1)%3;S("ia212-z",h.dataset.z);u()}};c.onclick=()=>{{h.classList.toggle("clair");S("ia212-c",h.classList.contains("clair")?1:0);u()}};u()}}</script>"""


def head(lg, title, desc, canon, alts, extra="", cur="", cls="", img="/og.png"):
    altl = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{alts[l]}">' for l in LANGS if l in alts)
    if "fr" in alts:
        altl += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts["fr"]}">'
    return f"""<!DOCTYPE html>
<html lang="{lg}" dir="{'rtl' if lg == 'ar' else 'ltr'}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}{" · IA212" if len(title) <= 60 else ""}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}{canon}">{altl}
<meta property="og:type" content="article"><meta property="og:site_name" content="IA212">
<meta property="og:url" content="{SITE}{canon}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{SITE}{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE}{img}">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><meta name="theme-color" content="#000000">
<link rel="stylesheet" href="/polices/polices.css">
<style>{CSS}</style>{extra}
<script>try{{const h=document.documentElement;localStorage.setItem("iamine-lang",h.lang);h.dataset.z=localStorage.getItem("ia212-z")||0;localStorage.getItem("ia212-c")==="1"&&h.classList.add("clair")}}catch(e){{}}</script>
</head>
<body>
<header><div class="w"><a class="logo" href="{home_url(lg)}"><b>IA</b>212</a>
{menu(lg, cur)}
<nav class="lg" aria-label="Langue">{''.join(f'<a href="{alts[l]}" hreflang="{l}"{" aria-current=page" if l == lg else ""}>{ {"fr": "FR", "en": "EN", "ar": "عربي"}[l]}</a>' for l in LANGS if l in alts)}</nav>
</div></header>
<main class="w{cls}">{lect(lg)}"""


def foot(lg):
    return f"""</main>
<footer><div class="w"><p>IA212 · {E(T['tag'][lg])}</p><p>{E(T['legal'][lg])}</p><p><a href="{PREFIX[lg] or ''}/archives.html">{E(T['arch'][lg])}</a> · <a href="{PREFIX[lg] or ''}/appels.html">{E(AP['nav'][lg])}</a> · contact.ia212news@gmail.com</p></div></footer>
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "218c6d8b914d428587def7918c4e3acc"}}'></script>
</body></html>
"""


def share(t, url):
    q = lambda x: quote(x, safe="")
    return (f'<a href="https://www.facebook.com/sharer/sharer.php?u={q(url)}" target="_blank" rel="noopener">Facebook</a><a href="https://wa.me/?text={q(t + " · IA212 " + url)}" target="_blank" rel="noopener">WhatsApp</a>'
            f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={q(url)}" target="_blank" rel="noopener">LinkedIn</a><a href="https://x.com/intent/post?text={q(t + " · IA212")}&amp;url={q(url)}" target="_blank" rel="noopener">X</a>')


def home_url(lg):
    return "/" if lg == "fr" else f"/{lg}/"


def partage(i, lg):
    img = f"/partage/{i}-{lg}.png"
    return img if os.path.exists(ROOT + img) else "/og.png"


def article(a, lg, latest):
    t, s = tx(a["t"], lg), tx(a["s"], lg)
    alts = {l: path(a["slug"], l) for l in LANGS}
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle", "headline": t[:110], "description": s,
        "inLanguage": lg, "datePublished": a["d"], "dateModified": a["d"],
        "mainEntityOfPage": SITE + path(a["slug"], lg), "image": [SITE + partage(a["slug"], lg)],
        "author": {"@type": "Organization", "name": "IA212", "url": SITE},
        "publisher": {"@type": "Organization", "name": "IA212", "logo": {"@type": "ImageObject", "url": SITE + "/icon-512.png"}},
        "isBasedOn": [u[1] for u in a.get("u", [])],
    }
    extra = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    cat = a["c"] if a["c"] in ("maroc", "monde") else "maroc"
    orig = a.get("type") == "analyse"
    kp = a.get("k", {}).get(lg) or []
    ess = ("<div class=\"ess\"><strong>" + E(T["ess"][lg]) + "</strong><ul>" + "".join("<li>" + E(x) + "</li>" for x in kp) + "</ul></div>") if kp else ""
    body = a.get("x", {}).get(lg) or ""
    bodyh = ("<div class=\"body\">" + md(body) + "</div>") if body else ""
    tagh = ("<span class=\"tag orig\">" + E(tx(a.get("tag"), lg) or T["orig"][lg]) + "</span>") if orig else ("<span class=\"tag " + cat + "\">" + E(T[cat][lg]) + "</span><span>" + E(tx(a["r"], lg)) + "</span>")
    url = SITE + path(a["slug"], lg)
    srcs = "".join(f'<li><a href="{E(u[1])}" target="_blank" rel="noopener">{E(u[0])}</a></li>' for u in a.get("u", []))
    more = "".join(
        f'<li><a href="{path(o["slug"], lg)}">{E(tx(o["t"], lg))}</a><time datetime="{o["d"]}">{fdate(o["d"], lg)}</time></li>'
        for o in latest if o["slug"] != a["slug"])[:]
    return head(lg, t, s[:160], path(a["slug"], lg), alts, extra, img=partage(a["slug"], lg)) + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a> › <a href="{PREFIX[lg] or ''}/archives.html">{E(T['all'][lg])}</a></nav>
<article>
<div class="meta">{tagh}<time datetime="{a['d']}">{fdate(a['d'], lg)}</time></div>
<h1>{E(t)}</h1>
<p class="lead">{E(s)}</p>
<p class="by">{E(T['by'][lg])}</p>
{ess}{bodyh}
<div class="src"><strong>{E(T['src'][lg])}</strong><ul>{srcs}</ul></div>
<div class="share"><span>{E(T['share'][lg])}</span>{share(t, url)}</div>
</article>
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<h2 class="more">{E(T['more'][lg])}</h2><ul class="list">{more}</ul>
""" + foot(lg)


def archives(arts, lg):
    alts = {l: f"{PREFIX[l]}/archives.html" for l in LANGS}
    items = "".join(
        f'<li><a href="{path(a["slug"], lg)}">{E(tx(a["t"], lg))}</a><time datetime="{a["d"]}">{fdate(a["d"], lg)} · {E(tx(a.get("tag"), lg) or T["orig"][lg]) if a.get("type") == "analyse" else E(T["maroc" if a["c"] == "maroc" else "monde"][lg])}</time></li>'
        for a in arts)
    return head(lg, T["arch"][lg], T["archd"][lg], alts[lg], alts, cur="arch") + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a></nav>
<h1>{E(T['arch'][lg])}</h1><p class="lead">{E(T['archd'][lg])}</p>
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<ul class="list">{items}</ul>
""" + foot(lg)


# ---- Appels à candidatures (appels.json) ----
AP = {
    "t": {"fr": "Start-up au Maroc : les appels à candidatures ouverts", "en": "Startups in Morocco: open calls for applications", "ar": "الشركات الناشئة بالمغرب: نداءات الترشيح المفتوحة"},
    "nav": {"fr": "Appels start-up", "en": "Startup calls", "ar": "نداءات الترشيح"},
    "d": {"fr": "Dates, montants et conditions des six organismes du programme public Startup Venture Building, réunis sur une seule page.",
          "en": "Dates, amounts and conditions for the six organisations in Morocco's public Startup Venture Building programme, all on one page.",
          "ar": "تواريخ ومبالغ وشروط الهيئات الست المشاركة في البرنامج العمومي Startup Venture Building، في صفحة واحدة."},
    "v": {"fr": "Dernière vérification : {}", "en": "Last checked: {}", "ar": "آخر تحقق: {}"},
    "open": {"fr": "Ouvert", "en": "Open", "ar": "مفتوح"}, "soon": {"fr": "Bientôt", "en": "Opening soon", "ar": "قريباً"},
    "closed": {"fr": "Fermé", "en": "Closed", "ar": "مغلق"}, "na": {"fr": "Date non annoncée", "en": "No date announced", "ar": "لم يُعلن عن التاريخ"},
    "left": {"fr": "J-{}", "en": "{} days left", "ar": "بقي {} يوماً"},
    "lim": {"fr": "Date limite", "en": "Deadline", "ar": "آخر أجل"}, "before": {"fr": "avant le {}", "en": "before {}", "ar": "قبل {}"},
    "ouv": {"fr": "Ouverture", "en": "Opens", "ar": "الافتتاح"},
    "was": {"fr": "Dernier appel clos le {}. Le prochain n'est pas annoncé.", "en": "Last call closed on {}. The next one has not been announced.", "ar": "أُغلق آخر نداء يوم {}. ولم يُعلن بعد عن النداء المقبل."},
    "nada": {"fr": "Aucune date publiée par l'organisme.", "en": "No date published by the organisation.", "ar": "لم تنشر الهيئة أي تاريخ."},
    "mo": {"fr": "Aide", "en": "Support", "ar": "الدعم"}, "du": {"fr": "Durée", "en": "Length", "ar": "المدة"}, "co": {"fr": "Conditions principales", "en": "Main conditions", "ar": "الشروط الأساسية"},
    "go": {"fr": "Voir la page du programme", "en": "See the programme page", "ar": "عرض صفحة البرنامج"},
    "none": {"fr": "Aucun appel ouvert en ce moment.", "en": "No open call at the moment.", "ar": "لا يوجد نداء مفتوح حالياً."},
    "nl_t": {"fr": "Être prévenu des prochains appels", "en": "Get notified of the next calls", "ar": "توصّل بإشعار عند النداءات المقبلة"},
    "nl_p": {"fr": "Les ouvertures et les dates limites, chaque lundi dans la newsletter IA212. Gratuit.", "en": "New calls and deadlines, every Monday in the IA212 newsletter (in French). Free.", "ar": "النداءات الجديدة وآخر الآجال، كل يوم اثنين في نشرة IA212 (بالفرنسية). مجاناً."},
    "warn": {"fr": "Les conditions peuvent changer. Vérifiez toujours le règlement de l'organisme avant de déposer un dossier. IA212 n'est lié à aucun de ces organismes.",
             "en": "Conditions can change. Always check the organisation's rules before applying. IA212 is not linked to any of these organisations.",
             "ar": "قد تتغير الشروط. تحقق دائماً من نظام الهيئة قبل إيداع ملفك. لا تربط IA212 أي علاقة بهذه الهيئات."},
}
APCSS = """.ap{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:20px;margin:0 0 14px}.ap.open{border:2px solid var(--acc)}
.aph{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}.aph h2{margin:0;font:700 24px/1.2 "Reem Kufi",Figtree,sans-serif;flex:1 1 200px}.aph small{display:block;font:600 15px Figtree,"IBM Plex Sans Arabic",sans-serif;color:var(--mut)}
.st{font-weight:700;font-size:16px;padding:4px 12px;border-radius:999px;border:1px solid #6b6b6b;color:var(--mut)}.open .st,.soon .st{background:var(--y);color:#000;border-color:var(--y)}
.ap dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:14px 0 0;font-size:18px}.ap dt{color:var(--mut)}.ap dd{margin:0}.ap p{margin:12px 0 0;font-size:18px;color:var(--txt)}
.ap details{margin-top:12px}.ap summary{cursor:pointer;font-weight:600;padding:8px 0}.ap ul{margin:4px 0 0;padding-inline-start:20px;font-size:18px}
.ap .l{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:12px;font-size:16px;color:var(--mut);align-items:center}.ap .l a.m{font-weight:700;font-size:18px;padding:8px 0}
@media(max-width:480px){.ap dl{grid-template-columns:1fr;gap:0}.ap dd{margin-bottom:8px}}
"""


def ap_state(a, today):
    if a.get("ouvre") and today < a["ouvre"]:
        return "soon"
    if not a.get("limite"):
        return "na"
    return "open" if (today < a["limite"] or (today == a["limite"] and not a.get("strict"))) else "closed"


def appels(data, lg, today):
    f = lambda k: E(AP[k][lg])
    alts = {l: f"{PREFIX[l]}/appels.html" for l in LANGS}
    order = {"open": 0, "soon": 1, "na": 2, "closed": 3}
    rows = sorted(data["appels"], key=lambda a: (order[ap_state(a, today)], a.get("limite") or "") if ap_state(a, today) != "closed" else (3, "".join(chr(255 - ord(c)) for c in a["limite"])))
    out = []
    for a in rows:
        st = ap_state(a, today)
        lim = a.get("limite")
        limt = (AP["before"][lg].format(fdate(lim, lg)) if a.get("strict") else fdate(lim, lg)) if lim else ""
        badge = AP[st][lg]
        if st == "open":
            n = (datetime.strptime(lim, "%Y-%m-%d") - datetime.strptime(today, "%Y-%m-%d")).days
            if n > 0:
                badge += " · " + AP["left"][lg].format(n)
        dl = ""
        if st in ("open", "soon"):
            if st == "soon":
                dl += f"<dt>{f('ouv')}</dt><dd>{E(fdate(a['ouvre'], lg))}</dd>"
            if lim:
                dl += f"<dt>{f('lim')}</dt><dd><strong>{E(limt)}</strong></dd>"
        for k, key in (("mo", "montant"), ("du", "duree")):
            if a.get(key):
                dl += f"<dt>{f(k)}</dt><dd>{E(tx(a[key], lg))}</dd>"
        info = f"<p>{E(AP['was'][lg].format(fdate(lim, lg)))}</p>" if st == "closed" else (f"<p>{f('nada')}</p>" if st == "na" else "")
        note = f"<p>{E(tx(a['note'], lg))}</p>" if a.get("note") else ""
        cond = "".join(f"<li>{E(tx(c, lg))}</li>" for c in a.get("cond", []))
        cond = f"<details{' open' if st == 'open' else ''}><summary>{f('co')}</summary><ul>{cond}</ul></details>" if cond else ""
        src = " · ".join(f'<a href="{E(u[1])}" target="_blank" rel="noopener">{E(u[0])}</a>' for u in a.get("u", []))
        out.append(f"""<article class="ap {st}" id="{E(a['id'])}"><div class="aph"><h2><span dir="ltr">{E(a['org'])}</span><small dir="ltr" style="text-align:{'right' if lg == 'ar' else 'left'}">{E(a['prog'])}</small></h2><span class="st">{E(badge)}</span></div>
{'<dl>' + dl + '</dl>' if dl else ''}{info}{note}{cond}
<div class="l"><a class="m" href="{E(a['lien'])}" target="_blank" rel="noopener">{f('go')} ↗</a><span>{E(T['src'][lg])} : {src}</span></div></article>""")
    none = "" if any(ap_state(a, today) == "open" for a in rows) else f"<p class=\"lead\">{f('none')}</p>"
    h = head(lg, AP["t"][lg], AP["d"][lg], alts[lg], alts, f"<style>{APCSS}</style>", cur="appels").replace('content="article"', 'content="website"')
    return h + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a></nav>
<h1>{f('t')}</h1><p class="lead">{f('d')}</p><p class="by">{E(AP['v'][lg].format(fdate(data['verifie'], lg)))}</p>{none}
{''.join(out)}
<section class="nl"><h2>{f('nl_t')}</h2><p>{f('nl_p')}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<p class="by">{f('warn')}</p>
""" + foot(lg)


# ---- Rubrique Comprendre l'IA (lectures.json) ----
LE = {
    "t": {"fr": "Comprendre l'IA", "en": "Understanding AI", "ar": "لنفهم الذكاء الاصطناعي"},
    "d": {"fr": "Des lectures plus longues, sans jargon, pour comprendre l'intelligence artificielle et bien s'en servir.",
          "en": "Longer reads, free of jargon, to understand artificial intelligence and use it well.",
          "ar": "قراءات أطول وبدون مصطلحات معقدة، لفهم الذكاء الاصطناعي وحسن استعماله."},
    "min": {"fr": "{} min de lecture", "en": "{} min read", "ar": "{} دقائق قراءة"},
    "maj": {"fr": "Vérifié le {}", "en": "Checked on {}", "ar": "آخر تحقق: {}"},
    "som": {"fr": "Dans cet article", "en": "In this article", "ar": "في هذا المقال"},
    "ret": {"fr": "À retenir", "en": "Key points", "ar": "الأهم"},
    "sh": {"fr": "Cet article peut aider un proche. Partagez-le.", "en": "This article could help someone close to you. Share it.", "ar": "قد يفيد هذا المقال أحد أقاربك. شاركه."},
    "oth": {"fr": "À lire aussi", "en": "Read next", "ar": "اقرأ أيضاً"},
    "go": {"fr": "Lire →", "en": "Read →", "ar": "اقرأ ←"},
    "m30": {"fr": "Maroc IA 2030 : le plan du pays en 5 minutes", "en": "Morocco AI 2030: the country's plan in 5 minutes", "ar": "المغرب والذكاء الاصطناعي 2030: خطة البلاد في 5 دقائق"},
}
LECSS = """.kick{display:inline-block;background:var(--y);color:#000;font-weight:700;font-size:16px;padding:4px 14px;border-radius:999px;text-decoration:none}
.lc{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:18px;margin:26px 0 0}.lc a{display:flex;flex-direction:column;gap:12px;background:var(--card);border:1px solid var(--rule);border-radius:18px;padding:26px;text-decoration:none;color:var(--ink)}.lc a:hover{border-color:var(--acc)}
.lc h2{margin:0;font:700 clamp(25px,3vw,31px)/1.2 "Reem Kufi",Figtree,sans-serif}[dir=rtl] .lc h2{font-family:"IBM Plex Sans Arabic",sans-serif;line-height:1.4}.lc p{margin:0;color:var(--txt);font-size:19px}.lc small{font-size:16px;color:var(--mut)}.lc b{margin-top:auto;color:var(--acc)}
.som{background:var(--card);border:1px solid var(--rule);border-radius:14px;padding:18px 22px;margin:0 0 28px}.som b{font-size:18px}.som ol{margin:8px 0 0;padding-inline-start:24px}.som li{padding:5px 0}.som a{color:var(--ink)}
.body h2{scroll-margin-top:20px}.sha{background:var(--card);border-radius:16px;border:1px solid var(--rule);padding:22px;margin:32px 0}.sha strong{display:block;font-size:20px;margin-bottom:12px}.sha div{display:flex;flex-wrap:wrap;gap:10px}.sha a{color:var(--ink);font-weight:700;text-decoration:none;border:1px solid var(--mut);border-radius:10px;padding:11px 18px}.sha a:hover{border-color:var(--acc);background:var(--soft)}
"""


def lmin(x, lg):
    return max(2, round(len(tx(x["body"], lg).split()) / 200))


def lcards(xs, lg):
    return '<div class="lc">' + "".join(f'<a href="{PREFIX[lg]}/comprendre/{x["id"]}.html"><small>{E(LE["min"][lg].format(lmin(x, lg)))}</small><h2>{E(tx(x["t"], lg))}</h2><p>{E(tx(x["chapo"], lg))}</p><b>{E(LE["go"][lg])}</b></a>' for x in xs) + "</div>"


def lectures(xs, lg):
    alts = {l: f"{PREFIX[l]}/comprendre.html" for l in LANGS}
    return head(lg, LE["t"][lg], LE["d"][lg], alts[lg], alts, f"<style>{LECSS}</style>", cur="lect", cls=" large").replace('content="article"', 'content="website"') + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a></nav>
<h1>{E(LE['t'][lg])}</h1><p class="lead">{E(LE['d'][lg])}</p>
{lcards(xs, lg)}
<ul class="list" style="margin-top:36px"><li><a href="{PREFIX[lg]}/maroc-ia-2030.html">{E(LE['m30'][lg])}</a></li></ul>
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
""" + foot(lg)


def lecture(x, xs, lg):
    alts = {l: f"{PREFIX[l]}/comprendre/{x['id']}.html" for l in LANGS}
    url, t = SITE + alts[lg], tx(x["t"], lg)
    img = partage(x["id"], lg)
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": t[:110], "description": tx(x["chapo"], lg), "inLanguage": lg, "datePublished": x["d"], "dateModified": x["maj"],
          "mainEntityOfPage": url, "image": [SITE + img], "author": {"@type": "Organization", "name": "IA212", "url": SITE},
          "publisher": {"@type": "Organization", "name": "IA212", "logo": {"@type": "ImageObject", "url": SITE + "/icon-512.png"}}, "isBasedOn": [u[1] for u in x["u"]]}
    heads, n = [], [0]
    def num(m):
        n[0] += 1
        heads.append((n[0], m.group(1)))
        return f'<h2 id="p{n[0]}">{m.group(1)}</h2>'
    body = re.sub(r"<h2>(.*?)</h2>", num, md(tx(x["body"], lg)))
    som = "".join(f'<li><a href="#p{i}">{h}</a></li>' for i, h in heads)
    src = "".join(f'<li><a href="{E(u[1])}" target="_blank" rel="noopener">{E(u[0])}</a></li>' for u in x["u"])
    extra = f"<style>{LECSS}</style>" + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    return head(lg, t, tx(x["chapo"], lg), alts[lg], alts, extra, cur="lect", img=img) + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a> › <a href="{PREFIX[lg]}/comprendre.html">{E(LE['t'][lg])}</a></nav>
<article><h1>{E(t)}</h1><p class="lead">{E(tx(x['chapo'], lg))}</p>
<p class="by">{E(LE['min'][lg].format(lmin(x, lg)))} · {E(LE['maj'][lg].format(fdate(x['maj'], lg)))}<br>{E(T['by'][lg])}</p>
<div class="ess"><strong>{E(LE['ret'][lg])}</strong><ul>{''.join('<li>' + E(k) + '</li>' for k in x['k'][lg])}</ul></div>
<nav class="som"><b>{E(LE['som'][lg])}</b><ol>{som}</ol></nav>
<div class="body">{body}</div>
<div class="sha"><strong>{E(LE['sh'][lg])}</strong><div>{share(t, url)}</div></div>
<div class="src"><strong>{E(T['src'][lg])}</strong><ul>{src}</ul></div></article>
<h2 class="more">{E(LE['oth'][lg])}</h2>{lcards([o for o in xs if o['id'] != x['id']][:2], lg)}
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
""" + foot(lg)


# ---- Dossier Maroc IA 2030 (dossier.json) ----
DO = {
    "t": {"fr": "Maroc IA 2030 : tout comprendre en 5 minutes", "en": "Morocco AI 2030: everything explained in 5 minutes", "ar": "المغرب والذكاء الاصطناعي 2030: كل شيء في 5 دقائق"},
    "k": {"fr": "Dossier", "en": "In depth", "ar": "ملف"},
    "d": {"fr": "Le plan du Maroc pour l'intelligence artificielle, expliqué simplement : ses objectifs, ses grandes étapes et ses centres de recherche.",
          "en": "Morocco's plan for artificial intelligence, simply explained: its goals, its key dates and its research centres.",
          "ar": "خطة المغرب للذكاء الاصطناعي بشرح بسيط: الأهداف، والمحطات الكبرى، ومراكز البحث."},
    "v": {"fr": "Page tenue à jour. Dernière vérification : {}", "en": "Kept up to date. Last checked: {}", "ar": "صفحة محيّنة. آخر تحقق: {}"},
    "som": {"fr": "Dans ce dossier", "en": "On this page", "ar": "في هذا الملف"},
    "s1": {"fr": "L'essentiel", "en": "The basics", "ar": "الأساسيات"},
    "s2": {"fr": "Les chiffres", "en": "The figures", "ar": "الأرقام"},
    "s2p": {"fr": "Ce sont des objectifs et des budgets annoncés, pas encore des résultats.", "en": "These are announced targets and budgets, not results yet.", "ar": "هذه أهداف وميزانيات معلنة، وليست نتائج محققة بعد."},
    "s3": {"fr": "2026, étape par étape", "en": "2026, step by step", "ar": "سنة 2026، خطوة بخطوة"},
    "s4": {"fr": "Les centres Jazari", "en": "The Jazari centres", "ar": "مراكز جزري"},
    "s4p": {"fr": "Jazari est le nom d'un réseau de centres qui réunissent universités, entreprises et administrations autour de l'IA. Certains sont encore en cours d'installation.",
            "en": "Jazari is the name of a network of centres bringing universities, companies and public services together around AI. Some are still being set up.",
            "ar": "جزري هو اسم شبكة من المراكز تجمع الجامعات والمقاولات والإدارات حول الذكاء الاصطناعي. وبعضها ما يزال في طور الإنشاء."},
    "s5": {"fr": "Vous avez une start-up ?", "en": "Do you run a startup?", "ar": "هل لديك شركة ناشئة؟"},
    "s5p": {"fr": "Les programmes publics d'aide, avec leurs dates limites et leurs conditions, sont réunis sur une page à part, vérifiée chaque semaine.",
            "en": "Public support programmes, with their deadlines and conditions, are gathered on a separate page, checked every week.",
            "ar": "برامج الدعم العمومية، بآجالها وشروطها، مجموعة في صفحة مستقلة نتحقق منها كل أسبوع."},
    "s5b": {"fr": "Voir les appels start-up", "en": "See the startup calls", "ar": "عرض نداءات الترشيح"},
    "s6": {"fr": "Nos articles sur le sujet", "en": "Our stories on this topic", "ar": "مقالاتنا حول الموضوع"},
}
DOCSS = """main h2{font:700 clamp(28px,4vw,38px)/1.2 "Reem Kufi",Figtree,sans-serif;margin:0 0 14px}[dir=rtl] main h2{font-family:"IBM Plex Sans Arabic",sans-serif;line-height:1.4}
main section{margin-top:56px;scroll-margin-top:20px}.kick{display:inline-block;background:var(--y);color:#000;font-weight:700;font-size:16px;padding:4px 14px;border-radius:999px}.int{max-width:62ch;color:var(--mut);margin:0 0 22px}
.som{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:26px 0 0}.som b{flex-basis:100%;font-size:17px;color:var(--mut)}.som a{border:1px solid var(--mut);border-radius:999px;color:var(--ink);text-decoration:none;font-weight:600;padding:10px 18px}.som a:hover{border-color:var(--acc);background:var(--soft)}
.qr{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:14px}.qr div{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:22px}.qr h3{margin:0 0 8px;font:700 23px "Reem Kufi",Figtree,sans-serif;color:var(--acc)}[dir=rtl] .qr h3{font-family:"IBM Plex Sans Arabic",sans-serif}.qr p{margin:0;font-size:19px;color:var(--txt)}
.ch{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:0 36px}.ch div{border-top:2px solid var(--ink);padding:18px 0 24px}.ch b{display:block;font:700 clamp(42px,5vw,54px)/1.1 "Reem Kufi",Figtree,sans-serif;color:var(--acc)}.ch p{margin:8px 0 6px;color:var(--txt)}.ch a{font-size:16px;color:var(--mut)}
.fr{list-style:none;margin:0;padding:0;border-inline-start:3px solid var(--rule);margin-inline-start:9px}.fr li{position:relative;padding:0 28px 26px}.fr li::before{content:"";position:absolute;inset-inline-start:-11px;top:6px;width:19px;height:19px;border-radius:50%;background:var(--y);border:3px solid var(--bg);box-shadow:0 0 0 2px var(--acc)}.fr time{display:block;font-weight:700;color:var(--acc)}.fr span{font-size:19px;color:var(--txt);display:block;max-width:62ch}.fr a{font-size:16px;color:var(--mut);margin-inline-end:14px}
.jz{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:14px}.jz div{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:22px}.jz h3{margin:0;font:700 23px/1.25 "Reem Kufi",Figtree,sans-serif}[dir=rtl] .jz h3{font-family:"IBM Plex Sans Arabic",sans-serif}.jz .ci{color:var(--acc);font-weight:700;margin:4px 0 10px}.jz p{margin:0;color:var(--txt)}.jz small{display:block;margin-top:12px;font-size:16px;color:var(--mut)}
.apx{background:var(--card);border:2px solid var(--acc);border-radius:16px;padding:26px}.apx p{max-width:62ch;margin:0 0 18px}
"""


def dossier(data, arts, lg):
    f = lambda k: E(DO[k][lg])
    alts = {l: f"{PREFIX[l]}/maroc-ia-2030.html" for l in LANGS}
    lk = lambda u: f'<a href="{E(u[1])}" target="_blank" rel="noopener">{E(T["src"][lg][:-1] if lg != "ar" else "المصدر")} : {E(u[0])}</a>'
    qr = "".join(f"<div><h3>{E(tx(x['q'], lg))}</h3><p>{E(tx(x['a'], lg))}</p></div>" for x in data["questions"])
    ch = "".join(f"<div><b>{E(tx(x['v'], lg))}</b><p>{E(tx(x['l'], lg))}</p>{lk(x['u'])}</div>" for x in data["chiffres"])
    fr = "".join(f"<li><time datetime=\"{x['d']}\">{fdate(x['d'], lg)}</time><span>{E(tx(x['t'], lg))}</span>{''.join(lk(u) for u in x.get('u', []))}</li>" for x in sorted(data["etapes"], key=lambda x: x["d"]))
    jz = "".join(f"<div><h3>{E(tx(x['n'], lg))}</h3><p class=\"ci\">{E(tx(x['c'], lg))}</p><p>{E(tx(x['p'], lg))}</p><small>{E(tx(x['s'], lg))}</small></div>" for x in data["jazari"])
    rel = [a for a in arts if re.search(r"IA 2030|Jazari|Rahhou|minist[eè]re de l'IA|loi sur l'IA", tx(a["t"], "fr") + " " + tx(a["s"], "fr")) and a["c"] == "maroc"][:8]
    rl = "".join(f'<li><a href="{path(a["slug"], lg)}">{E(tx(a["t"], lg))}</a><time datetime="{a["d"]}">{fdate(a["d"], lg)}</time></li>' for a in rel)
    src = "".join(f'<li><a href="{E(u[1])}" target="_blank" rel="noopener">{E(u[0])}</a></li>' for u in data["sources"])
    som = "".join(f'<a href="#{i}">{f(k)}</a>' for i, k in (("essentiel", "s1"), ("chiffres", "s2"), ("annee", "s3"), ("jazari", "s4"), ("startup", "s5")))
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": DO["t"][lg], "description": DO["d"][lg], "inLanguage": lg, "datePublished": "2026-12-29", "dateModified": data["maj"],
          "mainEntityOfPage": SITE + alts[lg], "image": [SITE + "/og.png"], "author": {"@type": "Organization", "name": "IA212", "url": SITE}, "publisher": {"@type": "Organization", "name": "IA212"}}
    extra = f"<style>{DOCSS}</style>" + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    return head(lg, DO["t"][lg], DO["d"][lg], alts[lg], alts, extra, cur="ia2030", cls=" large") + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a></nav>
<span class="kick">{f('k')}</span><h1>{f('t')}</h1><p class="lead" style="max-width:62ch">{f('d')}</p><p class="by">{E(DO['v'][lg].format(fdate(data['maj'], lg)))}</p>
<nav class="som"><b>{f('som')}</b>{som}</nav>
<section id="essentiel"><h2>{f('s1')}</h2><div class="qr">{qr}</div></section>
<section id="chiffres"><h2>{f('s2')}</h2><p class="int">{f('s2p')}</p><div class="ch">{ch}</div></section>
<section id="annee"><h2>{f('s3')}</h2><ol class="fr">{fr}</ol></section>
<section id="jazari"><h2>{f('s4')}</h2><p class="int">{f('s4p')}</p><div class="jz">{jz}</div></section>
<section id="startup" class="apx"><h2>{f('s5')}</h2><p>{f('s5p')}</p><a class="go" href="{PREFIX[lg]}/appels.html">{f('s5b')}</a></section>
<section><h2>{f('s6')}</h2><ul class="list">{rl}</ul></section>
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<div class="src"><strong>{E(T['src'][lg])}</strong><ul>{src}</ul></div>
""" + foot(lg)


# ---- Accueil : contenu lisible sans script, versions /en/ et /ar/, données allégées ----
HOME = {
    "en": ("IA212 · AI news from Morocco and the world", "Artificial intelligence news from Morocco and around the world, every morning, in English, French and Arabic.", "en_GB"),
    "ar": ("IA212 · أخبار الذكاء الاصطناعي في المغرب والعالم", "أخبار الذكاء الاصطناعي في المغرب والعالم، كل صباح، بالعربية والفرنسية والإنجليزية.", "ar_MA"),
}


def images():
    """Images de partage manquantes ; jamais bloquant (og.png sert de secours)."""
    cmd = [sys.executable, os.path.join(ROOT, "tools", "partage.py")]
    for essai in (0, 1):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        except Exception as e:
            print("images de partage non créées :", e)
            return
        if r.returncode == 0:
            print(r.stdout.strip() or "images de partage à jour")
            return
        if essai == 0 and "playwright" in r.stderr and "ModuleNotFoundError" in r.stderr:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "playwright"], capture_output=True)
            continue
        print("images de partage non créées :", r.stderr.strip()[-300:])
        return


def accueil(news, les):
    f = os.path.join(ROOT, "index.html")
    src = open(f, encoding="utf-8").read()
    I = {m[0]: json.loads("[" + m[1] + "]") for m in re.findall(r'^"([\w-]+)":\[(.*)\],?$', src, re.M)}
    items = sorted(news["items"], key=lambda i: i["d"], reverse=True)
    ma, mo = [i for i in items if i["c"] == "maroc"], [i for i in items if i["c"] != "maroc"]
    mix = []
    while ma or mo:
        for q in (ma, mo):
            if q:
                mix.append(q.pop(0))
    an = sorted(news.get("analyses", []), key=lambda a: a["d"], reverse=True)[0]
    sd = lambda d, lg: " ".join(fdate(d, lg).split()[:2])
    for n, lg in enumerate(LANGS):
        u = lambda k: E(I[k][n])
        pages = lambda c: "".join(f'<div class="pg{"" if k else " on"}"{" inert" if k else ""}>' + "".join(c[k:k + 3]) + "</div>" for k in range(0, len(c), 3))
        cards = [f'<a class="fk" href="{path(slugify(i["d"], i["t"]["fr"]), lg)}"><span class="meta"><span class="tag {i["c"]}">{u(i["c"])}</span><time datetime="{i["d"]}">{sd(i["d"], lg)}</time></span><h3>{E(tx(i["t"], lg))}</h3><p>{E(tx(i["s"], lg))}</p><span class="lr">{u("read")}</span></a>' for i in mix[:15]]
        lect = [f'<a class="cb" href="{PREFIX[lg]}/comprendre/{x["id"]}.html"><small>{lmin(x, "fr")} {u("min")}</small><h3>{E(tx(x["t"], lg))}</h3><p>{E(tx(x["chapo"], lg))}</p><span class="lr">{u("read")}</span></a>' for x in les[:15]]
        Z = {"ed": u("maj") + fdate(news["maj"], lg), "stage": pages(cards), "lst": pages(lect), "at": E(tx(an["t"], lg)), "ac": E(tx(an["chapo"], lg))}
        s = src
        for k, v in Z.items():
            s = re.sub(rf"<!--s:{k}-->.*?<!--/s-->", lambda m: f"<!--s:{k}-->{v}<!--/s-->", s, flags=re.S)
        s = s.replace('<div id="lst">', f'<div id="lst" style="--c:{min(3, len(lect))}">')
        s = re.sub(r'(id="artl" href=")[^"]*', lambda m: m.group(1) + path(slugify(an["d"], an["t"]["fr"]), lg), s)
        if lg == "fr":
            s = s.replace(f'<div id="lst" style="--c:{min(3, len(lect))}">', '<div id="lst">')
            out = f
        else:
            t, d, loc = HOME[lg]
            s = s.replace('<html lang="fr" dir="ltr">', f'<html lang="{lg}" dir="{"rtl" if lg == "ar" else "ltr"}" data-l="{lg}">')
            s = re.sub(r"<title>.*?</title>", f"<title>{E(t)}</title>", s, count=1)
            s = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + E(t), s)
            s = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', lambda m: m.group(1) + E(d), s)
            s = s.replace('content="fr_FR"', f'content="{loc}"').replace('<link rel="canonical" href="https://ia212.news/">', f'<link rel="canonical" href="https://ia212.news/{lg}/">').replace('og:url" content="https://ia212.news/"', f'og:url" content="https://ia212.news/{lg}/"')
            s = re.sub(r'<meta name="claude:search"[^>]*>\n', "", s)
            s = re.sub(r'(data-i="([\w-]+)"[^>]*>)([^<]*)(?=<)', lambda m: m.group(1) + (E(I[m.group(2)][n]) if m.group(2) in I else m.group(3)), s)
            for pg in ("comprendre", "maroc-ia-2030", "appels", "archives"):
                s = s.replace(f'href="/{pg}.html"', f'href="/{lg}/{pg}.html"')
            s = re.sub(r'((?:href|src)="|(?:fetch|GJ)\(")(?=[\w-]+(?:/[\w-]+)*\.(?:json|png|css)")', r"\1/", s)
            out = os.path.join(ROOT, lg, "index.html")
        open(out, "w", encoding="utf-8").write(s)
    J = {k: v for k, v in news["jour"].items() if k in ("d", "chiffre", "mot", "prompt")}
    leger = {"maj": news["maj"], "items": [{k: i[k] for k in ("c", "d", "r", "t", "s", "g") if k in i} for i in news["items"]], "jour": J,
             "analyses": [{**{k: an[k] for k in ("d", "tag", "t", "chapo") if k in an}, "n": len(tx(an["body"], "fr").split())}]}
    json.dump(leger, open(os.path.join(ROOT, "accueil.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def erreur404():
    h = head("fr", "Page introuvable", "Cette page n'existe pas ou a changé d'adresse.", "/404.html", {l: home_url(l) for l in LANGS}).replace("<title>", '<meta name="robots" content="noindex"><title>', 1)
    return h + """
<h1 style="margin-top:40px">Cette page n'existe pas</h1><p class="lead">Elle a peut-être changé d'adresse, ou le lien contient une erreur. Tout le reste est là :</p>
<p><a class="go" href="/">Revenir à l'accueil</a></p>
<ul class="list" style="margin-top:28px"><li><a href="/#actu">Les dernières actualités</a></li><li><a href="/comprendre.html">Comprendre l'IA</a></li><li><a href="/maroc-ia-2030.html">Maroc IA 2030</a></li><li><a href="/archives.html">Toutes les archives</a></li></ul>
<p class="by" style="margin-top:28px"><span lang="en">This page does not exist. <a href="/en/">Go to the home page</a></span><br><span lang="ar" dir="rtl">هذه الصفحة غير موجودة. <a href="/ar/">العودة إلى الرئيسية</a></span></p>
""" + foot("fr")


def main():
    news = json.load(open(os.path.join(ROOT, "news.json"), encoding="utf-8"))
    ap = os.path.join(ROOT, "articles.json")
    store = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else {"articles": []}
    known = {a["slug"]: a for a in store["articles"]}
    for it in news.get("items", []):
        if not tx(it.get("t"), "fr"):
            continue
        slug = slugify(it["d"], it["t"]["fr"])
        known[slug] = {"slug": slug, "c": it["c"], "d": it["d"],
                       "r": {l: tx(it["r"], l) for l in LANGS}, "t": {l: tx(it["t"], l) for l in LANGS},
                       "s": {l: tx(it["s"], l) for l in LANGS}, "u": it.get("u", [])}
        for k in ("x", "k"):
            if it.get(k):
                known[slug][k] = it[k]
    for an in news.get("analyses", []):
        if not tx(an.get("t"), "fr"):
            continue
        slug = slugify(an["d"], an["t"]["fr"])
        known[slug] = {"slug": slug, "type": "analyse", "c": "maroc", "d": an["d"], "tag": an.get("tag", {}),
                       "r": {l: "" for l in LANGS}, "t": {l: tx(an["t"], l) for l in LANGS},
                       "s": {l: tx(an["chapo"], l) for l in LANGS}, "x": an.get("body", {}), "u": an.get("u", [])}
    arts = sorted(known.values(), key=lambda a: (a["d"], a["slug"]), reverse=True)
    json.dump({"articles": arts}, open(ap, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    latest = arts[:7]
    images()
    for lg in LANGS:
        d = os.path.join(ROOT, PREFIX[lg].lstrip("/"), "a")
        os.makedirs(d, exist_ok=True)
        for a in arts:
            open(os.path.join(d, a["slug"] + ".html"), "w", encoding="utf-8").write(article(a, lg, latest))
        open(os.path.join(ROOT, PREFIX[lg].lstrip("/"), "archives.html"), "w", encoding="utf-8").write(archives(arts, lg))
    apf = os.path.join(ROOT, "appels.json")
    apd = json.load(open(apf, encoding="utf-8")) if os.path.exists(apf) else None
    if apd:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for lg in LANGS:
            open(os.path.join(ROOT, PREFIX[lg].lstrip("/"), "appels.html"), "w", encoding="utf-8").write(appels(apd, lg, now))
    dof = os.path.join(ROOT, "dossier.json")
    dod = json.load(open(dof, encoding="utf-8")) if os.path.exists(dof) else None
    if dod:
        for lg in LANGS:
            open(os.path.join(ROOT, PREFIX[lg].lstrip("/"), "maroc-ia-2030.html"), "w", encoding="utf-8").write(dossier(dod, arts, lg))
    lef = os.path.join(ROOT, "lectures.json")
    les = json.load(open(lef, encoding="utf-8"))["lectures"] if os.path.exists(lef) else []
    if les:
        for lg in LANGS:
            base = os.path.join(ROOT, PREFIX[lg].lstrip("/"))
            os.makedirs(os.path.join(base, "comprendre"), exist_ok=True)
            open(os.path.join(base, "comprendre.html"), "w", encoding="utf-8").write(lectures(les, lg))
            for x in les:
                open(os.path.join(base, "comprendre", x["id"] + ".html"), "w", encoding="utf-8").write(lecture(x, les, lg))
        # version légère lue par l'accueil
        json.dump([{"id": x["id"], "t": x["t"], "chapo": x["chapo"], "min": lmin(x, "fr")} for x in les[:15]], open(os.path.join(ROOT, "lectures-accueil.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if les and news.get("analyses"):
        accueil(news, les)
    open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8").write(erreur404())
    # sitemap.xml
    def urlx(locs, lastmod=None):
        first = locs[0]
        alt = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{p}"/>' for l, p in locs[1])
        lm = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        return f"<url><loc>{SITE}{first}</loc>{lm}{alt}</url>"
    today = news.get("maj") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    homes = [(l, home_url(l)) for l in LANGS]
    rows = [urlx((p, homes), today) for l, p in homes]
    archalts = [(l, f"{PREFIX[l]}/archives.html") for l in LANGS]
    for l, p in archalts:
        rows.append(urlx((p, archalts), today))
    if apd:
        apalts = [(l, f"{PREFIX[l]}/appels.html") for l in LANGS]
        for l, p in apalts:
            rows.append(urlx((p, apalts), apd["verifie"]))
    if les:
        for pth, dt in [("/comprendre.html", max(x["maj"] for x in les))] + [(f"/comprendre/{x['id']}.html", x["maj"]) for x in les]:
            la = [(l, PREFIX[l] + pth) for l in LANGS]
            rows.extend(urlx((p, la), dt) for l, p in la)
    if dod:
        doalts = [(l, f"{PREFIX[l]}/maroc-ia-2030.html") for l in LANGS]
        for l, p in doalts:
            rows.append(urlx((p, doalts), dod["maj"]))
    for a in arts:
        al = [(l, path(a["slug"], l)) for l in LANGS]
        for l, p in al:
            rows.append(urlx((p, al), a["d"]))
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(rows) + "\n</urlset>\n")
    # news-sitemap.xml (articles des 2 derniers jours, exigence Google News)
    lim = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=2)).strftime("%Y-%m-%d")
    nrows = []
    for a in arts:
        if a["d"] < lim:
            continue
        for l in LANGS:
            nrows.append(f"<url><loc>{SITE}{path(a['slug'], l)}</loc><news:news><news:publication><news:name>IA212</news:name><news:language>{l}</news:language></news:publication><news:publication_date>{a['d']}</news:publication_date><news:title>{E(tx(a['t'], l))}</news:title></news:news></url>")
    open(os.path.join(ROOT, "news-sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
        + "\n".join(nrows) + "\n</urlset>\n")
    print(f"{len(arts)} actus · {len(arts) * 3} pages · sitemap {len(rows)} URL · news-sitemap {len(nrows)} URL")


if __name__ == "__main__":
    main()
