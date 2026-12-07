#!/usr/bin/env python3
"""
CamGrid USA  --  live map of public traffic cameras across the United States.

Run:   python CamGrid_USA.py        (Windows: py CamGrid_USA.py)
Then your browser opens http://127.0.0.1:8778 automatically.
No installs needed - standard-library Python 3.8+ only. Ctrl+C to stop.

Sources (all public):
  * NYC DOT traffic cameras (webcams.nyctmc.org) ............... live, no key
  * Caltrans CCTV status feeds (cwwp2.dot.ca.gov) ................ live, no key
  * OpenTrafficCamMap community dataset (GitHub) ................. ~10 states, no key
  * State "511" traveler-info APIs (GA, FL, WI, LA, NV, NY ...) ... optional free keys
    -> paste keys into camgrid_keys.json (created next to this file on first run)

Everything is cached in ./camgrid_cache so the app still starts if a source is down.
"""
import http.client, http.server, json, os, queue, re, socketserver, sys, threading, time
import urllib.parse, urllib.request, webbrowser
from concurrent.futures import ThreadPoolExecutor

PORT = 8778
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, "camgrid_cache")
KEYS_FILE = os.path.join(HERE, "camgrid_keys.json")
UA = {"User-Agent": "Mozilla/5.0 (CamGrid USA personal viewer)"}

NYC_LIST = "https://webcams.nyctmc.org/api/cameras"
NYC_IMG = "https://webcams.nyctmc.org/api/cameras/{id}/image"
OTCM_URL = "https://raw.githubusercontent.com/AidanWelch/OpenTrafficCamMap/master/cameras/USA.json"
CALTRANS = "https://cwwp2.dot.ca.gov/data/d{d}/cctv/cctvStatusD{d:02d}.json"

# State 511 systems (IBI-style APIs). Keys are free: sign up on each site's "Developers"/"API" page.
STATE_511 = {
    "GA": ("Georgia",        "https://511ga.org/api/v2/get/cameras?key={k}&format=json"),
    "FL": ("Florida",        "https://fl511.com/api/v2/get/cameras?key={k}&format=json"),
    "WI": ("Wisconsin",      "https://511wi.gov/api/v2/get/cameras?key={k}&format=json"),
    "LA": ("Louisiana",      "https://511la.org/api/v2/get/cameras?key={k}&format=json"),
    "NV": ("Nevada",         "https://nvroads.com/api/v2/get/cameras?key={k}&format=json"),
    "NY": ("New York State", "https://511ny.org/api/getcameras?key={k}&format=json"),
    "ID": ("Idaho",          "https://511.idaho.gov/api/v2/get/cameras?key={k}&format=json"),
    "UT": ("Utah",           "https://udottraffic.utah.gov/api/v2/get/cameras?key={k}&format=json"),
    "AK": ("Alaska",         "https://511.alaska.gov/api/v2/get/cameras?key={k}&format=json"),
    "CT": ("Connecticut",    "https://ctroads.org/api/v2/get/cameras?key={k}&format=json"),
}
STATE_ABBR = {"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO","Connecticut":"CT",
 "Delaware":"DE","Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL","Indiana":"IN","Iowa":"IA","Kansas":"KS",
 "Kentucky":"KY","Louisiana":"LA","Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN","Mississippi":"MS",
 "Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV","New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY",
 "North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK","Oregon":"OR","Pennsylvania":"PA","Rhode Island":"RI",
 "South Carolina":"SC","South Dakota":"SD","Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA","Washington":"WA",
 "West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY","District of Columbia":"DC"}

# ---------------------------------------------------------------- helpers
def http_get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", ""), r.geturl()

def cached_json(name, url, max_age=3600):
    """Fetch JSON, save a copy in camgrid_cache/. If the fetch fails, fall back to the saved copy."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, name)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
        with open(path, "rb") as f: return json.loads(f.read()), "cache"
    try:
        body, _, _ = http_get(url)
        data = json.loads(body)
        with open(path, "wb") as f: f.write(body)
        return data, "live"
    except Exception:
        if os.path.exists(path):
            with open(path, "rb") as f: return json.loads(f.read()), "cache (stale)"
        raise

def num(x):
    try:
        v = float(x); return v if v == v else None
    except (TypeError, ValueError):
        return None

def cam(lat, lon, name, st, sub, img, vid, online, src):
    """Compact camera record sent to the browser: [lat, lon, name, state, sub, imageURL, videoURL, online, source]."""
    lat, lon = num(lat), num(lon)
    if lat is None or lon is None or not (-90 < lat < 90 and -180 < lon < 180) or (lat == 0 and lon == 0): return None
    ok = lambda u: u if isinstance(u, str) and u.startswith(("http://", "https://")) else None
    img, vid = ok(img), ok(vid)
    if not (img or vid): return None
    return [round(lat, 6), round(lon, 6), str(name or "Camera").strip()[:120], st, str(sub or "")[:60], img, vid, bool(online), src]

# ---------------------------------------------------------------- sources
def src_nyc():
    data, how = cached_json("nyc.json", NYC_LIST, 600)
    if isinstance(data, dict): data = next((v for v in data.values() if isinstance(v, list)), [])
    out = []
    for o in data:
        cid = o.get("id") or o.get("Id")
        if not cid: continue
        on = o.get("isOnline", True); on = on in (True, "true", "True", 1)
        out.append(cam(o.get("latitude"), o.get("longitude"), o.get("name"), "NY", o.get("area") or "NYC",
                       NYC_IMG.format(id=cid), None, on, "NYC DOT"))
    return out, how

def src_caltrans():
    def one(d):
        data, how = cached_json(f"caltrans_d{d:02d}.json", CALTRANS.format(d=d), 3600)
        res = []
        for item in data.get("data", []):
            c = item.get("cctv", item)
            loc = c.get("location", {}); im = c.get("imageData", {})
            stat = (im.get("static") or {})
            name = loc.get("locationName") or loc.get("nearbyPlace") or "Caltrans camera"
            sub = " ".join(x for x in [loc.get("route"), loc.get("county")] if x)
            res.append(cam(loc.get("latitude"), loc.get("longitude"), name, "CA", sub,
                           stat.get("currentImageURL"), im.get("streamingVideoURL"),
                           str(c.get("inService", "true")).lower() == "true", "Caltrans"))
        return res, how
    out, hows, errs = [], set(), 0
    with ThreadPoolExecutor(6) as ex:
        for fut in [ex.submit(one, d) for d in range(1, 13)]:
            try:
                r, how = fut.result(); out += r; hows.add(how)
            except Exception:
                errs += 1
    if not out: raise RuntimeError("no Caltrans districts reachable")
    return out, ", ".join(sorted(hows)) + (f" ({errs} districts failed)" if errs else "")

def src_otcm(skip_states):
    data, how = cached_json("opentrafficcammap_usa.json", OTCM_URL, 24 * 3600)
    out = []
    for state, places in data.items():
        st = STATE_ABBR.get(state, state[:2].upper())
        if st in skip_states: continue
        for place, cams in places.items():
            for c in cams:
                u = c.get("url"); is_vid = (c.get("format") == "M3U8") or (isinstance(u, str) and ".m3u8" in u)
                out.append(cam(c.get("latitude"), c.get("longitude"), c.get("description"), st, place,
                               None if is_vid else u, u if is_vid else None, True, "OpenTrafficCamMap"))
    return out, how

def src_511(st, key):
    name, tmpl = STATE_511[st]
    data, how = cached_json(f"511_{st}.json", tmpl.format(k=urllib.parse.quote(key)), 3600)
    if isinstance(data, dict): data = next((v for v in data.values() if isinstance(v, list)), [])
    base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(tmpl))
    out = []
    def fix(u): return urllib.parse.urljoin(base + "/", u) if isinstance(u, str) and u and not u.startswith("http") else u
    for o in data:
        lat, lon = o.get("Latitude"), o.get("Longitude")
        nm = o.get("Name") or o.get("Location") or o.get("RoadwayName") or o.get("Roadway")
        sub = o.get("RoadwayName") or o.get("Roadway") or o.get("County") or ""
        views = o.get("Views") if isinstance(o.get("Views"), list) and o.get("Views") else [o]
        for v in views[:1]:   # first view of each camera site
            status = str(v.get("Status", "Enabled")).lower()
            on = status != "disabled" and not o.get("Disabled") and not o.get("Blocked")
            out.append(cam(lat, lon, nm, st, sub, fix(v.get("Url")), fix(v.get("VideoUrl")), on, f"{name} 511"))
    return out, how

# ---------------------------------------------------------------- load everything
STATE = {"cams": None, "report": [], "ready": threading.Event()}
ALLOWED_HOSTS = set()

def load_keys():
    if not os.path.exists(KEYS_FILE):
        tmpl = {"_readme": "Optional: paste free developer API keys from each state's 511 website (look for "
                           "'Developers' or 'API' in the site footer) to add that state. Leave blank to skip.",
                **{k: "" for k in STATE_511}}
        try:
            with open(KEYS_FILE, "w") as f: json.dump(tmpl, f, indent=2)
        except OSError: pass
        return {}
    try:
        with open(KEYS_FILE) as f: return {k: v.strip() for k, v in json.load(f).items() if k in STATE_511 and isinstance(v, str) and v.strip()}
    except Exception as e:
        print(f"  ! could not read {os.path.basename(KEYS_FILE)}: {e}"); return {}

def load_all():
    keys = load_keys()
    jobs = {"NYC DOT": src_nyc, "Caltrans (live)": src_caltrans}
    for st, k in keys.items(): jobs[f"{STATE_511[st][0]} 511"] = (lambda s=st, k=k: src_511(s, k))
    results = {}
    with ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(fn): name for name, fn in jobs.items()}
        for f in futs:
            name = futs[f]
            try: results[name] = f.result()
            except Exception as e: results[name] = e
    # live state feeds replace the community dataset for those states
    skip = set()
    if not isinstance(results.get("Caltrans (live)"), Exception): skip.add("CA")
    skip |= {st for st in keys if not isinstance(results.get(f"{STATE_511[st][0]} 511"), Exception)}
    try: results["OpenTrafficCamMap"] = src_otcm(skip)
    except Exception as e: results["OpenTrafficCamMap"] = e

    cams, seen, report = [], {}, []
    for name, r in results.items():
        if isinstance(r, Exception):
            report.append({"name": name, "ok": False, "count": 0, "note": str(r)[:160]}); continue
        rows, how = r; n = 0
        for c in rows:
            if not c: continue
            k = (round(c[0], 4), round(c[1], 4))          # ~10 m grid
            if seen.get(k, name) != name: continue         # same spot already covered by a different source
            seen[k] = name; cams.append(c); n += 1
            for u in (c[5], c[6]):
                if u: ALLOWED_HOSTS.add(urllib.parse.urlparse(u).netloc.lower())
        report.append({"name": name, "ok": True, "count": n, "note": how})
    STATE.update(cams=cams, report=report); STATE["ready"].set()
    return report

# ---------------------------------------------------------------- relay (proxy) with keep-alive pools
_pools, _pools_lock = {}, threading.Lock()
def _pool(scheme, netloc):
    with _pools_lock:
        q = _pools.get((scheme, netloc))
        if q is None:
            q = queue.Queue()
            for _ in range(4): q.put(None)
            _pools[(scheme, netloc)] = q
        return q

def fetch_pooled(url, timeout=10):
    """GET over a reused keep-alive connection; falls back to urllib (which follows redirects)."""
    p = urllib.parse.urlsplit(url)
    q = _pool(p.scheme, p.netloc); conn = q.get()
    try:
        if conn is None:
            cls = http.client.HTTPSConnection if p.scheme == "https" else http.client.HTTPConnection
            conn = cls(p.netloc, timeout=timeout)
        path = p.path + ("?" + p.query if p.query else "")
        conn.request("GET", path or "/", headers=dict(UA, Connection="keep-alive"))
        r = conn.getresponse(); body = r.read()
        if r.status == 200:
            return body, r.getheader("Content-Type", ""), url
        if r.status in (301, 302, 303, 307, 308): raise RuntimeError("redirect")
        raise RuntimeError(f"HTTP {r.status}")
    except Exception:
        try: conn and conn.close()
        except Exception: pass
        conn = None
        return http_get(url, timeout)
    finally:
        q.put(conn)

def proxied(u):
    ALLOWED_HOSTS.add(urllib.parse.urlparse(u).netloc.lower())
    return "/p?u=" + urllib.parse.quote(u, safe="")

def rewrite_m3u8(text, base):
    """HLS playlists reference sub-playlists and video segments by (often relative) URL.
    Rewrite every reference to go back through this relay so the browser never talks to other sites."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            out.append(line)
        elif s.startswith("#"):
            out.append(re.sub(r'URI="([^"]+)"', lambda m: 'URI="%s"' % proxied(urllib.parse.urljoin(base, m.group(1))), line))
        else:
            out.append(proxied(urllib.parse.urljoin(base, s)))
    return "\n".join(out) + "\n"

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path, _, qs = self.path.partition("?")
        try:
            if path in ("/", "/index.html"):
                return self.send(200, PAGE.encode(), "text/html; charset=utf-8")
            if path == "/cams":
                STATE["ready"].wait(120)
                body = json.dumps({"report": STATE["report"], "cams": STATE["cams"] or []}, separators=(",", ":")).encode()
                return self.send(200, body, "application/json")
            if path == "/p":
                u = urllib.parse.parse_qs(qs).get("u", [""])[0]
                pu = urllib.parse.urlparse(u)
                if pu.scheme not in ("http", "https") or pu.netloc.lower() not in ALLOWED_HOSTS:
                    return self.send(403, b"host not in camera list", "text/plain")
                body, ct, final = fetch_pooled(u)
                if ".m3u8" in pu.path.lower() or "mpegurl" in ct.lower():
                    txt = rewrite_m3u8(body.decode("utf-8", "replace"), final)
                    return self.send(200, txt.encode(), "application/vnd.apple.mpegurl")
                return self.send(200, body, ct or "application/octet-stream")
            self.send(404, b"not found", "text/plain")
        except Exception as e:
            try: self.send(502, str(e).encode()[:300], "text/plain")
            except Exception: pass

class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CamGrid USA</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;800&display=swap" rel="stylesheet">
<style>
:root{--bg:#04070b;--panel:rgba(7,12,18,.88);--line:rgba(61,255,168,.2);--line2:rgba(61,255,168,.45);--g:#3dffa8;--r:#ff3b54;--t:#cfe3d8;--m:#62806f;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace}
*{box-sizing:border-box}html,body{margin:0;height:100%;background:var(--bg);color:var(--t);font-family:var(--mono);font-size:12px;overflow:hidden}
#map{position:fixed;inset:0;background:#05080c}
.leaflet-container{background:#05080c;font-family:var(--mono)}
.leaflet-control-attribution{background:rgba(0,0,0,.6)!important;color:#567!important;font-size:9px}
.leaflet-control-attribution a{color:#789!important}
.leaflet-tooltip{background:rgba(0,0,0,.85);color:#fff;border:1px solid var(--line2);font-family:var(--mono);font-size:11px;box-shadow:none}
.panel{position:fixed;background:var(--panel);border:1px solid var(--line);backdrop-filter:blur(6px);z-index:500}
.panel::before{content:"";position:absolute;top:-1px;left:-1px;width:12px;height:12px;border-top:2px solid var(--g);border-left:2px solid var(--g)}
.panel::after{content:"";position:absolute;bottom:-1px;right:-1px;width:12px;height:12px;border-bottom:2px solid var(--g);border-right:2px solid var(--g)}
#hud{top:12px;left:12px;width:300px;padding:14px;max-height:calc(100vh - 24px);overflow:auto}
h1{margin:0;font-size:16px;letter-spacing:4px;color:var(--g);font-weight:800}
.sub{color:var(--m);font-size:10.5px;margin-top:4px;letter-spacing:.5px;line-height:1.5}
.stats{display:flex;gap:16px;margin-top:10px}
.big{font-size:22px;font-weight:800;color:#fff;line-height:1.1}
.big small{display:block;font-size:9.5px;color:var(--m);font-weight:400;letter-spacing:1.5px;margin-top:2px}
.sec{font-size:10px;letter-spacing:2px;color:var(--m);margin:12px 0 6px;display:flex;justify-content:space-between;align-items:center}
.sec a{color:var(--m);cursor:pointer;letter-spacing:.5px}.sec a:hover{color:#fff}
#states{display:flex;flex-wrap:wrap;gap:4px}
.chip{border:1px solid var(--line2);padding:3px 6px;cursor:pointer;user-select:none;font-size:10.5px;white-space:nowrap}
.chip i{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:4px}
.chip.off{opacity:.28}
input,select{width:100%;background:rgba(0,0,0,.4);border:1px solid var(--line2);color:#fff;font-family:var(--mono);font-size:12px;padding:7px 9px;outline:none}
input:focus,select:focus{border-color:var(--g)}
select option{background:#0a1118}
#res div{padding:4px 6px;cursor:pointer;display:flex;justify-content:space-between;gap:6px}#res div:hover{background:rgba(61,255,168,.1)}
#res span{color:var(--m)}
button{background:rgba(61,255,168,.06);border:1px solid var(--line2);color:var(--t);font-family:var(--mono);font-size:11px;padding:6px 9px;cursor:pointer}
button:hover{border-color:var(--g);color:#fff}button.on{background:var(--g);color:#001a0d;font-weight:800}
.row{display:flex;gap:6px;flex-wrap:wrap}
.hint{color:#3e5a4a;font-size:10px;margin-top:10px;line-height:1.6}
#report div{display:flex;justify-content:space-between;gap:8px;font-size:10.5px;padding:1px 0}
#report .bad{color:#8a5560}
/* viewer */
#viewer{top:12px;right:12px;width:min(580px,calc(100vw - 340px));padding:10px;display:none}
.feed{position:relative;background:#000;aspect-ratio:16/10;overflow:hidden;border:1px solid var(--line)}
.feed img,.feed video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;opacity:0}
.feed img{filter:contrast(1.06) saturate(.92)}
.feed video{object-fit:contain;background:#000}
.feed::after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(0,0,0,.16) 0 1px,transparent 1px 3px);mix-blend-mode:multiply;z-index:2}
.feed .ov{position:absolute;left:8px;right:8px;top:6px;display:flex;justify-content:space-between;font-size:11px;font-weight:600;color:#fff;text-shadow:0 0 4px #000,0 0 2px #000;pointer-events:none;z-index:3}
.feed .bot{top:auto;bottom:6px}
.rec{color:var(--r)}.rec b{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--r);margin-right:5px;animation:bl 1s infinite}
@keyframes bl{50%{opacity:.2}}
.feed .lost{position:absolute;inset:0;display:none;align-items:center;justify-content:center;color:var(--m);letter-spacing:3px;background:repeating-linear-gradient(45deg,#06090c 0 10px,#080c10 10px 20px);z-index:1;text-align:center;padding:10px}
.badge{display:inline-block;padding:1px 6px;font-size:9.5px;font-weight:800;letter-spacing:1px;margin-left:6px;vertical-align:1px}
.badge.v{background:var(--r);color:#fff}.badge.s{background:#2a4a3a;color:#cfe}
#vname{font-size:14px;font-weight:800;color:#fff;margin:8px 0 2px}
#vmeta{color:var(--m);font-size:10.5px}
#vx{position:absolute;top:4px;right:9px;cursor:pointer;color:var(--m);font-size:18px;z-index:4}#vx:hover{color:#fff}
/* wall */
#wall{left:324px;right:12px;bottom:12px;padding:8px;display:none}
#wallgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:6px;max-height:32vh;overflow:auto}
#wallgrid .feed{cursor:pointer}
#wallgrid .x{position:absolute;right:5px;bottom:4px;z-index:4;color:#fff;cursor:pointer;font-size:14px;text-shadow:0 0 3px #000}
#loading{position:fixed;inset:0;z-index:999;background:var(--bg);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;color:var(--g);letter-spacing:4px}
#loading small{color:var(--m);letter-spacing:1px}
@media (max-width:820px){#hud{width:calc(100vw - 24px);max-height:42vh}#viewer{top:auto;bottom:12px;width:calc(100vw - 24px)}#wall{left:12px}}
</style></head><body>
<div id="map"></div>
<div id="loading"><div>CAMGRID // USA</div><small id="lmsg">connecting to state camera networks… (first run ~20 s)</small></div>

<div id="hud" class="panel">
  <h1>CAMGRID // USA</h1>
  <div class="sub">public traffic camera networks, live</div>
  <div class="stats">
    <div class="big" id="nAll">0<small>CAMERAS</small></div>
    <div class="big" id="nVid" style="color:var(--r)">0<small>LIVE VIDEO</small></div>
    <div class="big" id="nSt">0<small>STATES</small></div>
  </div>
  <div class="sec">JUMP TO</div>
  <select id="jump"><option value="">— pick a state —</option></select>
  <div class="sec">STATES <a id="allst">all</a></div>
  <div id="states"></div>
  <div class="sec">LOCATE</div>
  <input id="q" placeholder="I-95, Golden Gate, Broadway, Nashville…" autocomplete="off" spellcheck="false">
  <div id="res"></div>
  <div class="sec">MODES</div>
  <div class="row"><button id="vidonly">VIDEO ONLY</button><button id="patrol">PATROL</button><button id="wallbtn">WALL (0)</button><button id="clearwall">CLEAR</button></div>
  <div class="sec">SOURCES</div>
  <div id="report"></div>
  <div class="hint">click a dot → live feed · red dots stream video<br>PIN adds to wall · PATROL tours random cams · esc closes</div>
</div>

<div id="viewer" class="panel">
  <div id="vx">×</div>
  <div class="feed" id="vfeed"><img alt=""><img alt=""><video muted playsinline></video><div class="lost">ACQUIRING SIGNAL…</div>
    <div class="ov"><span></span><span id="vid"></span></div>
    <div class="ov bot"><span><span class="rec"><b></b>LIVE</span> &nbsp;<span id="vtime"></span></span><span id="vcoord"></span></div></div>
  <div id="vname"></div><div id="vmeta"></div>
  <div class="row" style="margin-top:8px"><button id="pin">PIN TO WALL</button><button id="zoomto">ZOOM MAP</button><button id="mode" style="display:none">SWITCH TO SNAPSHOT</button></div>
</div>

<div id="wall" class="panel"><div id="wallgrid"></div></div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/hls.js@1/dist/hls.min.js"></script>
<script>
const $=id=>document.getElementById(id);
const NAMES={AL:'Alabama',AK:'Alaska',AZ:'Arizona',AR:'Arkansas',CA:'California',CO:'Colorado',CT:'Connecticut',DE:'Delaware',FL:'Florida',GA:'Georgia',HI:'Hawaii',ID:'Idaho',IL:'Illinois',IN:'Indiana',IA:'Iowa',KS:'Kansas',KY:'Kentucky',LA:'Louisiana',ME:'Maine',MD:'Maryland',MA:'Massachusetts',MI:'Michigan',MN:'Minnesota',MS:'Mississippi',MO:'Missouri',MT:'Montana',NE:'Nebraska',NV:'Nevada',NH:'New Hampshire',NJ:'New Jersey',NM:'New Mexico',NY:'New York',NC:'North Carolina',ND:'North Dakota',OH:'Ohio',OK:'Oklahoma',OR:'Oregon',PA:'Pennsylvania',RI:'Rhode Island',SC:'South Carolina',SD:'South Dakota',TN:'Tennessee',TX:'Texas',UT:'Utah',VT:'Vermont',VA:'Virginia',WA:'Washington',WV:'West Virginia',WI:'Wisconsin',WY:'Wyoming',DC:'D.C.'};
const PAL=['#3dffa8','#46c8ff','#ffb547','#ff5ca8','#b388ff','#7cf0ff','#ffe66d','#8dff6a','#ff9a5c','#5ca9ff','#e58cff','#62f5c8','#ffd0a0','#9fb8ff','#ff7aa8','#c8ff5c','#a0fff0','#ffb0ff'];
const map=L.map('map',{zoomControl:false,preferCanvas:true,worldCopyJump:true}).setView([38.5,-96],4);
const ESRI='https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/';
let base=L.tileLayer(ESRI+'World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,maxNativeZoom:16,attribution:'Tiles © Esri · cams: state & city DOTs'}).addTo(map);
map.createPane('labels');map.getPane('labels').style.zIndex=350;map.getPane('labels').style.pointerEvents='none';
let labels=L.tileLayer(ESRI+'World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,maxNativeZoom:16,pane:'labels',opacity:.9}).addTo(map);
let tileErrs=0,switched=false;
base.on('tileerror',()=>{if(switched||++tileErrs<4)return;switched=true;map.removeLayer(base);map.removeLayer(labels);
  const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap contributors'}).addTo(map);
  osm.getContainer().style.filter='invert(1) hue-rotate(180deg) brightness(.85) contrast(.9) saturate(.6)';});
L.control.zoom({position:'bottomright'}).addTo(map);
const renderer=L.canvas({padding:.3});

let CAMS=[],cur=null,wall=[],patrolT=null,feedT=null,vidOnly=false,stColor={},stOff=new Set();
const P=u=>'/p?u='+encodeURIComponent(u);
function ts(){const d=new Date();return d.toLocaleTimeString('en-US',{hour12:false})+'  '+d.toISOString().slice(0,10);}

// ---------- feeds: snapshot loop (crossfade) or HLS video ----------
const PRE=new Map();
function prefetch(c){if(!c.img)return;const p=PRE.get(c.k);if(p&&Date.now()-p.t<3000)return;
  fetch(P(c.img)+'&t='+Date.now()).then(r=>r.ok?r.blob():Promise.reject()).then(b=>{const o=PRE.get(c.k);if(o)URL.revokeObjectURL(o.u);PRE.set(c.k,{u:URL.createObjectURL(b),t:Date.now()});}).catch(()=>{});}
function feed(box,c,wantVideo){
  const imgs=box.querySelectorAll('img'),video=box.querySelector('video'),lost=box.querySelector('.lost');
  let stop=false,timer=null,hls=null,front=0,busy=false,shown=false,last=null;
  imgs.forEach(i=>{i.style.transition='none';i.style.opacity=0;i.removeAttribute('src');});
  video.style.opacity=0;lost.textContent='ACQUIRING SIGNAL…';lost.style.display='flex';
  const showImg=url=>{const nx=imgs[1-front],cu=imgs[front];nx.style.transition='none';nx.style.opacity=0;nx.style.zIndex=1;cu.style.zIndex=0;
    nx.onload=()=>{requestAnimationFrame(()=>{nx.style.transition='opacity .35s ease';nx.style.opacity=1;});setTimeout(()=>{cu.style.opacity=0;if(last&&last!==url)URL.revokeObjectURL(last);last=url;},400);};
    nx.src=url;front=1-front;shown=true;lost.style.display='none';};
  const snapshots=()=>{if(!c.img){lost.textContent='NO SNAPSHOT FOR THIS CAMERA';return;}
    const p=PRE.get(c.k);if(p&&Date.now()-p.t<5000){showImg(p.u);PRE.delete(c.k);}
    const tick=()=>{if(busy||stop)return;busy=true;fetch(P(c.img)+'&t='+Date.now()).then(r=>r.ok?r.blob():Promise.reject()).then(b=>{if(!stop)showImg(URL.createObjectURL(b));})
      .catch(()=>{if(!shown){lost.textContent='SIGNAL LOST';lost.style.display='flex';}}).finally(()=>busy=false);};
    tick();timer=setInterval(tick,1500);};
  const videoMode=()=>{const src=P(c.vid);const ok=()=>{video.style.opacity=1;lost.style.display='none';};
    const fail=()=>{if(stop)return;if(hls){hls.destroy();hls=null;}video.style.opacity=0;if(c.img){snapshots();}else{lost.textContent='STREAM OFFLINE';lost.style.display='flex';}};
    video.onplaying=ok;
    if(window.Hls&&Hls.isSupported()){hls=new Hls({maxBufferLength:8,liveSyncDurationCount:2,manifestLoadingTimeOut:12000});hls.loadSource(src);hls.attachMedia(video);
      hls.on(Hls.Events.MANIFEST_PARSED,()=>video.play().catch(()=>{}));
      hls.on(Hls.Events.ERROR,(e,d)=>{if(d.fatal)fail();});}
    else if(video.canPlayType('application/vnd.apple.mpegurl')){video.src=src;video.onerror=fail;video.play().catch(()=>{});}
    else fail();
    setTimeout(()=>{if(!stop&&video.style.opacity!=='1'&&!shown)fail();},20000);};
  (wantVideo&&c.vid)?videoMode():snapshots();
  return {stop(){stop=true;clearInterval(timer);if(hls)hls.destroy();video.pause();video.removeAttribute('src');try{video.load();}catch(e){}}};
}

// ---------- boot ----------
async function boot(){
  let data;try{const r=await fetch('/cams');data=await r.json();}catch(e){$('lmsg').textContent='Could not load cameras: '+e.message;return;}
  CAMS=data.cams.map((a,i)=>({k:i,lat:a[0],lng:a[1],name:a[2],st:a[3],sub:a[4],img:a[5],vid:a[6],online:a[7],src:a[8]}));
  const counts={};CAMS.forEach(c=>counts[c.st]=(counts[c.st]||0)+1);
  const sts=Object.keys(counts).sort((a,b)=>counts[b]-counts[a]);sts.forEach((s,i)=>stColor[s]=PAL[i%PAL.length]);
  $('nAll').firstChild.textContent=CAMS.length.toLocaleString();$('nVid').firstChild.textContent=CAMS.filter(c=>c.vid).length.toLocaleString();$('nSt').firstChild.textContent=sts.length;
  sts.forEach(s=>{const d=document.createElement('span');d.className='chip';d.dataset.s=s;d.title=NAMES[s]||s;d.innerHTML=`<i style="background:${stColor[s]}"></i>${s} ${counts[s].toLocaleString()}`;
    d.onclick=()=>{d.classList.toggle('off');d.classList.contains('off')?stOff.add(s):stOff.delete(s);applyFilter();};$('states').appendChild(d);});
  $('allst').onclick=()=>{stOff.clear();document.querySelectorAll('.chip').forEach(c=>c.classList.remove('off'));applyFilter();};
  [...sts].sort((a,b)=>(NAMES[a]||a).localeCompare(NAMES[b]||b)).forEach(s=>{const o=document.createElement('option');o.value=s;o.textContent=`${NAMES[s]||s} (${counts[s]})`;$('jump').appendChild(o);});
  $('jump').onchange=e=>{const s=e.target.value;if(!s)return;const pts=CAMS.filter(c=>c.st===s).map(c=>[c.lat,c.lng]);if(pts.length)map.flyToBounds(L.latLngBounds(pts).pad(.05),{duration:1.2,maxZoom:12});e.target.value='';};
  $('report').innerHTML=data.report.map(r=>`<div class="${r.ok?'':'bad'}"><span>${r.ok?'●':'○'} ${r.name}</span><span>${r.ok?r.count.toLocaleString():'unavailable'}</span></div>`).join('');
  CAMS.forEach(c=>{const col=c.vid?'#ff3b54':stColor[c.st];
    const m=L.circleMarker([c.lat,c.lng],{renderer,radius:2,color:col,weight:1,fillColor:col,fillOpacity:c.online?.85:.15,opacity:c.online?1:.3});
    m.on('mouseover',()=>{if(!m.getTooltip())m.bindTooltip(`${c.name}${c.vid?' · VIDEO':''}`,{direction:'top',offset:[0,-4]});m.openTooltip();prefetch(c);});
    m.on('click',()=>open(c));c.m=m;m.addTo(map);});
  try{wall=JSON.parse(localStorage.getItem('camgridusa.wall')||'[]').map(k=>CAMS.find(c=>c.img===k||c.vid===k)).filter(Boolean);}catch(e){wall=[];}
  renderWall();$('loading').style.display='none';
  const rz=()=>{const z=map.getZoom();const r=z<=4?1.6:z<=6?2.4:z<=9?3.4:z<=12?4.6:6.5;CAMS.forEach(c=>c.m.setRadius(c.vid?r*1.15:r));};map.on('zoomend',rz);rz();
}
function visible(c){return !stOff.has(c.st)&&(!vidOnly||c.vid);}
function applyFilter(){CAMS.forEach(c=>{const v=visible(c),on=map.hasLayer(c.m);if(v&&!on)c.m.addTo(map);else if(!v&&on)map.removeLayer(c.m);});}

// ---------- viewer ----------
let ring=null,useVideo=true;
function open(c,fly){cur=c;$('viewer').style.display='block';useVideo=true;
  $('vname').innerHTML=c.name.replace(/[<>&]/g,'')+(c.vid?'<span class="badge v">VIDEO</span>':'<span class="badge s">SNAPSHOT</span>');
  $('vmeta').textContent=`${NAMES[c.st]||c.st}${c.sub?' · '+c.sub:''} · ${c.src}${c.online?'':' · reported offline'}`;
  $('vid').textContent=c.st+'-'+String(c.k).padStart(5,'0');$('vcoord').textContent=`${c.lat.toFixed(4)}, ${c.lng.toFixed(4)}`;
  $('mode').style.display=c.vid&&c.img?'inline-block':'none';$('mode').textContent='SWITCH TO SNAPSHOT';
  if(feedT)feedT.stop();feedT=feed($('vfeed'),c,true);
  if(ring)map.removeLayer(ring);ring=L.circleMarker([c.lat,c.lng],{renderer,interactive:false,radius:13,color:'#fff',weight:2,fill:false}).addTo(map);
  if(fly)map.flyTo([c.lat,c.lng],Math.max(map.getZoom(),13),{duration:1.2});$('pin').textContent=wall.includes(c)?'PINNED ✓':'PIN TO WALL';}
function closeV(){$('viewer').style.display='none';if(feedT){feedT.stop();feedT=null;}if(ring)map.removeLayer(ring);cur=null;}
$('vx').onclick=closeV;$('zoomto').onclick=()=>cur&&map.flyTo([cur.lat,cur.lng],16,{duration:1});
$('mode').onclick=()=>{if(!cur)return;useVideo=!useVideo;$('mode').textContent=useVideo?'SWITCH TO SNAPSHOT':'SWITCH TO VIDEO';if(feedT)feedT.stop();feedT=feed($('vfeed'),cur,useVideo);};
$('pin').onclick=()=>{if(!cur||wall.includes(cur))return;wall.push(cur);if(wall.length>12)wall.shift();saveWall();renderWall();$('pin').textContent='PINNED ✓';};
function saveWall(){try{localStorage.setItem('camgridusa.wall',JSON.stringify(wall.map(c=>c.img||c.vid)));}catch(e){}}
let wallFeeds=[];
function renderWall(){wallFeeds.forEach(f=>f.stop());wallFeeds=[];const g=$('wallgrid');g.innerHTML='';$('wallbtn').textContent=`WALL (${wall.length})`;
  $('wall').style.display=wall.length&&!$('wallbtn').classList.contains('hide')?'block':'none';
  wall.forEach(c=>{const f=document.createElement('div');f.className='feed';
    f.innerHTML=`<img alt=""><img alt=""><video muted playsinline></video><div class="lost">…</div><div class="ov"><span class="rec"><b></b>${c.st} · ${c.name.replace(/[<>&]/g,'').slice(0,24)}</span></div><span class="x">×</span>`;
    f.onclick=e=>{if(e.target.classList.contains('x')){wall=wall.filter(w=>w!==c);saveWall();renderWall();return;}open(c,true);};
    g.appendChild(f);wallFeeds.push(feed(f,c,true));});}
$('wallbtn').onclick=()=>{$('wallbtn').classList.toggle('hide');renderWall();};
$('clearwall').onclick=()=>{wall=[];saveWall();renderWall();};
$('vidonly').onclick=()=>{vidOnly=!vidOnly;$('vidonly').classList.toggle('on',vidOnly);applyFilter();};
$('patrol').onclick=()=>{if(patrolT){clearInterval(patrolT);patrolT=null;$('patrol').classList.remove('on');return;}$('patrol').classList.add('on');
  let next=null;const pick=()=>{const pool=CAMS.filter(c=>c.online&&visible(c));return pool.length?pool[Math.random()*pool.length|0]:null;};
  const go=()=>{const c=next||pick();if(c)open(c,true);next=pick();setTimeout(()=>{if(patrolT&&next)prefetch(next);},7000);};go();patrolT=setInterval(go,10000);};
// search: camera name, road/area, state name or abbreviation
$('q').addEventListener('input',()=>{const q=$('q').value.trim().toLowerCase();const r=$('res');r.innerHTML='';if(q.length<2)return;
  const hits=[];for(const c of CAMS){if(!visible(c))continue;const hay=(c.name+' '+c.sub+' '+(NAMES[c.st]||'')).toLowerCase();if(hay.includes(q)||c.st.toLowerCase()===q){hits.push(c);if(hits.length>=12)break;}}
  hits.forEach(c=>{const d=document.createElement('div');d.innerHTML=`${c.name.replace(/[<>&]/g,'').slice(0,34)}<span>${c.st}${c.vid?' ▶':''}</span>`;d.onclick=()=>{open(c,true);r.innerHTML='';$('q').value='';};r.appendChild(d);});});
$('q').addEventListener('keydown',e=>{if(e.key==='Enter'){const f=$('res').firstChild;if(f)f.click();}});
addEventListener('keydown',e=>{if(e.key==='Escape'){if(document.activeElement===$('q'))$('q').blur();else closeV();}});
setInterval(()=>{$('vtime').textContent=ts();},500);
boot();
</script></body></html>
"""

def main():
    try:
        srv = Server(("127.0.0.1", PORT), H)
    except OSError:
        print(f"Port {PORT} is busy - is CamGrid USA already running? Open http://127.0.0.1:{PORT}"); sys.exit(1)
    url = f"http://127.0.0.1:{PORT}"
    print("CAMGRID // USA")
    print("Loading camera networks (first run can take ~20 s)...")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    report = load_all()
    for r in report:
        mark = "OK " if r["ok"] else "-- "
        print(f"  {mark}{r['name']:<24} {r['count']:>6} cameras   {r['note']}")
    print(f"  Total: {len(STATE['cams'])} cameras")
    if not load_keys():
        print(f"  Tip: add free 511 API keys in {os.path.basename(KEYS_FILE)} to unlock more states.")
    print(f"Serving at {url}  -  press Ctrl+C to stop.")
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt:
        print("\nStopped.")

if __name__ == "__main__":
    main()
