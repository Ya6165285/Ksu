"""Archive old Instagram reels by clicking in a real browser (instagram.com).

Login from env vars IG_USER / IG_PASS. Browser profile is kept outside the repo
in ~/.ig_browser (cookies), so the login survives restarts.

  python3 tools/ig_browser.py login            # logs in; if Instagram asks for an
                                               # SMS code, waits (15 min) for it in ~/.ig_code.txt
  python3 tools/ig_browser.py collect          # scrolls the Reels tab, saves all reel codes
  python3 tools/ig_browser.py probe CODE       # opens one reel, opens "..." menu, screenshot + menu items
  python3 tools/ig_browser.py archive REF [N]  # archives reels older than REF (max N this run)

Archived codes go to ~/.ig_done.txt, failed ones to ~/.ig_failed.txt.
"""
import os, sys, time, random, json, datetime
from playwright.sync_api import sync_playwright

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
HOME = os.path.expanduser("~")
PROFILE = f"{HOME}/.ig_browser"
CODES = f"{HOME}/.ig_reels.json"
DONE = f"{HOME}/.ig_done.txt"
FAILED = f"{HOME}/.ig_failed.txt"
SHOTS = f"{HOME}/ig_shots"
BASE = "https://www.instagram.com"
MORE = ["More options", "Дополнительные параметры", "Другие параметры"]
ARCH = ["Archive", "Архивировать", "В архив"]


def code_time(code):
    n = 0
    for c in code:
        n = n * 64 + ALPHA.index(c)
    return ((n >> 23) + 1314220021721) / 1000


def read_set(p):
    return set(open(p).read().split()) if os.path.exists(p) else set()


def browser(p):
    os.makedirs(SHOTS, exist_ok=True)
    ctx = p.chromium.launch_persistent_context(
        PROFILE, headless=True, locale="en-US", viewport={"width": 1280, "height": 900},
        user_agent=("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"))
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return ctx, page


def dismiss(page):
    for t in ["Allow all cookies", "Not Now", "Not now", "Decline optional cookies"]:
        try:
            b = page.get_by_role("button", name=t)
            if b.count():
                b.first.click(timeout=2000)
                time.sleep(1)
        except Exception:
            pass


def logged_in(page):
    r = page.goto(BASE + "/", wait_until="domcontentloaded")
    if r is not None and r.status == 429:
        sys.exit("stopped: Instagram HTTP 429 (too many requests), try later")
    time.sleep(6)
    dismiss(page)
    if page.locator('input[name="username"]').count() or "accounts/login" in page.url:
        return False
    # a blank or unrendered page is not proof of a login: need the logged-in nav
    nav = page.locator('svg[aria-label="Home"], svg[aria-label="New post"], a[href="/direct/inbox/"]')
    if nav.count():
        return True
    page.screenshot(path=f"{SHOTS}/unknown_state.png")
    sys.exit(f"stopped: page did not render (url={page.url}); see {SHOTS}/unknown_state.png")


def login(page):
    if logged_in(page):
        print("already logged in")
        return
    r = page.goto(BASE + "/accounts/login/", wait_until="domcontentloaded")
    if r is not None and r.status == 429:
        sys.exit("stopped: Instagram HTTP 429 (too many requests), try later")
    time.sleep(4)
    dismiss(page)
    page.fill('input[name="username"]', os.environ["IG_USER"])
    page.fill('input[name="password"]', os.environ["IG_PASS"])
    page.keyboard.press("Enter")
    time.sleep(8)
    page.screenshot(path=f"{SHOTS}/after_login.png")
    code_box = page.locator('input[name="verificationCode"], input[aria-label*="ecurity"], input[autocomplete="one-time-code"]')
    if code_box.count():
        print("NEED_SMS_CODE: write it to ~/.ig_code.txt", flush=True)
        cf = f"{HOME}/.ig_code.txt"
        for _ in range(180):
            if os.path.exists(cf) and open(cf).read().strip():
                break
            time.sleep(5)
        code = open(cf).read().strip()
        os.remove(cf)
        code_box.first.fill(code)
        page.keyboard.press("Enter")
        time.sleep(8)
        page.screenshot(path=f"{SHOTS}/after_code.png")
    dismiss(page)
    if logged_in(page):
        print("login ok")
    else:
        page.screenshot(path=f"{SHOTS}/login_failed.png")
        sys.exit(f"login not confirmed, url={page.url}; see {SHOTS}/login_failed.png")


def collect(page):
    page.goto(f"{BASE}/{os.environ['IG_USER']}/reels/", wait_until="domcontentloaded")
    time.sleep(5)
    dismiss(page)
    codes, still = [], 0
    while still < 6:
        hrefs = page.eval_on_selector_all('a[href*="/reel/"]', "els => els.map(e => e.getAttribute('href'))")
        new = 0
        for h in hrefs:
            c = h.split("/reel/")[1].strip("/").split("/")[0]
            if c not in codes:
                codes.append(c)
                new += 1
        still = still + 1 if new == 0 else 0
        page.mouse.wheel(0, 4000)
        time.sleep(random.uniform(2.5, 4))
    json.dump(codes, open(CODES, "w"))
    print(f"collected {len(codes)} reels")


def open_menu(page, code):
    page.goto(f"{BASE}/p/{code}/", wait_until="domcontentloaded")
    time.sleep(random.uniform(4, 6))
    dismiss(page)
    for name in MORE:
        loc = page.locator(f'svg[aria-label="{name}"]')
        if loc.count():
            loc.first.click()
            time.sleep(2)
            return True
    return False


def menu_items(page):
    return [t.strip() for t in page.locator('div[role="dialog"] button, div[role="dialog"] [role="button"]').all_inner_texts() if t.strip()]


def probe(page, code):
    ok = open_menu(page, code)
    page.screenshot(path=f"{SHOTS}/probe_{code}.png")
    print("menu opened:", ok)
    print("menu items:", menu_items(page) if ok else [])


def archive(page, ref, limit):
    cutoff = code_time(ref) - 1
    codes = json.load(open(CODES))
    skip = read_set(DONE) | read_set(FAILED)
    todo = [c for c in codes if code_time(c) < cutoff and c not in skip]
    todo.sort(key=code_time)
    print(f"to archive: {len(todo)} (done before: {len(read_set(DONE))}, failed before: {len(read_set(FAILED))})", flush=True)
    fails = 0
    for i, c in enumerate(todo[:limit], 1):
        ok = False
        try:
            if open_menu(page, c):
                for name in ARCH:
                    b = page.locator('div[role="dialog"]').get_by_role("button", name=name, exact=True)
                    if b.count():
                        b.first.click()
                        time.sleep(3)
                        ok = True
                        break
        except Exception as e:
            print(f"  {c} error {type(e).__name__}: {str(e)[:80]}")
        if ok:
            open(DONE, "a").write(c + "\n")
            fails = 0
        else:
            open(FAILED, "a").write(c + "\n")
            fails += 1
            page.screenshot(path=f"{SHOTS}/fail_{c}.png")
        d = datetime.datetime.fromtimestamp(code_time(c), datetime.timezone.utc)
        print(f"[{i}/{len(todo)}] {d:%Y-%m-%d} {c} archived={ok}", flush=True)
        if fails >= 5:
            sys.exit("stopped: 5 failures in a row; see ~/ig_shots")
        if "challenge" in page.url or "accounts/login" in page.url:
            sys.exit(f"stopped: Instagram check/login page: {page.url}")
        time.sleep(random.uniform(40, 80))


def main():
    mode = sys.argv[1]
    with sync_playwright() as p:
        ctx, page = browser(p)
        try:
            if mode == "login":
                login(page)
            elif mode == "collect":
                collect(page)
            elif mode == "probe":
                probe(page, sys.argv[2])
            elif mode == "archive":
                archive(page, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10**6)
        finally:
            ctx.close()


if __name__ == "__main__":
    main()
