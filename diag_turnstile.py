import json
import os
import subprocess
import time

from seleniumbase import SB

DUMP_JS = """
function walk(root, out, depth) {
    if (depth > 6) return;
    var ifr = root.querySelectorAll('iframe');
    for (var i = 0; i < ifr.length; i++) {
        var r = ifr[i].getBoundingClientRect();
        if (r.width > 0 || (ifr[i].src || '').indexOf('challenge') >= 0) {
            out.push('iframe[' + Math.round(r.x) + ',' + Math.round(r.y) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + '] ' + (ifr[i].src || '').substring(0, 110));
        }
    }
    var ts = root.querySelectorAll('[class*="turnstile"], [id*="turnstile"], [class*="cf-"], input[name="cf-turnstile-response"]');
    for (var j = 0; j < ts.length; j++) {
        var rr = ts[j].getBoundingClientRect();
        var cls = String(ts[j].className || '');
        out.push('ts<' + ts[j].tagName + '> [' + Math.round(rr.x) + ',' + Math.round(rr.y) + ' ' + Math.round(rr.width) + 'x' + Math.round(rr.height) + '] class=' + cls.substring(0, 60) + ' id=' + (ts[j].id || ''));
    }
    var all = root.querySelectorAll('*');
    for (var k = 0; k < all.length; k++) {
        if (all[k].shadowRoot) walk(all[k].shadowRoot, out, depth + 1);
    }
}
var out = [];
walk(document, out, 0);
out.push('turnstile_api=' + (typeof window.turnstile));
var inp = document.querySelector('input[name="cf-turnstile-response"]');
out.push('token_input_len=' + (inp ? (inp.value || '').length : -1));
return out.join('\\n');
"""

COORDS_JS = """
function findWidget(root, depth) {
    if (depth > 6) return null;
    var els = root.querySelectorAll('iframe');
    for (var i = 0; i < els.length; i++) {
        var src = els[i].src || '';
        if (src.indexOf('challenges.cloudflare.com') >= 0 || src.indexOf('challenge-platform') >= 0) {
            var r = els[i].getBoundingClientRect();
            if (r.width > 50 && r.height > 20) return els[i];
        }
    }
    var all = root.querySelectorAll('*');
    for (var j = 0; j < all.length; j++) {
        if (all[j].shadowRoot) {
            var f = findWidget(all[j].shadowRoot, depth + 1);
            if (f) return f;
        }
    }
    return null;
}
var hit = findWidget(document, 0);
if (!hit) return null;
var r = hit.getBoundingClientRect();
return {cx: Math.round(r.x + 30), cy: Math.round(r.y + r.height / 2),
        sx: window.screenX || 0, sy: window.screenY || 0,
        bar: (window.outerHeight || 800) - (window.innerHeight || 768),
        x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
"""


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


with SB(uc=True, headless=False, locale_code="en-US") as sb:
    print("=== bot-hosting login page real Turnstile ===")
    try:
        sb.uc_open_with_reconnect("https://bot-hosting.net/login", reconnect_time=4)
        time.sleep(4)
        print("title:", sb.get_title())
        try:
            sb.click('button[type="submit"]')
            time.sleep(10)
        except Exception as e:
            print("click continue err", e)
        time.sleep(3)
        print("--- DUMP ---")
        try:
            print(sb.execute_script(DUMP_JS))
        except Exception as e:
            print("dump err", type(e).__name__, e)
        print("--- END DUMP ---")
        shot(sb, "login2_before.png")
        c = None
        for _ in range(10):
            try:
                c = sb.execute_script(COORDS_JS)
            except Exception as e:
                print("coords err", type(e).__name__, e)
            if c:
                break
            time.sleep(1)
        print("coords =", c)
        if c:
            ax = int(c["cx"]) + int(c["sx"])
            ay = int(c["cy"]) + int(c["sy"]) + int(c["bar"])
            print("xdotool click at", ax, ay)
            xdotool_click(ax, ay)
            time.sleep(6)
            shot(sb, "login2_after1.png")
            time.sleep(8)
            shot(sb, "login2_after2.png")
            try:
                print("token after:", sb.execute_script("try { if (window.turnstile && window.turnstile.getResponse) return 'api:' + (window.turnstile.getResponse() || '').length; } catch(e){} var i=document.querySelector('input[name=\"cf-turnstile-response\"]'); return i ? 'input:' + (i.value||'').length : 'none';"))
            except Exception as e:
                print("token err", e)
    except Exception as e:
        print("ERR", type(e).__name__, e)

print("DIAG2 DONE")
