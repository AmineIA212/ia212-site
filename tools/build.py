#!/usr/bin/env python3
"""Génère une page par actu (fr, en, ar), la page Archives et les plans du site.

Usage : python3 tools/build.py   (depuis la racine du dépôt)
Les pages déjà créées ne sont jamais supprimées : articles.json garde
la liste de toutes les actus publiées, même après leur sortie du fil.
"""
import html, json, os, re, unicodedata
from datetime import datetime, timedelta, timezone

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
E = lambda s: html.escape(str(s), quote=True)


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


CSS = """:root{color-scheme:dark;--bg:#000;--ink:#fff;--mut:#a9a9a9;--rule:#2a2a2a;--y:#eaff00;--card:#111}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Figtree,"IBM Plex Sans Arabic",system-ui,sans-serif}
[dir=rtl] body,[dir=rtl]{font-family:"IBM Plex Sans Arabic",Figtree,system-ui,sans-serif}
a{color:var(--y)}.w{max-width:760px;margin:0 auto;padding:0 max(5vw,16px)}
header{border-bottom:1px solid var(--rule)}header .w{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:60px;max-width:1100px}
.logo{font:700 28px "Reem Kufi",Figtree,sans-serif;color:#fff;text-decoration:none;letter-spacing:.01em}.logo b{color:var(--y)}
.lg{display:flex;gap:4px;background:#151515;border-radius:10px;padding:4px}.lg a{color:#fff;text-decoration:none;font-weight:700;font-size:14px;padding:6px 10px;border-radius:7px}.lg a[aria-current]{background:var(--y);color:#000}
nav.bc{font-size:14px;color:var(--mut);margin:26px 0 10px}nav.bc a{color:var(--mut)}
.meta{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:14px;color:var(--mut)}
.tag{font-weight:700;font-size:13px;padding:2px 10px;border-radius:999px;background:var(--y);color:#000}.tag.monde{background:transparent;color:#fff;border:1px solid #fff}
h1{font:700 clamp(30px,5vw,46px)/1.12 "Reem Kufi",Figtree,sans-serif;margin:14px 0 18px}[dir=rtl] h1{font-family:"IBM Plex Sans Arabic",sans-serif;line-height:1.35}
.lead{font-size:19px;color:#e6e6e6;margin:0 0 22px}
.body{font-size:18px;line-height:1.7;color:#e9e9e9}.body h2{font:700 24px/1.25 "Reem Kufi",Figtree,sans-serif;color:#fff;margin:32px 0 10px}[dir=rtl] .body h2{font-family:"IBM Plex Sans Arabic",sans-serif}
.body p{margin:0 0 16px}.body ul{margin:0 0 18px;padding-inline-start:22px}.body li{margin:6px 0}.body strong{color:#fff}
.ess{background:#0d0d0d;border-inline-start:4px solid var(--y);border-radius:8px;padding:14px 18px;margin:0 0 22px}.ess strong{color:var(--y)}.ess ul{margin:8px 0 0;padding-inline-start:20px}
.by{font-size:14px;color:var(--mut);margin:8px 0 18px}.tag.orig{background:#fff;color:#000}
.src{border-top:1px solid var(--rule);padding-top:14px;font-size:15px}.src ul{margin:6px 0 0;padding-inline-start:20px}
.share{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center;font-size:14px;color:var(--mut);margin:18px 0}.share a{color:#fff;font-weight:700;text-decoration:none;padding:8px 2px}
.nl{background:var(--card);border:1px solid var(--y);border-radius:16px;padding:22px;margin:30px 0;text-align:center}.nl h2{margin:0 0 6px;font:700 24px "Reem Kufi",Figtree,sans-serif}[dir=rtl] .nl h2{font-family:"IBM Plex Sans Arabic",sans-serif}
.nl p{margin:0 0 14px;color:#d6d6d6}.go{display:inline-flex;align-items:center;min-height:50px;padding:0 26px;border-radius:12px;background:var(--y);color:#000;font-weight:700;text-decoration:none}
h2.more{font:700 22px "Reem Kufi",Figtree,sans-serif;margin:34px 0 8px}[dir=rtl] h2.more{font-family:"IBM Plex Sans Arabic",sans-serif}
ul.list{list-style:none;margin:0;padding:0}ul.list li{border-top:1px solid var(--rule);padding:12px 0}ul.list a{color:#fff;text-decoration:none;font-weight:600}ul.list a:hover{color:var(--y)}ul.list time{display:block;font-size:13px;color:var(--mut)}
footer{border-top:1px solid var(--rule);margin-top:40px;padding:24px 0 40px;font-size:13px;color:var(--mut)}
"""


def head(lg, title, desc, canon, alts, extra=""):
    altl = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{alts[l]}">' for l in LANGS if l in alts)
    if "fr" in alts:
        altl += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts["fr"]}">'
    return f"""<!DOCTYPE html>
<html lang="{lg}" dir="{'rtl' if lg == 'ar' else 'ltr'}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} · IA212</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}{canon}">{altl}
<meta property="og:type" content="article"><meta property="og:site_name" content="IA212">
<meta property="og:url" content="{SITE}{canon}"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{SITE}/og.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE}/og.png">
<link rel="icon" type="image/png" sizes="48x48" href="/favicon.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><meta name="theme-color" content="#000000">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Reem+Kufi:wght@700&family=Figtree:wght@400;600;700&family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>{extra}
</head>
<body>
<header><div class="w"><a class="logo" href="{home_url(lg)}"><b>IA</b>212</a>
<nav class="lg" aria-label="Langue">{''.join(f'<a href="{alts[l]}" hreflang="{l}"{" aria-current=page" if l == lg else ""}>{ {"fr": "FR", "en": "EN", "ar": "عربي"}[l]}</a>' for l in LANGS if l in alts)}</nav>
</div></header>
<main class="w">"""


def foot(lg):
    return f"""</main>
<footer><div class="w"><p>IA212 · {E(T['tag'][lg])}</p><p>{E(T['legal'][lg])}</p><p><a href="{PREFIX[lg] or ''}/archives.html">{E(T['arch'][lg])}</a> · <a href="{PREFIX[lg] or ''}/appels.html">{E(AP['nav'][lg])}</a> · contact.ia212news@gmail.com</p></div></footer>
<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "218c6d8b914d428587def7918c4e3acc"}}'></script>
</body></html>
"""


def home_url(lg):
    return "/" if lg == "fr" else f"/?lang={lg}"


def article(a, lg, latest):
    t, s = tx(a["t"], lg), tx(a["s"], lg)
    alts = {l: path(a["slug"], l) for l in LANGS}
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle", "headline": t[:110], "description": s,
        "inLanguage": lg, "datePublished": a["d"], "dateModified": a["d"],
        "mainEntityOfPage": SITE + path(a["slug"], lg), "image": [SITE + "/og.png"],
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
    q = lambda x: __import__("urllib.parse").parse.quote(x, safe="")
    srcs = "".join(f'<li><a href="{E(u[1])}" target="_blank" rel="noopener">{E(u[0])}</a></li>' for u in a.get("u", []))
    more = "".join(
        f'<li><a href="{path(o["slug"], lg)}">{E(tx(o["t"], lg))}</a><time datetime="{o["d"]}">{fdate(o["d"], lg)}</time></li>'
        for o in latest if o["slug"] != a["slug"])[:]
    return head(lg, t, s[:160], path(a["slug"], lg), alts, extra) + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a> › <a href="{PREFIX[lg] or ''}/archives.html">{E(T['all'][lg])}</a></nav>
<article>
<div class="meta">{tagh}<time datetime="{a['d']}">{fdate(a['d'], lg)}</time></div>
<h1>{E(t)}</h1>
<p class="lead">{E(s)}</p>
<p class="by">{E(T['by'][lg])}</p>
{ess}{bodyh}
<div class="src"><strong>{E(T['src'][lg])}</strong><ul>{srcs}</ul></div>
<div class="share"><span>{E(T['share'][lg])}</span><a href="https://wa.me/?text={q(t + ' · IA212 ' + url)}" target="_blank" rel="noopener">WhatsApp</a><a href="https://www.linkedin.com/sharing/share-offsite/?url={q(url)}" target="_blank" rel="noopener">LinkedIn</a><a href="https://x.com/intent/post?text={q(t + ' · IA212')}&url={q(url)}" target="_blank" rel="noopener">X</a></div>
</article>
<section class="nl"><h2>{E(T['nl_t'][lg])}</h2><p>{E(T['nl_p'][lg])}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<h2 class="more">{E(T['more'][lg])}</h2><ul class="list">{more}</ul>
""" + foot(lg)


def archives(arts, lg):
    alts = {l: f"{PREFIX[l]}/archives.html" for l in LANGS}
    items = "".join(
        f'<li><a href="{path(a["slug"], lg)}">{E(tx(a["t"], lg))}</a><time datetime="{a["d"]}">{fdate(a["d"], lg)} · {E(tx(a.get("tag"), lg) or T["orig"][lg]) if a.get("type") == "analyse" else E(T["maroc" if a["c"] == "maroc" else "monde"][lg])}</time></li>'
        for a in arts)
    return head(lg, T["arch"][lg], T["archd"][lg], alts[lg], alts) + f"""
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
APCSS = """.ap{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:20px;margin:0 0 14px}.ap.open{border-color:var(--y)}
.aph{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}.aph h2{margin:0;font:700 24px/1.2 "Reem Kufi",Figtree,sans-serif;flex:1 1 200px}.aph small{display:block;font:600 15px Figtree,"IBM Plex Sans Arabic",sans-serif;color:var(--mut)}
.st{font-weight:700;font-size:14px;padding:4px 12px;border-radius:999px;border:1px solid #6b6b6b;color:#cfcfcf}.open .st,.soon .st{background:var(--y);color:#000;border-color:var(--y)}
.ap dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:14px 0 0;font-size:16px}.ap dt{color:var(--mut)}.ap dd{margin:0}.ap p{margin:12px 0 0;font-size:16px;color:#d6d6d6}
.ap details{margin-top:12px}.ap summary{cursor:pointer;font-weight:600;padding:8px 0}.ap ul{margin:4px 0 0;padding-inline-start:20px;font-size:16px}
.ap .l{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:12px;font-size:14px;color:var(--mut);align-items:center}.ap .l a.m{font-weight:700;font-size:16px;padding:8px 0}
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
    h = head(lg, AP["t"][lg], AP["d"][lg], alts[lg], alts, f"<style>{APCSS}</style>").replace('content="article"', 'content="website"')
    return h + f"""
<nav class="bc"><a href="{home_url(lg)}">{E(T['home'][lg])}</a></nav>
<h1>{f('t')}</h1><p class="lead">{f('d')}</p><p class="by">{E(AP['v'][lg].format(fdate(data['verifie'], lg)))}</p>{none}
{''.join(out)}
<section class="nl"><h2>{f('nl_t')}</h2><p>{f('nl_p')}</p><a class="go" href="https://ia212.beehiiv.com/subscribe" target="_blank" rel="noopener">{E(T['nl_b'][lg])}</a></section>
<p class="by">{f('warn')}</p>
""" + foot(lg)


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
    # sitemap.xml
    def urlx(locs, lastmod=None):
        first = locs[0]
        alt = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{p}"/>' for l, p in locs[1])
        lm = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        return f"<url><loc>{SITE}{first}</loc>{lm}{alt}</url>"
    today = news.get("maj") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = [f"<url><loc>{SITE}/</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>"]
    archalts = [(l, f"{PREFIX[l]}/archives.html") for l in LANGS]
    for l, p in archalts:
        rows.append(urlx((p, archalts), today))
    if apd:
        apalts = [(l, f"{PREFIX[l]}/appels.html") for l in LANGS]
        for l, p in apalts:
            rows.append(urlx((p, apalts), apd["verifie"]))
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
