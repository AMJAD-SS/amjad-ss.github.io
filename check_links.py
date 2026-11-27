#!/usr/bin/env python3
"""Daily apply-link check. Writes link_status.json.
A post becomes 'expired' only after the SAME clear signal on 2 checks in a row (HTTP 404/410, or clear
'closed' text on a real readable page). Blank/JS-only pages, timeouts, blocks (403/429/5xx) are 'unverified' and never expire a post."""
import json, re, urllib.request, urllib.error, datetime
UA = "Mozilla/5.0 (compatible; BizgooLinkCheck/1.0)"
CLOSED = [r"no longer accepting", r"no longer available", r"position (has been|is) (filled|closed)", r"job (is|has been) (closed|expired)",
          r"vacancy (is|has been) closed", r"applications? (are|is|have been) closed", r"has expired", r"deadline (has )?passed",
          r"لم يعد يقبل الردود", r"انتهى التقديم", r"انتهت فترة التقديم", r"تم إغلاق (باب )?التقديم", r"تم اغلاق التقديم", r"أغلق باب التسجيل", r"انتهى موعد"]
def check(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,ar"})
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read(400000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as ex:
        return ("expired", "HTTP %d" % ex.code) if ex.code in (404, 410) else ("unverified", "HTTP %d" % ex.code)
    except Exception as ex:
        return "unverified", "error " + type(ex).__name__
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", body, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    if len(text) < 300:
        return "unverified", "page empty or JS-only"
    for p in CLOSED:
        if re.search(p, text, re.I):
            return "expired", "closed text: " + p
    return "open", "ok"
def main():
    jobs = json.load(open("jobs.json", encoding="utf-8"))
    try: old = json.load(open("link_status.json", encoding="utf-8"))
    except Exception: old = {}
    new = {}
    for j in jobs:
        url = j.get("apply_url") or j.get("link")
        s, why = check(url)
        prev = old.get(str(j["id"]), {})
        strikes = (prev.get("strikes", 0) + 1) if s == "expired" else 0
        state = "expired" if (s == "expired" and strikes >= 2) else ("open" if s == "open" else ("unverified" if s == "unverified" else prev.get("state", "open") if s == "expired" else "open"))
        if s == "expired" and strikes < 2: state = prev.get("state", "open") if prev.get("state") == "expired" else "open"
        new[str(j["id"])] = {"state": state, "last": s, "why": why, "strikes": strikes, "checked": datetime.date.today().isoformat()}
        print("#%s %-10s signal=%-10s %s" % (j["id"], state, s, why))
    json.dump(new, open("link_status.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("UNVERIFIED:", [i for i, v in new.items() if v["last"] == "unverified"])
main()
