#!/usr/bin/env python3
"""Generates static pages from jobs.json: jobs/<id>.html, sitemap.xml, and the post list in index.html.
Run:  python3 build.py   (also runs automatically on GitHub when jobs.json changes)"""
import json, html, re, os, urllib.parse
SITE = "https://bizgoo.me"
MONTHS = {"يناير":1,"فبراير":2,"مارس":3,"أبريل":4,"ابريل":4,"نيسان":4,"مايو":5,"يونيو":6,"يوليو":7,"أغسطس":8,"اغسطس":8,"سبتمبر":9,"أكتوبر":10,"اكتوبر":10,"نوفمبر":11,"ديسمبر":12}
CATS = {"aid":"المساعدات","jobs":"الوظائف","grads":"الخريجين","economy":"الاقتصاد","education":"التعليم","health":"الصحة","guides":"أدلة","وظائف":"الوظائف"}
e = lambda s: html.escape(str(s or ""), quote=True)

def iso(date):
    m = re.search(r"(\d{1,2})\s+(\S+)\s+(\d{4})", date or "")
    if m and m.group(2) in MONTHS:
        return "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(2)], int(m.group(1)))
    return None
def img(j): return "/" + urllib.parse.quote(j.get("image") or "logo.png")
def company(j): return j.get("company") or j.get("organization") or ""
def url(j): return "/jobs/%s.html" % j["id"]
def cat_key(j): return "jobs" if j.get("category") == "وظائف" else j.get("category")
STATUS = {}
def load_status():
    global STATUS
    try: STATUS = json.load(open("link_status.json", encoding="utf-8"))
    except Exception: STATUS = {}
def is_expired(j):
    """Expired only on clear signals: manual flag, past deadline_date (YYYY-MM-DD), or link checker confirmed closed."""
    import datetime
    if j.get("expired") is True: return True
    d = j.get("deadline_date")
    if d:
        try:
            if datetime.date.fromisoformat(d) < datetime.date.today(): return True
        except ValueError: pass
    return STATUS.get(str(j["id"]), {}).get("state") == "expired"

def short(s, n=155):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "..."

NAV = """<nav class="main-nav"><div class="nav-inner">
<a href="/index.html">الرئيسية</a><a href="/job-un.html?cat=aid">المساعدات</a><a href="/job-un.html?cat=jobs">الوظائف</a><a href="/job-un.html?cat=grads">الخريجين</a><a href="/job-un.html?cat=economy">الاقتصاد</a><a href="/job-un.html?cat=education">التعليم</a><a href="/job-un.html?cat=health">الصحة</a><a href="/job-un.html?cat=guides">أدلة</a><a href="/contact.html">تواصل معنا</a>
</div></nav>"""

def page(j):
    title = j["title"]; comp = company(j)
    desc = short(j.get("summary") or j.get("details"))
    rows = []
    if comp: rows.append('<span><i class="far fa-building"></i> الجهة: %s</span>' % e(comp))
    if j.get("date"): rows.append('<span><i class="far fa-calendar-alt"></i> التاريخ: %s</span>' % e(j["date"]))
    if j.get("deadline"): rows.append('<span><i class="far fa-clock"></i> آخر موعد: %s</span>' % e(j["deadline"]))
    if j.get("location"): rows.append('<span><i class="fas fa-map-marker-alt"></i> الموقع: %s</span>' % e(j["location"]))
    if j.get("type"): rows.append('<span><i class="fas fa-briefcase"></i> النوع: %s</span>' % e(j["type"]))
    body = "<p>%s</p>" % e(j.get("details"))
    for sec in j.get("sections") or []:
        if sec.get("h2"): body += "<h2>%s</h2>" % e(sec["h2"])
        for p in sec.get("paras") or []: body += "<p>%s</p>" % e(p)
        if sec.get("bullets"): body += "<ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in sec["bullets"])
    if j.get("requirements"):
        body += "<h2>الشروط والمتطلبات</h2><ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in j["requirements"])
    if j.get("documents"):
        body += "<h2>الأوراق المطلوبة</h2><ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in j["documents"])
    if j.get("how_to_apply"):
        body += "<h2>طريقة التقديم</h2><p>%s</p>" % e(j["how_to_apply"])
    if j.get("notes"):
        body += "<h2>ملاحظات مهمة</h2><p>%s</p>" % e(j["notes"])
    body += '<div class="notice">تنبيه: موقع متكاملون ليس جهة توظيف ولا يطلب أي رسوم. التقديم يتم فقط عبر الرابط الرسمي للجهة المعلنة. لا تدفع مالاً لأي شخص مقابل وظيفة أو مساعدة. تأكد من التفاصيل والمواعيد من مصدر الإعلان.</div>'
    link = j.get("apply_url") or j.get("link")
    exp = is_expired(j)
    banner = '<div class="expired-banner">انتهى التقديم على هذه الفرصة. نترك الإعلان للمعلومات فقط.</div>' if exp else ""
    if exp: button = '<span class="apply-btn disabled">انتهى التقديم</span>'
    elif link: button = f'<a href="{e(link)}" class="apply-btn" target="_blank" rel="noopener nofollow"><i class="fas fa-paper-plane"></i> الانتقال إلى رابط التقديم الرسمي</a>'
    else: button = ""
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W58S7W5R"></script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8854137938758090" crossorigin="anonymous"></script>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)} - موقع متكاملون</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{url(j)}">
<meta property="og:type" content="article"><meta property="og:locale" content="ar_AR">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{url(j)}"><meta property="og:image" content="{SITE}{img(j)}">
<link rel="icon" type="image/png" href="/logo.png">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
<link rel="stylesheet" href="/post.css">
</head>
<body>
{NAV}
<div class="single-wrapper">
<article class="post-box">
<div class="post-img"><img src="{img(j)}" alt="{e(comp or title)}"></div>
<div class="post-body">
{banner}<h1>{e(title)}</h1>
<div class="meta">{"".join(rows)}</div>
<div class="content">{body}</div>
{button}
</div></article>
<p class="back"><a href="/index.html">&larr; العودة للرئيسية</a></p>
</div>
<footer class="foot"><a href="/about.html">من نحن</a> | <a href="/contact.html">تواصل معنا</a> | <a href="/privacy.html">سياسة الخصوصية</a> | <a href="/terms.html">شروط الاستخدام</a><br>جميع الحقوق محفوظة © 2026 - موقع متكاملون</footer>
</body></html>
"""

def card(j):
    return f"""<article class="post-card-horizontal"><div class="post-card-thumb"><a href="{url(j)}"><img src="{img(j)}" alt="{e(company(j) or j['title'])}" loading="lazy"></a></div>
<div class="post-card-content"><span class="post-card-badge">{e(company(j) or CATS.get(cat_key(j),''))}</span>{' <span class="post-card-badge" style="background:#b91c1c">انتهى التقديم</span>' if is_expired(j) else ''}
<h3><a href="{url(j)}">{e(j['title'])}</a></h3>
<div class="post-card-meta">{('📅 ' + e(j['date'])) if j.get('date') else ''}</div>
<p class="post-card-excerpt">{e(short(j.get('summary') or j.get('details'), 220))}</p>
<a href="{url(j)}" class="read-more-btn">اقرأ المزيد</a></div></article>"""

def main():
    load_status()
    jobs = json.load(open("jobs.json", encoding="utf-8"))
    jobs = sorted(jobs, key=lambda j: j["id"], reverse=True)  # newest first, by id
    os.makedirs("jobs", exist_ok=True)
    for j in jobs:
        open("jobs/%s.html" % j["id"], "w", encoding="utf-8").write(page(j))
    idx = open("index.html", encoding="utf-8").read()
    cards = "\n".join(card(j) for j in jobs[:10])
    idx = re.sub(r"(<!--POSTS_START-->).*?(<!--POSTS_END-->)", lambda m: m.group(1) + "\n" + cards + "\n" + m.group(2), idx, flags=re.S)
    open("index.html", "w", encoding="utf-8").write(idx)
    urls = [("/index.html", None)] + [("/job-un.html?cat=" + c, None) for c in ["aid","jobs","grads","economy","education","health","guides"]] + [("/about.html", None),("/contact.html", None),("/privacy.html", None),("/terms.html", None)]
    urls += [(url(j), iso(j.get("date"))) for j in jobs]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append("<url><loc>%s%s</loc>%s</url>" % (SITE, html.escape(u), "<lastmod>%s</lastmod>" % d if d else ""))
    sm.append("</urlset>")
    json.dump({str(j["id"]): True for j in jobs if is_expired(j)}, open("expired.json", "w"))
    open("sitemap.xml", "w", encoding="utf-8").write("\n".join(sm) + "\n")
    print("built", len(jobs), "posts")
main()

