#!/usr/bin/env python3
"""Сбор кандидатов с YouTube для ежедневного ресерча.

python3 collect.py OUT.json "keyword 1" "keyword 2" ...
Для каждого запроса берёт ролики за последний месяц, отсортированные по просмотрам,
затем полные метаданные (просмотры, подписчики, дата, длительность) и считает метрики.
Ничего не выдумывает: отсутствующие поля остаются null.
"""
import json, sys, datetime, urllib.parse, subprocess, re, urllib.request

SP_MONTH_BY_VIEWS = "CAMSBAgEEAE%3D"   # тип: видео, за месяц, по просмотрам
PER_QUERY = 12

def ytdlp(args):
    r = subprocess.run(["yt-dlp", "--ignore-errors", "--no-warnings", "--skip-download",
                        "--extractor-args", "youtube:skip=hls,dash,translated_subs"] + args,
                       capture_output=True, text=True, timeout=600)
    return [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]

def search(q):
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&sp=" + SP_MONTH_BY_VIEWS
    return [e.get("id") for e in ytdlp(["--flat-playlist", "-J", "--playlist-end", str(PER_QUERY), url])[0].get("entries", []) if e.get("id")] if True else []

def details(ids):
    out = []
    for d in ytdlp(["-j"] + ["https://www.youtube.com/watch?v=" + i for i in ids]):
        out.append({k: d.get(k) for k in ("id", "title", "channel", "channel_id", "channel_follower_count",
                                          "view_count", "like_count", "comment_count", "upload_date",
                                          "duration", "description", "tags", "webpage_url", "language")})
    return out

_subs = {}
def channel_subs(cid):
    """Подписчики со страницы канала (yt-dlp иногда путает 3.43M и 343)."""
    if cid in _subs: return _subs[cid]
    n = None
    try:
        req = urllib.request.Request("https://www.youtube.com/channel/" + cid, headers={"Accept-Language": "en-US", "User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        m = re.search(r'"([0-9.,]+)([KMB]?) subscribers"', html) or re.search(r'([0-9.,]+)([KMB]?) subscribers', html)
        if m:
            n = float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)]
            n = int(n)
    except Exception:
        pass
    _subs[cid] = n
    return n

def main():
    outp, qs = sys.argv[1], sys.argv[2:]
    seen, found = set(), {}
    for q in qs:
        try:
            ids = [i for i in search(q) if i not in seen]
        except Exception as e:
            print("search fail", q, e, file=sys.stderr); continue
        seen.update(ids)
        for d in details(ids):
            d["query"] = q
            found[d["id"]] = d
    today = datetime.date.today()
    for d in found.values():
        cs = channel_subs(d["channel_id"]) if d.get("channel_id") else None
        if cs: d["channel_follower_count"] = cs
        v, s, u = d.get("view_count"), d.get("channel_follower_count"), d.get("upload_date")
        d["ratio"] = round(v / s, 2) if v and s else None
        if u:
            age = max((today - datetime.datetime.strptime(u, "%Y%m%d").date()).days, 1)
            d["age_days"] = age
            d["views_per_day"] = round(v / age) if v else None
        d["description"] = (d.get("description") or "")[:1500]
    json.dump(sorted(found.values(), key=lambda x: -(x.get("view_count") or 0)), open(outp, "w"), ensure_ascii=False, indent=1)
    print(len(found), "videos ->", outp)

if __name__ == "__main__":
    main()
