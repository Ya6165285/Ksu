"""Archive old Instagram reels through the web site (www.instagram.com).

Login from env vars IG_USER / IG_PASS (environment settings, never the repo or
chat). Cookies are kept outside the repo in ~/.ig_web.json (mode 600).

  python3 tools/ig_web.py list    DVWi4iqjKAn [2fa_code]
  python3 tools/ig_web.py archive DVWi4iqjKAn [2fa_code]

Archives every reel posted before the reference reel; nothing is deleted.
"""
import os, sys, json, time, random, datetime
import requests

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
BASE = "https://www.instagram.com"
APP_ID = "936619743392459"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
JAR = os.path.expanduser("~/.ig_web.json")


def code_time(code):
    n = 0
    for c in code:
        n = n * 64 + ALPHA.index(c)
    return ((n >> 23) + 1314220021721) / 1000


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "X-IG-App-ID": APP_ID, "X-Requested-With": "XMLHttpRequest",
                      "Referer": BASE + "/", "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"})
    if os.path.exists(JAR):
        s.cookies.update(json.load(open(JAR)))
    return s


def save(s):
    json.dump(s.cookies.get_dict(), open(JAR, "w"))
    os.chmod(JAR, 0o600)


def csrf(s):
    return s.cookies.get("csrftoken", domain=".instagram.com") or s.cookies.get("csrftoken") or ""


def logged_in(s):
    if not s.cookies.get("sessionid"):
        return False
    r = s.get(BASE + "/api/v1/accounts/edit/web_form_data/")
    return r.ok and "form_data" in r.text


def login(s, code=None):
    if logged_in(s):
        return
    user, pw = os.environ.get("IG_USER"), os.environ.get("IG_PASS")
    if not user or not pw:
        sys.exit("IG_USER / IG_PASS are not set in this session")
    s.get(BASE + "/")
    tf = os.path.expanduser("~/.ig_2fa.json")
    if code == "sms" and os.path.exists(tf):
        info = json.load(open(tf))
        r = s.post(BASE + "/api/v1/web/accounts/send_two_factor_login_sms/",
                   data={"username": user, "identifier": info.get("two_factor_identifier")},
                   headers={"X-CSRFToken": csrf(s)})
        try:
            j = r.json()
        except ValueError:
            j = {}
        new_id = (j.get("two_factor_info") or {}).get("two_factor_identifier")
        if new_id:
            info["two_factor_identifier"] = new_id
            json.dump(info, open(tf, "w"))
        save(s)
        sys.exit(f"sms requested: HTTP {r.status_code} status={j.get('status')} message={j.get('message')}")
    if code and os.path.exists(tf):
        info = json.load(open(tf))
        r = s.post(BASE + "/api/v1/web/accounts/login/ajax/two_factor/",
                   data={"username": user, "verificationCode": code,
                         "identifier": info.get("two_factor_identifier"), "queryParams": "{}"},
                   headers={"X-CSRFToken": csrf(s)})
        j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        if j.get("authenticated"):
            os.remove(tf)
            save(s)
            print("login ok (2fa)")
            return
        keep = {k: j.get(k) for k in ("status", "message", "error_type")}
        sys.exit(f"2fa failed: HTTP {r.status_code} {json.dumps(keep, ensure_ascii=False)}")
    data = {"username": user, "enc_password": f"#PWD_INSTAGRAM_BROWSER:0:{int(time.time())}:{pw}",
            "queryParams": "{}", "optIntoOneTap": "false"}
    r = s.post(BASE + "/api/v1/web/accounts/login/ajax/", data=data,
               headers={"X-CSRFToken": csrf(s), "Referer": BASE + "/accounts/login/"})
    try:
        j = r.json()
    except ValueError:
        sys.exit(f"login: HTTP {r.status_code}, not JSON")
    if j.get("two_factor_required"):
        info = j.get("two_factor_info", {})
        if not code:
            json.dump(info, open(os.path.expanduser("~/.ig_2fa.json"), "w"))
            save(s)
            sys.exit("NEED_2FA_CODE (Instagram sent a code by SMS / app). Re-run with the code as 3rd argument.")
        r = s.post(BASE + "/api/v1/web/accounts/login/ajax/two_factor/",
                   data={"username": user, "verificationCode": code,
                         "identifier": info.get("two_factor_identifier"), "queryParams": "{}"},
                   headers={"X-CSRFToken": csrf(s)})
        j = r.json()
    if j.get("authenticated"):
        save(s)
        print("login ok")
        return
    keep = {k: j.get(k) for k in ("status", "message", "checkpoint_url", "error_type", "user", "lock")}
    sys.exit(f"login failed: HTTP {r.status_code} {json.dumps(keep, ensure_ascii=False)}")


def my_id(s):
    return s.cookies.get("ds_user_id")


def fetch_page(s, max_id):
    user = os.environ.get("IG_USER")
    uid = my_id(s)
    tries = [
        ("GET", f"{BASE}/api/v1/feed/user/{user}/username/", {"count": 12}),
        ("POST", f"{BASE}/api/v1/clips/user/", {"target_user_id": uid, "page_size": 12, "include_feed_video": "true"}),
        ("GET", f"https://i.instagram.com/api/v1/feed/user/{uid}/", {"count": 33}),
    ]
    for meth, url, params in tries:
        if max_id:
            params = dict(params, max_id=max_id)
        if meth == "GET":
            r = s.get(url, params=params)
        else:
            r = s.post(url, data=params, headers={"X-CSRFToken": csrf(s)})
        if r.ok and r.headers.get("content-type", "").startswith("application/json"):
            j = r.json()
            items = j.get("items") or []
            items = [it.get("media", it) for it in items]
            nxt = j.get("next_max_id") or (j.get("paging_info") or {}).get("max_id")
            more = j.get("more_available") or (j.get("paging_info") or {}).get("more_available")
            return items, (nxt if more else None)
        print(f"  {meth} endpoint#{[t[1] for t in tries].index(url)} -> HTTP {r.status_code}", file=sys.stderr)
    sys.exit("no listing endpoint worked")


def reels_before(s, cutoff):
    max_id, out, total, seen = "", [], 0, set()
    while True:
        items, max_id = fetch_page(s, max_id)
        for it in items:
            if it.get("pk") in seen:
                continue
            seen.add(it.get("pk"))
            total += 1
            if it.get("product_type") == "clips" and it.get("taken_at", 0) < cutoff:
                out.append(it)
        if not max_id:
            break
        time.sleep(random.uniform(2, 4))
    return total, sorted(out, key=lambda x: x["taken_at"])


def main():
    mode, ref = sys.argv[1], sys.argv[2]
    code = sys.argv[3] if len(sys.argv) > 3 else None
    s = session()
    login(s, code)
    cutoff = code_time(ref) - 1
    total, old = reels_before(s, cutoff)
    print(f"posts in profile: {total}; reels older than {ref} "
          f"({datetime.datetime.fromtimestamp(cutoff, datetime.timezone.utc):%Y-%m-%d}): {len(old)}")
    for it in old:
        cap = ((it.get("caption") or {}).get("text") or "").replace("\n", " ")[:60]
        d = datetime.datetime.fromtimestamp(it["taken_at"], datetime.timezone.utc)
        print(f"{d:%Y-%m-%d}  {it['code']}  {cap}")
    save(s)
    if mode != "archive":
        return
    for i, it in enumerate(old, 1):
        r = s.post(f"{BASE}/api/v1/media/{it['pk']}/only_me/", headers={"X-CSRFToken": csrf(s)})
        print(f"[{i}/{len(old)}] {it['code']} HTTP {r.status_code} {r.text[:80]}", flush=True)
        if r.status_code in (400, 401, 403, 429):
            sys.exit("stopped: Instagram refused, try later")
        time.sleep(random.uniform(20, 40))
    save(s)


if __name__ == "__main__":
    main()
