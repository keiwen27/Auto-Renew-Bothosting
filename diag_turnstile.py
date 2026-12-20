import os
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


TOKEN_JS = """
try { if (window.turnstile && window.turnstile.getResponse) {
    var t = window.turnstile.getResponse();
    if (t) return 'api_len=' + t.length;
} } catch (e) {}
var inp = document.querySelector('input[name="cf-turnstile-response"]');
return 'input_len=' + (inp ? (inp.value || '').length : -1);
"""

GEOM_JS = """
return [window.screenX||0, window.screenY||0, window.outerHeight||0, window.innerHeight||0,
        window.outerWidth||0, window.innerWidth||0, window.devicePixelRatio||1].join('|');
"""

IS_PROXY = os.environ.get("IS_PROXY", "false").lower() == "true"
PROXY_SERVER = os.environ.get("PROXY_SERVER", "").strip() or "http://127.0.0.1:1080"
sb_kwargs = {"uc": True, "headless": False, "locale_code": "en-US"}
if IS_PROXY:
    sb_kwargs["proxy"] = PROXY_SERVER
    print("using proxy:", PROXY_SERVER)
    try:
        import requests
        r = requests.get("https://www.cloudflare.com/cdn-cgi/trace",
                         proxies={"http": PROXY_SERVER, "https": PROXY_SERVER}, timeout=20)
        print("proxy trace:", " | ".join([l for l in r.text.splitlines() if l.startswith(("ip=", "loc=", "warp="))]))
    except Exception as e:
        print("proxy trace err:", type(e).__name__, e)

with SB(**sb_kwargs) as sb:
    print("=== bot-hosting login page real Turnstile v4 ===")
    try:
        sb.uc_open_with_reconnect("https://bot-hosting.net/login", reconnect_time=4)
        time.sleep(4)
        print("title:", sb.get_title())
        try:
            sb.click('button[type="submit"]')
            time.sleep(10)
        except Exception as e:
            print("click continue err", e)
        time.sleep(2)
        geom = sb.execute_script(GEOM_JS)
        print("geom(sx|sy|outerH|innerH|outerW|innerW|dpr) =", geom)
        p = [float(v) for v in str(geom).split("|")]
        bar = p[2] - p[3]
        vx, vy = 509, 457
        ax, ay = int(vx + p[0]), int(vy + p[1] + bar)
        print("click screen coords =", ax, ay)
        shot(sb, "v3_before.png")
        xdotool_click(ax, ay)
        time.sleep(5)
        shot(sb, "v3_after1.png")
        print("token1:", sb.execute_script(TOKEN_JS))
        time.sleep(7)
        shot(sb, "v3_after2.png")
        print("token2:", sb.execute_script(TOKEN_JS))
        time.sleep(8)
        shot(sb, "v3_after3.png")
        print("token3:", sb.execute_script(TOKEN_JS))
    except Exception as e:
        print("ERR", type(e).__name__, e)

print("DIAG3 DONE")
