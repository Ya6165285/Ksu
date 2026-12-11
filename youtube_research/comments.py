#!/usr/bin/env python3
"""Топ-комментарии к роликам: python3 comments.py OUT.json VIDEO_ID [VIDEO_ID ...]"""
import json, sys, subprocess

def comments(vid, n=40):
    r = subprocess.run(["yt-dlp", "--no-warnings", "--skip-download", "--write-comments", "-j",
                        "--extractor-args", f"youtube:max_comments={n},all,0,0;comment_sort=top;skip=hls,dash",
                        "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, timeout=300)
    for l in r.stdout.splitlines():
        if l.startswith("{"):
            d = json.loads(l)
            return [{"text": c.get("text", "")[:500], "likes": c.get("like_count")} for c in (d.get("comments") or [])]
    return []

if __name__ == "__main__":
    out = {v: comments(v) for v in sys.argv[2:]}
    json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in out.items()})
