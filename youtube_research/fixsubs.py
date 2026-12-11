#!/usr/bin/env python3
"""Пересчитать подписчиков и соотношения в готовом JSON: python3 fixsubs.py FILE.json"""
import json, sys, os
sys.argv_saved = sys.argv; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "collect.py")).read()
exec(src.replace('if __name__ == "__main__":', 'if False:'))
f = sys.argv_saved[1]; d = json.load(open(f))
for x in d:
    cs = channel_subs(x["channel_id"]) if x.get("channel_id") else None
    if cs: x["channel_follower_count"] = cs
    v, s = x.get("view_count"), x.get("channel_follower_count")
    x["ratio"] = round(v / s, 2) if v and s else None
json.dump(d, open(f, "w"), ensure_ascii=False, indent=1); print("fixed", len(d))
