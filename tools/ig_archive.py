"""Archive Instagram reels older than a given reel.

Login comes from the environment variables IG_USER and IG_PASS (set in the
environment settings, never in the repo or the chat). The login session is
kept outside the repo (default: ~/.ig_session.json).

  python3 tools/ig_archive.py list    DVWi4iqjKAn   # show what would be archived
  python3 tools/ig_archive.py archive DVWi4iqjKAn   # archive them, slowly
  (optional 3rd arg: verification code, if Instagram asks for one)
"""
import os, sys, time, random, datetime
from instagrapi import Client

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
SESSION = os.path.expanduser(os.environ.get("IG_SESSION", "~/.ig_session.json"))


def shortcode_time(code):
    n = 0
    for c in code:
        n = n * 64 + ALPHA.index(c)
    ms = (n >> 23) + 1314220021721
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc)


def login(code=None):
    web = os.path.expanduser("~/.ig_web.json")
    if os.path.exists(web):
        import json
        sid = json.load(open(web)).get("sessionid")
        if sid:
            cl = Client()
            cl.delay_range = [2, 5]
            cl.login_by_sessionid(sid)
            print("logged in with web session")
            return cl
    user, pw = os.environ.get("IG_USER"), os.environ.get("IG_PASS")
    if not user or not pw:
        sys.exit("IG_USER / IG_PASS are not set in this session")
    cl = Client()
    cl.delay_range = [2, 5]
    if os.path.exists(SESSION):
        cl.load_settings(SESSION)
    if code:
        cl.challenge_code_handler = lambda username, choice: code
    cl.login(user, pw, verification_code=code or "")
    cl.dump_settings(SESSION)
    os.chmod(SESSION, 0o600)
    return cl


def main():
    mode, ref = sys.argv[1], sys.argv[2]
    code = sys.argv[3] if len(sys.argv) > 3 else None
    cutoff = shortcode_time(ref)
    cl = login(code)
    uid = cl.user_id
    clips = cl.user_clips(uid, amount=0)
    old = sorted([m for m in clips if m.taken_at < cutoff and m.code != ref], key=lambda m: m.taken_at)
    print(f"reference {ref} at {cutoff:%Y-%m-%d %H:%M} UTC; total reels {len(clips)}; older: {len(old)}")
    for m in old:
        cap = (m.caption_text or "").replace("\n", " ")[:60]
        print(f"{m.taken_at:%Y-%m-%d}  {m.code}  {cap}")
    if mode != "archive":
        return
    skip_file = os.path.expanduser("~/.ig_skipped.txt")
    done_skips = set(open(skip_file).read().split()) if os.path.exists(skip_file) else set()
    old = [m for m in old if m.code not in done_skips]
    print(f"to archive now: {len(old)} (previously skipped, not retried: {len(done_skips)})", flush=True)
    skipped, streak = [], 0
    for i, m in enumerate(old, 1):
        try:
            ok = cl.media_archive(m.id)
            streak = 0
            print(f"[{i}/{len(old)}] {m.code} archived={ok}", flush=True)
        except Exception as e:  # this reel can't be archived, or a soft limit
            msg = str(e).lower()
            if any(k in msg for k in ("challenge", "login_required", "feedback_required", "please wait")):
                sys.exit(f"stopped: Instagram limit/check: {str(e)[:120]}")
            streak += 1
            skipped.append(m.code)
            open(skip_file, "a").write(m.code + "\n")
            print(f"[{i}/{len(old)}] {m.code} SKIPPED: {type(e).__name__}: {str(e)[:80]}", flush=True)
            if streak >= 5:
                sys.exit("stopped: Instagram keeps refusing (5 in a row); skipped: " + " ".join(skipped))
            time.sleep(300)
        time.sleep(random.uniform(60, 120))
    print("done; skipped: " + (" ".join(skipped) or "none"), flush=True)


if __name__ == "__main__":
    main()
