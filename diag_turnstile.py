import os
import random
import subprocess
import time

from seleniumbase import SB


def shot(sb, name):
    try:
        sb.save_screenshot(os.path.join(os.getcwd(), name))
        print("SHOT", name)
    except Exception as e:
        print("SHOT FAIL", name, e)


def xdotool_click(x, y):
    for cls in ["chrome", "chromium", "Chromium", "Chrome", "google-chrome"]:
        try:
            r = subprocess.run(["xdotool", "search", "--onlyvisible", "--class", cls],
                               capture_output=True, text=True, timeout=3)
            wids = [w for w in r.stdout.strip().split("\n") if w.strip()]
            if wids:
                subprocess.run(["xdotool", "windowactivate", "--sync", wids[0]],
                               timeout=3, stderr=subprocess.DEVNULL)
                break
        except Exception:
            pass
    subprocess.run(["xdotool", "mousemove", "--sync", str(x), str(y)], timeout=3, stderr=subprocess.DEVNULL)
    time.sleep(0.25)
    subprocess.run(["xdotool", "click", "1"], timeout=2, stderr=subprocess.DEVNULL)


COORDS_JS = """
function findWidget(root) {
    var els = root.querySelectorAll('iframe[src*="challenges.cloudflare.com"], .cf-turnstile, [id*="cf-chl"]');
    for (var i = 0; i < els.length; i++) {
        var r = els[i].getBoundingClientRect();
        if (r.width > 50 && r.height > 20) return els[i];
    }
    var all = root.querySelectorAll('*');
    for (var j = 0; j < all.length; j++) {
        if (all[j].shadowRoot) {
            var f = findWidget(all[j].shadowRoot);
            if (f) return f;
        }
    }
    return null;
}
var hit = findWidget(document);
if (!hit) return null;
var r = hit.getBoundingClientRect();
return {cx: Math.round(r.x + 30), cy: Math.round(r.y + r.height / 2),
        sx: window.screenX || 0, sy: window.screenY || 0,
        bar: (window.outerHeight || 800) - (window.innerHeight || 768),
        x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
"""


def try_turnstile(sb, tag):
    time.sleep(2)
    shot(sb, f"{tag}_before.png")
    c = None
    for _ in range(10):
        try:
            c = sb.execute_script(COORDS_JS)
        except Exception as e:
            print(tag, "coords err", e)
        if c:
            break
        time.sleep(1)
    print(tag, "coords =", c)
    if not c:
        return
    ax = int(c["cx"]) + int(c["sx"])
    ay = int(c["cy"]) + int(c["sy"]) + int(c["bar"])
    print(tag, f"xdotool click at ({ax},{ay})")
    xdotool_click(ax, ay)
    time.sleep(6)
    shot(sb, f"{tag}_after1.png")
    time.sleep(8)
    shot(sb, f"{tag}_after2.png")


with SB(uc=True, headless=False, locale_code="en-US") as sb:
    print("=== PART 1: seleniumbase turnstile demo ===")
    try:
        sb.uc_open_with_reconnect("https://seleniumbase.io/apps/turnstile", reconnect_time=4)
        time.sleep(3)
        print("title:", sb.get_title())
        try_turnstile(sb, "demo")
        try:
            ok = sb.is_element_present("img#captcha-success")
            print("DEMO_SUCCESS_ELEMENT =", ok)
            print("DEMO_BODY =", sb.get_text("body")[:300].replace("\n", " | "))
        except Exception as e:
            print("demo check err", e)
    except Exception as e:
        print("PART1 ERR", type(e).__name__, e)

    print("=== PART 2: bot-hosting login page ===")
    try:
        sb.uc_open_with_reconnect("https://bot-hosting.net/login", reconnect_time=4)
        time.sleep(3)
        print("title:", sb.get_title())
        try:
            sb.click('button[type="submit"]')
            time.sleep(10)
        except Exception as e:
            print("click continue err", e)
        shot(sb, "login_page.png")
        print("LOGIN_BODY =", sb.get_text("body")[:400].replace("\n", " | "))
        try_turnstile(sb, "login")
    except Exception as e:
        print("PART2 ERR", type(e).__name__, e)

print("DIAG DONE")
