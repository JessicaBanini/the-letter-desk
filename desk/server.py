"""The writing desk: a local-only server for writing letters.

Run:  ~/video-tools/.venv/bin/python ~/Desktop/thank-you/desk/server.py
Open: http://127.0.0.1:8770/desk

- Serves the public site (../site) at /, and the desk at /desk.
- Each letter lives in site/letters/<id>/ as letter.json, plus a built index.html
  (readable with JavaScript off), plus media/.
- Letters are written by you. The desk never writes or changes your words.
- Bound to 127.0.0.1, so only this Mac can reach the desk.
- Going online: once desk/publish.json says enabled, every save is committed and pushed to
  GitHub (JessicaBanini/the-letter-desk) about 15 s after you stop typing; Vercel builds site/ from it.
"""
import html, json, os, re, secrets, shutil, subprocess, sys, tempfile, threading, time
from datetime import date
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, '..', 'site'))
LETTERS = os.path.join(SITE, 'letters')
TRASH = os.path.join(HERE, 'trash')
TEMPLATE = os.path.join(HERE, 'template.html')
PORT = int(os.environ.get('DESK_PORT', '8770'))
ID_RE = re.compile(r'^[a-z0-9-]{3,80}$')
os.makedirs(LETTERS, exist_ok=True)

OCCASIONS = {  # wax colour only; the words are always yours
    'birthday': '#74305a', 'newyear': '#a8362a', 'thanks': '#2e4a6b',
    'love': '#9b2c3f', 'congrats': '#9a6a1f', 'other': '#5a4636',
}

def today_str():
    d = date.today(); return f"{d.day} {d.strftime('%B')} {d.year}"

def slugify(s):
    s = re.sub(r'[^a-z0-9]+', '-', (s or '').lower()).strip('-')
    return s[:40] or 'letter'

def new_letter(to='', occasion='birthday'):
    lid = f"{slugify(to)}-{secrets.token_hex(3)}"
    return {'id': lid, 'to': to, 'occasion': occasion, 'wax': OCCASIONS.get(occasion, '#a8362a'),
            'date': today_str(), 'greeting': f'Dear {to},' if to else 'Dear ,', 'envelope': f'For {to}' if to else 'For ',
            'sign': '', 'underline': '', 'blocks': [{'type': 'p', 'text': ''}],
            'created': int(time.time()), 'updated': int(time.time())}

def path_of(lid, *rest):
    if not ID_RE.match(lid): raise ValueError('bad id')
    return os.path.join(LETTERS, lid, *rest)

def load(lid):
    with open(path_of(lid, 'letter.json'), encoding='utf-8') as f: return json.load(f)

def esc(s): return html.escape(s or '', quote=True)

def text_html(s):
    return '<br>'.join(esc(x) for x in (s or '').split('\n'))

UL_SVG = '<svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M1 6 C 25 2, 55 9, 99 4"/></svg>'
ROT = [-5, 4, 3, -3, 2, -4]

COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')
DEFAULT_COLORS = {'bg': '#24180f', 'env': '#eadcc2', 'paper': '#f4ecdc'}
INK, LIGHT_INK = '#1f2a44', '#f4ecdc'

def _rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
def _hex(c): return '#' + ''.join(f'{round(max(0, min(1, x)) * 255):02x}' for x in c)
def _lum(h):
    f = lambda x: x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in _rgb(h)); return .2126 * r + .7152 * g + .0722 * b
def _shift(h, dl):
    import colorsys
    hh, l, s = colorsys.rgb_to_hls(*_rgb(h)); return _hex(colorsys.hls_to_rgb(hh, max(0, min(1, l + dl)), s))
def _mix(a, b, t): return _hex(tuple(x * (1 - t) + y * t for x, y in zip(_rgb(a), _rgb(b))))

# ---- real wax seal: a puddle of warm wax with a raised royal impression (crown, laurel, initial, lettered border) ----
def _waxpath(rnd, cx, cy, R):
    import math
    a, b, c = (rnd.uniform(0, 6.28) for _ in range(3))
    drips = [(rnd.uniform(0, 6.28), rnd.uniform(7, 15), rnd.uniform(.12, .22)) for _ in range(rnd.randint(2, 3))]
    pts = []
    for i in range(96):
        t = i / 96 * 2 * math.pi
        r = R * (1 + .035 * math.sin(3 * t + a) + .022 * math.sin(5 * t + b) + .012 * math.sin(11 * t + c))
        for (da, amp, w) in drips:
            d = math.atan2(math.sin(t - da), math.cos(t - da)); r += amp * math.exp(-(d / w) ** 2)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    n = len(pts); out = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for i in range(n):  # Catmull-Rom → cubic Béziers, so the edge is soft like poured wax
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        out += f'C{p1[0] + (p2[0] - p0[0]) / 6:.1f} {p1[1] + (p2[1] - p0[1]) / 6:.1f} {p2[0] - (p3[0] - p1[0]) / 6:.1f} {p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f} {p2[1]:.1f}'
    return out + 'Z'

def _laurel(cx, cy, r, a0, a1, n):
    import math
    stem = []; leaves = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n); stem.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    for i in range(1, n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n); tang = math.degrees(t) + (90 if a1 > a0 else -90)
        for side in (-1, 1):
            off = 4.2 * side; x = cx + (r + off) * math.cos(t); y = cy + (r + off) * math.sin(t)
            leaves.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="6.4" ry="2.5" transform="rotate({tang + 32 * side:.0f} {x:.1f} {y:.1f})"/>')
    d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in stem)
    return f'<path d="{d}" fill="none" stroke="#a6a6a6" stroke-width="2"/>' + ''.join(leaves)

def wax_svg(L, uid):
    import hashlib, random
    rnd = random.Random(int(hashlib.sha1((L['id'] + uid).encode()).hexdigest()[:8], 16))
    wax = L.get('wax') or '#a8362a'; wax = wax if COLOR_RE.match(wax) else '#a8362a'
    light = _shift(wax, .04); deep = _shift(wax, -.12)
    name = re.sub(r'[^A-Za-z]', '', (L.get('sign') or ''))
    initial = name[:1].upper()
    cx = cy = 110
    blob = _waxpath(rnd, cx + rnd.uniform(-2, 2), cy + rnd.uniform(-2, 2), 88)
    turn = rnd.uniform(-12, 12)
    if name:
        unit = ' ✦ ' + name.upper()
        legend = (unit * max(1, round(330 / (len(unit) * 8.6))))
        ring = (f'<path id="lp{uid}" d="M{cx} {cy - 57}a57 57 0 1 1 -.01 0" fill="none"/>'
                f'<text font-family="Fraunces,Georgia,serif" font-size="11" font-weight="700" letter-spacing="1.6" fill="#a4a4a4">'
                f'<textPath href="#lp{uid}" textLength="352" lengthAdjust="spacing">{esc(legend)}</textPath></text>')
    else:
        import math
        ring = ''.join(f'<circle cx="{cx + 57 * math.cos(math.radians(a)):.1f}" cy="{cy + 57 * math.sin(math.radians(a)):.1f}" r="2"/>' for a in range(0, 360, 12))
    crown = ('<rect x="86" y="84" width="48" height="7" rx="1.5"/>'
             '<path d="M86 84 L81 62 L95 73 L103 56 L110 70 L117 56 L125 73 L139 62 L134 84 Z"/>'
             '<circle cx="81" cy="62" r="3.4"/><circle cx="103" cy="56" r="3.4"/><circle cx="117" cy="56" r="3.4"/><circle cx="139" cy="62" r="3.4"/>'
             '<rect x="108.4" y="43" width="3.2" height="13" rx="1"/><rect x="104" y="47.5" width="12" height="3.2" rx="1"/>')
    mono = (f'<text x="110" y="141" text-anchor="middle" font-family="Fraunces,Georgia,serif" font-size="44" font-weight="700">{esc(initial)}</text>'
            if initial else '<path d="M110 104 l6 14 15 1 -12 9 4 15 -13 -8 -13 8 4 -15 -12 -9 15 -1z"/>')
    crest = (f'<g fill="#a6a6a6" transform="rotate({turn:.1f} {cx} {cy}) translate(110 107) scale(.78) translate(-110 -102)">'
             + crown + mono + _laurel(110, 118, 42, 100, 212, 6) + _laurel(110, 118, 42, 80, -32, 6) + '</g>')
    f = f'wf{uid}'
    return (f'<svg viewBox="0 0 220 220" class="waxsvg" aria-hidden="true" focusable="false"><defs>'
            f'<filter id="{f}" x="-12%" y="-12%" width="124%" height="128%" color-interpolation-filters="sRGB">'
            f'<feTurbulence type="fractalNoise" baseFrequency=".03" numOctaves="2" seed="{rnd.randint(1, 999)}" result="n"/>'
            f'<feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="R" yChannelSelector="G" result="g"/>'
            f'<feColorMatrix in="g" type="luminanceToAlpha" result="h0"/>'
            f'<feGaussianBlur in="g" stdDeviation="6" result="m"/>'
            f'<feComposite in="h0" in2="m" operator="arithmetic" k1="1" result="hh"/>'  # rounded edge: the puddle domes down to the paper
            f'<feGaussianBlur in="hh" stdDeviation="1.1" result="h"/>'
            f'<feDiffuseLighting in="h" surfaceScale="7" diffuseConstant=".95" lighting-color="{light}" result="d0"><feDistantLight azimuth="235" elevation="50"/></feDiffuseLighting>'
            f'<feSpecularLighting in="h" surfaceScale="7" specularConstant="1.1" specularExponent="26" lighting-color="#ffffff" result="s"><feDistantLight azimuth="235" elevation="38"/></feSpecularLighting>'
            f'<feSpecularLighting in="h" surfaceScale="7" specularConstant="1" specularExponent="80" lighting-color="#ffffff" result="s2"><feDistantLight azimuth="250" elevation="30"/></feSpecularLighting>'
            f'<feFlood flood-color="{deep}" result="amb"/><feComposite in="d0" in2="amb" operator="arithmetic" k2=".8" k3=".32" result="d"/>'
            f'<feComposite in="d" in2="s" operator="arithmetic" k2="1" k3=".85" result="ds"/>'
            f'<feComposite in="ds" in2="s2" operator="arithmetic" k2="1" k3=".6" result="lit"/>'
            f'<feGaussianBlur in="g" stdDeviation=".7" result="edge"/>'
            f'<feComposite in="lit" in2="edge" operator="in" result="wax"/>'
            f'<feGaussianBlur in="g" stdDeviation="3.2" result="sb"/><feOffset in="sb" dx="1.5" dy="4" result="so"/>'
            f'<feFlood flood-color="#000" flood-opacity=".42"/><feComposite in2="so" operator="in" result="shadow"/>'
            f'<feMerge><feMergeNode in="shadow"/><feMergeNode in="wax"/></feMerge></filter></defs>'
            f'<g filter="url(#{f})">'
            f'<path d="{blob}" fill="#7c7c7c"/>'
            f'<circle cx="{cx}" cy="{cy}" r="73" fill="none" stroke="#c9c9c9" stroke-width="15"/>'  # wax squeezed up around the stamp
            f'<circle cx="{cx}" cy="{cy}" r="66" fill="#686868"/>'  # the pressed, flat field
            f'<circle cx="{cx}" cy="{cy}" r="65" fill="none" stroke="#9a9a9a" stroke-width="2.2"/>'
            f'<g fill="#a4a4a4">{ring}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="49" fill="none" stroke="#9a9a9a" stroke-width="1.6"/>'
            f'{crest}</g></svg>')

def theme_css(L):
    """Your three colours (background, envelope, paper) as CSS variables. Text colours follow, so words stay readable."""
    v = {}
    bg, env, paper = (L.get(k) or '' for k in ('bg', 'env', 'paper'))
    if COLOR_RE.match(bg) and bg.lower() != DEFAULT_COLORS['bg']:
        light = _lum(bg) > .35
        v |= {'bg1': bg, 'bg2': _shift(bg, -.05 if light else .09), 'bg3': _shift(bg, -.12 if light else .22),
              'onbg': '#2a2018' if light else '#efe4d0', 'onbg-soft': '#4a3e32' if light else '#dccbb2'}
    if COLOR_RE.match(env) and env.lower() != DEFAULT_COLORS['env']:
        v |= {'env': env, 'env-back': _shift(env, -.025), 'env-pocket': _shift(env, .025),
              'env-ink': INK if _lum(env) > .3 else LIGHT_INK}
    if COLOR_RE.match(paper) and paper.lower() != DEFAULT_COLORS['paper']:
        ink = INK if _lum(paper) > .3 else LIGHT_INK
        v |= {'paper': paper, 'ink': ink, 'date': _mix(ink, paper, .45)}
    return ('  :root{' + ''.join(f'--{k}:{x};' for k, x in v.items()) + '}') if v else ''

def media_src(item, key):
    v = item.get(key) or ''
    if v.startswith('library:'): return '../../films/' + v[8:]
    return 'media/' + v if v else ''

def build(L):
    """Turn letter.json into a static page. Text is escaped; nothing is added to your words."""
    body, ul_done = [], False
    phrase = (L.get('underline') or '').strip()
    for b in L.get('blocks', []):
        t = b.get('type')
        if t == 'p':
            if not (b.get('text') or '').strip(): continue
            h = text_html(b['text'])
            if phrase and not ul_done:
                ep = esc(phrase)
                if ep in h:
                    h = h.replace(ep, f'<span class="ul">{ep}{UL_SVG}</span>', 1); ul_done = True
            cls = 'ink dimp' if b.get('dim') else 'ink'
            body.append(f'  <p class="{cls}">{h}</p>')
        elif t == 'note':
            if not (b.get('text') or '').strip(): continue
            body.append(f'  <div class="note out"><span class="tape"></span><span class="ink2">{text_html(b["text"])}</span></div>')
        elif t == 'photos':
            items = [i for i in b.get('items', []) if i.get('src') or i.get('video')]
            if not items: continue
            out = []
            for k, it in enumerate(items):
                cap = (it.get('cap') or '').strip()
                capH = f'<span class="cap">{esc(cap)}</span>' if cap else ''
                r = ROT[k % len(ROT)]
                if it.get('video'):
                    mp4 = media_src(it, 'video'); webm = media_src(it, 'webm'); poster = media_src(it, 'src')
                    srcs = (f'<source src="{esc(webm)}" type="video/webm">' if it.get('webm') else '') + f'<source src="{esc(mp4)}" type="video/mp4">'
                    label = f'Play the clip{": " + cap if cap else ""}'
                    out.append(f'<button class="pol out" style="--r:{r}deg" aria-label="{esc(label)}"><span class="tape"></span><video muted playsinline preload="none" width="960" height="540" poster="{esc(poster)}">{srcs}</video>{capH}</button>')
                else:
                    out.append(f'<figure class="pol out" style="--r:{r}deg"><span class="tape"></span><img src="{esc(media_src(it, "src"))}" alt="{esc(it.get("alt") or cap)}" loading="lazy" width="960" height="720">{capH}</figure>')
            one = ' one' if len(out) == 1 else ''
            body.append(f'  <div class="pols{one}">' + ''.join(out) + '</div>')
        elif t == 'stamp':
            if not (b.get('text') or '').strip() and not (b.get('emoji') or '').strip(): continue
            st = f'<span class="stamp out">{esc(b.get("text"))}</span>' if (b.get('text') or '').strip() else ''
            em = f'<span class="emo">{esc(b.get("emoji"))}</span>' if (b.get('emoji') or '').strip() else ''
            body.append(f'  <p>{st}{em}</p>')
    to = (L.get('to') or '').strip()
    rep = {
        '{{TITLE}}': esc(f'A letter for {to}' if to else 'A letter for you'),
        '{{WAX}}': esc(L.get('wax') or '#a8362a'), '{{WAXURL}}': (L.get('wax') or '#a8362a').replace('#', '%23'),
        '{{THEME}}': theme_css(L), '{{WAXSEAL}}': wax_svg(L, 'a'), '{{WAXEND}}': wax_svg(L, 'b'), '{{ROOT}}': '../../', '{{BASE}}': '/letters/' + L['id'] + '/', '{{DATE}}': esc(L.get('date')), '{{DEAR}}': esc(L.get('greeting')),
        '{{ENVELOPE}}': esc(L.get('envelope')), '{{SIGN}}': esc(L.get('sign')), '{{BODY}}': '\n'.join(body),
    }
    with open(TEMPLATE, encoding='utf-8') as f: page = f.read()
    for k, v in rep.items(): page = page.replace(k, v)
    left = re.findall(r'\{\{[A-Z]+\}\}', page)
    if left: raise RuntimeError('the desk needs a restart (close it and double-click Open writing desk again): ' + ', '.join(sorted(set(left))))
    with open(path_of(L['id'], 'index.html'), 'w', encoding='utf-8') as f: f.write(page)
    return {'underline_found': (not phrase) or ul_done}

SHORT_RE = re.compile(r'^[a-z0-9-]{3,40}$')
B36 = '0123456789abcdefghjkmnpqrstuvwxyz'  # no i, l, o: easier to read out loud

def all_letters():
    out = []
    for d in os.listdir(LETTERS):
        try: out.append(load(d))
        except Exception: pass
    return out

RESERVED = {'films', 'fonts', 'img', 'letters', 'index', 'motion', 'desk', 'api'}
OCC_WORD = {'birthday': 'birthday', 'newyear': 'newyear', 'thanks': 'thanks', 'love': 'love', 'congrats': 'congrats'}

def ensure_short(L):
    """A short link: just the first name (/sed). Made once, then kept even if the name changes.
    Second letter to the same name: /sed-birthday, then /sed-2, /sed-3."""
    try:  # the stored link wins over whatever an open desk page sends
        old = load(L['id'])
        if SHORT_RE.match(old.get('short') or ''): L['short'] = old['short']; L['old_shorts'] = old.get('old_shorts', []); return
    except Exception: pass
    if SHORT_RE.match(L.get('short') or ''): return
    taken = set(RESERVED)
    for x in all_letters():
        if x.get('id') != L['id']: taken |= {x.get('short')} | set(x.get('old_shorts') or [])
    base = (slugify(L.get('to')).split('-')[0] or 'letter')[:20]
    if len(base) < 3: base = (base + '-letter')
    cands = [base] + ([base + '-' + OCC_WORD[L['occasion']]] if L.get('occasion') in OCC_WORD else []) + [f'{base}-{n}' for n in range(2, 100)]
    L['short'] = next(c for c in cands if c not in taken)

def write_routes():
    """site/vercel.json: the short links, plus headers that keep letters out of search engines."""
    rw = []
    for x in sorted(all_letters(), key=lambda x: x.get('short') or ''):
        for sh in [x.get('short')] + list(x.get('old_shorts') or []):  # old short links keep working
            if SHORT_RE.match(sh or ''):
                rw += [{'source': '/' + sh, 'destination': '/letters/' + x['id'] + '/'},
                       {'source': '/' + sh + '/', 'destination': '/letters/' + x['id'] + '/'}]
    cfg = {'cleanUrls': False, 'rewrites': rw, 'headers': [
        {'source': '/(.*)', 'headers': [{'key': 'X-Robots-Tag', 'value': 'noindex, nofollow'},
                                        {'key': 'Referrer-Policy', 'value': 'no-referrer'},
                                        {'key': 'X-Content-Type-Options', 'value': 'nosniff'},
                                        {'key': 'Cache-Control', 'value': 'public, max-age=0, must-revalidate'}]}]}
    tmp = os.path.join(SITE, 'vercel.json.tmp')
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(cfg, f, indent=1)
    os.replace(tmp, os.path.join(SITE, 'vercel.json'))

def short_to_id(short):
    for x in all_letters():
        if short == x.get('short') or short in (x.get('old_shorts') or []): return x['id']

def save(L):
    os.makedirs(path_of(L['id'], 'media'), exist_ok=True)
    ensure_short(L)
    L['updated'] = int(time.time())
    tmp = path_of(L['id'], 'letter.json.tmp')
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(L, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path_of(L['id'], 'letter.json'))
    res = build(L); write_routes()
    return res | {'short': L['short']}

PUBLISH = os.path.join(HERE, 'publish.json')
QUIET_S = 15  # wait this long after the last save, so typing doesn't trigger a publish per key

class Publisher:
    """Puts ../site online with the Vercel CLI. One publish at a time; saves during a publish queue one more."""
    def __init__(self):
        self.lock = threading.Lock(); self.timer = None; self.running = False; self.again = False
        self.state = 'idle'; self.error = ''; self.last = 0
    def cfg(self):
        try:
            with open(PUBLISH, encoding='utf-8') as f: return json.load(f)
        except Exception: return {}
    def info(self):
        c = self.cfg()
        return {'enabled': bool(c.get('enabled')), 'url': c.get('url', ''), 'state': self.state, 'error': self.error, 'last': self.last or c.get('last', 0)}
    def soon(self):
        if not self.cfg().get('enabled'): return
        with self.lock:
            if self.timer: self.timer.cancel()
            self.timer = threading.Timer(QUIET_S, self.run); self.timer.daemon = True; self.timer.start()
            if not self.running: self.state = 'waiting'
    def run(self):
        with self.lock:
            if self.running: self.again = True; return
            self.running = True; self.state = 'publishing'; self.error = ''
        try:
            env = os.environ | {'PATH': '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:' + os.environ.get('PATH', '')}
            root = os.path.dirname(HERE)
            git = lambda *a, **k: subprocess.run(['git', *a], cwd=root, env=env, capture_output=True, text=True, timeout=300, **k)
            git('add', '-A')
            if git('diff', '--cached', '--quiet').returncode != 0:
                r = git('commit', '-m', 'Update letters ' + time.strftime('%Y-%m-%d %H:%M'))
                if r.returncode != 0: raise RuntimeError((r.stdout + r.stderr).strip()[-200:] or 'could not save the change')
            r = git('push', '-q', 'origin', 'HEAD:main')
            if r.returncode != 0: raise RuntimeError('could not send to GitHub: ' + (r.stderr.strip().splitlines() or [''])[-1][:160])
            sha = git('rev-parse', 'HEAD').stdout.strip()
            # GitHub → Vercel builds it; wait for Vercel to report the result on the commit (up to 4 min)
            gh = shutil.which('gh', path=env['PATH']) or 'gh'
            for _ in range(48):
                time.sleep(5)
                q = subprocess.run([gh, 'api', f'repos/{self.cfg().get("repo", "JessicaBanini/the-letter-desk")}/commits/{sha}/status', '--jq', '.state + " " + (.statuses|length|tostring)'],
                                   env=env, capture_output=True, text=True, timeout=60)
                st = (q.stdout.strip() or ' 0').split()
                if st[0] == 'success' and st[1:] != ['0']: break
                if st[0] in ('failure', 'error'): raise RuntimeError('Vercel could not build it; see the dashboard')
            c = self.cfg()  # the online address is set in publish.json (https://fromemy.vercel.app)
            self.last = c['last'] = int(time.time())
            with open(PUBLISH + '.tmp', 'w', encoding='utf-8') as f: json.dump(c, f, indent=1)
            os.replace(PUBLISH + '.tmp', PUBLISH)
            self.state = 'done'
        except Exception as e:
            self.state = 'error'; self.error = str(e) or 'publish failed'
        finally:
            with self.lock:
                self.running = False; again, self.again = self.again, False
            if again: self.run()

PUB = Publisher()

def process_media(lid, name, data):
    """Images → 1200 px WebP. Videos → 8 s, 960 px MP4 + WebM (muted) + poster. Returns a photos item."""
    from PIL import Image, ImageOps
    base = f"{slugify(os.path.splitext(name)[0])}-{secrets.token_hex(2)}"
    mdir = path_of(lid, 'media'); os.makedirs(mdir, exist_ok=True)
    ext = os.path.splitext(name)[1].lower()
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, 'in' + (ext or '.bin'))
        with open(src, 'wb') as f: f.write(data)
        if ext in ('.mp4', '.mov', '.m4v', '.webm'):
            mp4 = os.path.join(mdir, base + '.mp4'); webm = os.path.join(mdir, base + '.webm'); png = os.path.join(td, 'p.png')
            vf = 'scale=960:-2:flags=lanczos,fps=30,format=yuv420p'
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-t', '8', '-an', '-vf', vf, '-c:v', 'libx264', '-crf', '26', '-preset', 'medium',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', mp4], check=True)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-an', '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '38', '-deadline', 'good', '-cpu-used', '4', webm], check=True)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '0.4', '-i', mp4, '-frames:v', '1', png], check=True)
            im = Image.open(png).convert('RGB'); im.thumbnail((480, 480)); im.save(os.path.join(mdir, base + '-poster.webp'), quality=80)
            return {'src': base + '-poster.webp', 'video': base + '.mp4', 'webm': base + '.webm', 'cap': ''}
        im = ImageOps.exif_transpose(Image.open(src)).convert('RGB'); im.thumbnail((1200, 1200))
        im.save(os.path.join(mdir, base + '.webp'), quality=82)
        return {'src': base + '.webp', 'cap': ''}

def library():
    fdir = os.path.join(SITE, 'films'); out = []
    if os.path.isdir(fdir):
        for f in sorted(os.listdir(fdir)):
            m = re.match(r'^(.+)-poster-sm\.webp$', f)
            if m:
                n = m.group(1); mp4 = f'{n}-wide-teaser.mp4'
                if os.path.exists(os.path.join(fdir, mp4)):
                    webm = f'{n}-wide-teaser.webm'
                    out.append({'src': 'library:' + f, 'video': 'library:' + mp4, 'webm': ('library:' + webm) if os.path.exists(os.path.join(fdir, webm)) else '', 'name': n})
    return out

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=SITE, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def j(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 300 * 1024 * 1024: raise ValueError('file too big (300 MB max)')
        return self.rfile.read(n)
    def same_origin(self):
        o = self.headers.get('Origin')
        return o is None or o in (f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}')
    def do_GET(self):
        u = urlparse(self.path); p = u.path
        if p in ('/desk', '/desk/'):
            with open(os.path.join(HERE, 'desk.html'), 'rb') as f: b = f.read()
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        if p == '/api/letters':
            out = []
            for d in os.listdir(LETTERS):
                try:
                    L = load(d); first = next((b.get('text', '') for b in L['blocks'] if b.get('type') == 'p' and b.get('text')), '')
                    out.append({k: L.get(k) for k in ('id', 'to', 'occasion', 'date', 'updated', 'wax')} | {'first': first[:90]})
                except Exception: pass
            return self.j(sorted(out, key=lambda x: -(x['updated'] or 0)))
        m = re.match(r'^/api/letters/([a-z0-9-]+)$', p)
        if m:
            try: return self.j(load(m.group(1)))
            except Exception: return self.j({'error': 'not found'}, 404)
        if p == '/api/library': return self.j(library())
        if p == '/api/occasions': return self.j(OCCASIONS)
        if p == '/api/publish': return self.j(PUB.info())
        m = re.match(r'^/([a-z0-9-]{3,40})/?$', p)
        if m and not os.path.exists(os.path.join(SITE, m.group(1))):
            lid = short_to_id(m.group(1))
            if lid: self.path = '/letters/' + lid + '/'
        return super().do_GET()
    def do_POST(self):
        if not self.same_origin(): return self.j({'error': 'forbidden'}, 403)
        p = urlparse(self.path).path
        if p == '/api/publish':
            if not PUB.cfg().get('enabled'): return self.j({'error': 'not set up yet'}, 400)
            threading.Thread(target=PUB.run, daemon=True).start(); return self.j(PUB.info() | {'state': 'publishing'})
        try:
            if p == '/api/letters':
                req = json.loads(self.body() or b'{}'); L = new_letter(req.get('to', '').strip(), req.get('occasion', 'birthday'))
                save(L); return self.j(L)
            m = re.match(r'^/api/letters/([a-z0-9-]+)/media$', p)
            if m:
                lid = m.group(1); load(lid)
                name = unquote(self.headers.get('X-Filename') or 'upload.jpg')
                return self.j(process_media(lid, name, self.body()))
        except subprocess.CalledProcessError: return self.j({'error': 'could not read that video'}, 400)
        except Exception as e: return self.j({'error': str(e)}, 400)
        return self.j({'error': 'not found'}, 404)
    def do_PUT(self):
        if not self.same_origin(): return self.j({'error': 'forbidden'}, 403)
        m = re.match(r'^/api/letters/([a-z0-9-]+)$', urlparse(self.path).path)
        if not m: return self.j({'error': 'not found'}, 404)
        try:
            L = json.loads(self.body()); L['id'] = m.group(1); load(m.group(1))
            res = save(L); PUB.soon()
            return self.j({'ok': True, 'updated': int(time.time())} | res)
        except Exception as e: return self.j({'error': str(e)}, 400)
    def do_DELETE(self):
        if not self.same_origin(): return self.j({'error': 'forbidden'}, 403)
        m = re.match(r'^/api/letters/([a-z0-9-]+)$', urlparse(self.path).path)
        if not m: return self.j({'error': 'not found'}, 404)
        os.makedirs(TRASH, exist_ok=True)
        shutil.move(path_of(m.group(1)), os.path.join(TRASH, f'{m.group(1)}-{int(time.time())}'))
        write_routes(); PUB.soon()
        return self.j({'ok': True})

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'rebuild':
        for d in os.listdir(LETTERS):
            if ID_RE.match(d) and os.path.exists(path_of(d, 'letter.json')): print('built', d, save(load(d)).get('short'))
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'publish':
        PUB.run(); print(PUB.info()); sys.exit(0 if PUB.state == 'done' else 1)
    print(f'Writing desk: http://127.0.0.1:{PORT}/desk')
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
