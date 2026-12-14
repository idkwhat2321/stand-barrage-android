# STAND BARRAGE - FIRST PERSON  (pygame, touch + keyboard, with menus)
# Android: install "Pydroid 3" -> Pip -> install "pygame" -> open this file -> Play.   Desktop: pip install pygame
# Touch : drag left side = move | hold BARRAGE = punch | tap top numbers = swap stand | II = pause
# Keys  : WASD/arrows move, SPACE punch, 1-8 stand, ESC pause/back, R reset
import pygame, random, math, sys, os, json

pygame.init()
W, H, F = 900, 500, 420
ANDROID = bool(os.environ.get("ANDROID_ARGUMENT")) or hasattr(sys, "getandroidapilevel")
try:    screen = pygame.display.set_mode((W, H), pygame.SCALED | (pygame.FULLSCREEN if ANDROID else 0))
except Exception: screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("STAND BARRAGE")
clock = pygame.time.Clock()
view = pygame.Surface((W, H)); glow = pygame.Surface((W, H), pygame.SRCALPHA)
SHOT = sys.argv[sys.argv.index("--shot") + 1:] if "--shot" in sys.argv else None
R = pygame.Rect

_rect, _ell, _line, _circ = pygame.draw.rect, pygame.draw.ellipse, pygame.draw.line, pygame.draw.circle
def _ri(r): return tuple(int(v) for v in r)
def rrect(surf, col, rect, width=0, border_radius=0):
    try: _rect(surf, col, _ri(rect), int(width), border_radius=border_radius)
    except TypeError: _rect(surf, col, _ri(rect), int(width))
def eclip(surf, col, rect, width=0): _ell(surf, col, _ri(rect), int(width))
def line(surf, col, a, b, width=1): _line(surf, col, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), int(width))
def circ(surf, col, c, r, width=0): _circ(surf, col, (int(c[0]), int(c[1])), max(1, int(r)), int(width))

_fc = {}
def FNT(sz):
    if sz not in _fc: _fc[sz] = pygame.font.SysFont("impact", sz)
    return _fc[sz]
def text(surf, msg, sz, col, x, y, anchor="c", shadow=True):
    def put(c, dx):
        im = FNT(sz).render(msg, True, c); r = im.get_rect()
        if anchor == "c": r.center = (x, y)
        elif anchor == "l": r.midleft = (x, y)
        else: r.midright = (x, y)
        surf.blit(im, r.move(dx, dx))
    if shadow: put((0, 0, 0), 2)
    put(col, 0)
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def lerp(a, b, t): return a + (b - a) * t

# Change any "cry" to your own battle cry!
STANDS = [
    dict(name="Iron Comet",   color=(80, 140, 255),  rate=3, dmg=1.0, cry="HAH",    desc="Balanced all-rounder", fist=.23),
    dict(name="Crimson Gale", color=(255, 80, 80),   rate=2, dmg=.6,  cry="TATATA", desc="Blazing rapid fire",  fist=.20),
    dict(name="Golden Dusk",  color=(255, 210, 60),  rate=5, dmg=2.2, cry="BAMBAM", desc="Slow, crushing hits", fist=.30, knock=2.0),
    dict(name="Jade Tempest", color=(60, 220, 120),  rate=6, dmg=.7,  cry="WHAM",   desc="Fan of fists",        fist=.23, spread=True),
    dict(name="Violet Echo",  color=(180, 100, 255), rate=3, dmg=.8,  cry="ZUZUZU", desc="Perfect aim",         fist=.22, homing=True),
    dict(name="Frost Pulse",  color=(120, 240, 255), rate=4, dmg=.8,  cry="CHILL",  desc="Freezes the dummy",   fist=.22, freeze=True),
    dict(name="Ember Rush",   color=(255, 150, 40),  rate=4, dmg=.7,  cry="BURN",   desc="Sets it on fire",     fist=.22, burn=True),
    dict(name="Obsidian Ward",color=(170, 170, 190), rate=4, dmg=.8,  cry="GRAH",   desc="Huge knockback",      fist=.25, knock=3.0),
]
for s in STANDS: s["dark"] = mix(s["color"], (0, 0, 0), .35); s.setdefault("knock", 1.0)
GLOW = (255, 255, 230)

# ---------- shaded sphere ----------
def ball2d(surf, sx, sy, Rr, col, n=7, lt_mix=.65, outline=False):
    if Rr < 1 or sx + Rr < 0 or sx - Rr > W or sy + Rr < 0 or sy - Rr > H: return
    dk, lt = mix(col, (0, 0, 0), .6), mix(col, (255, 255, 255), lt_mix)
    if outline: circ(surf, mix(col, (0, 0, 0), .8), (int(sx), int(sy)), int(Rr) + 2)
    for k in range(n):
        t = k / max(1, n - 1); circ(surf, mix(dk, lt, t ** 1.3), (int(sx - .22 * Rr * t), int(sy - .28 * Rr * t)), max(1, int(Rr * (1 - .15 * t))))
def proj(x, y, z):
    z = max(z, .12); s = F / z; return W / 2 + x * s, H / 2 - y * s, s
def sphere(x, y, z, r, col, surf=None, n=7):
    if z < .25: return
    sx, sy, s = proj(x, y, z); ball2d(surf or view, sx, sy, int(min(r * s, 1200)), col, n)
def limb(p0, p1, r0, r1, col, steps=9):
    n = 3 if steps > 12 else 7
    for i in range(steps + 1):
        t = i / steps; sphere(lerp(p0[0], p1[0], t), lerp(p0[1], p1[1], t), lerp(p0[2], p1[2], t), lerp(r0, r1, t), col, None, n)

# ---------- 3D stand models (same designs as the .glb files) built from shaded spheres ----------
def build_model(i):
    S = STANDS[i]; body, arm = S["color"], S["dark"]; P = []
    def ball(c, r, col): P.append((c[0], c[1], c[2], r, col))
    def chain(a, b, r0, r1, col):
        n = max(2, int(math.dist(a, b) / (min(r0, r1) * .7)))
        for k in range(n + 1): t = k / n; ball([lerp(a[j], b[j], t) for j in range(3)], lerp(r0, r1, t), col)
    def ell(c, s, col):
        ax = max(range(3), key=lambda j: s[j]); r = sum(s[j] for j in range(3) if j != ax) / 2
        n = max(1, round(s[ax] / r)); L = s[ax] - r
        for k in range(n):
            p = list(c); p[ax] += 0 if n == 1 else lerp(-L, L, k / (n - 1)); ball(p, r, col)
    def spike(b, d, r, h, col):
        ln = math.sqrt(sum(x * x for x in d)); u = [x / ln for x in d]
        for k in range(6): t = k / 5; ball([b[j] + u[j] * h * t for j in range(3)], max(.012, r * (1 - t)), col)
    for s in (1, -1):
        fw = 0 if s == 1 else -.08; sh, el = (s * .56, 1.88, 0), (s * .62, 1.5, .18 + fw); wr = (s * .34, 1.74, .6 + fw); fi = (s * .31, 1.76, .72 + fw)
        ball(sh, .17, body); chain(sh, el, .105, .1, body); chain(el, wr, .095, .085, body)
        chain([lerp(el[j], wr[j], .6) for j in range(3)], wr, .125, .125, arm); ball(fi, .13, body)
        for k in range(4): ball((fi[0] + (k - 1.5) * .05, fi[1] + .05, fi[2] + .1), .04, mix(body, (255, 255, 255), .3))
        fz = .28 if s == 1 else -.05; kn = .1 if s == 1 else 0
        chain((s * .2, 1.0, 0), (s * .22, .55, kn), .15, .13, body); chain((s * .22, .55, kn), (s * .22, .14, fz - .1), .12, .1, body)
        ell((s * .22, .07, fz + .06), (.12, .08, .22), arm)
    ell((0, 1.45, 0), (.42, .55, .26), body); ell((.2, 1.72, .15), (.2, .15, .12), body); ell((-.2, 1.72, .15), (.2, .15, .12), body)
    ell((0, 1.02, 0), (.33, .2, .22), arm); chain((0, 1.95, 0), (0, 2.12, 0), .1, .1, body)
    ell((0, 2.34, .02), (.2, .26, .23), body); ell((0, 2.2, .08), (.15, .12, .17), body); ell((0, 2.4, .17), (.2, .035, .1), arm)
    for s in (1, -1): ball((s * .09, 2.35, .22), .04, GLOW)
    for y in (1.5, 1.35, 1.2):
        for s in (1, -1): ball((s * .08, y, .23), .07, body)
    if i == 0:
        ell((0, 2.62, -.02), (.03, .22, .3), arm); ell((.6, 2.0, 0), (.26, .1, .24), arm); ell((-.6, 2.0, 0), (.26, .1, .24), arm); ball((0, 1.75, .27), .06, GLOW)
    elif i == 1:
        for s in (1, -1):
            chain((s * .42, 1.7, 0), (s * .5, 1.35, .25), .08, .08, body); chain((s * .5, 1.35, .25), (s * .3, 1.45, .6), .07, .07, body)
            ball((s * .28, 1.46, .7), .1, body); spike((s * .14, 2.55, 0), (s * .6, 1, -.2), .05, .3, arm)
    elif i == 2:
        for s in (1, -1): ball((s * .31, 1.76, .72 + (0 if s == 1 else -.08)), .2, arm); ell((s * .6, 2.0, 0), (.24, .14, .24), arm)
        for k in range(7): a = k * 2 * math.pi / 7; spike((.2 * math.cos(a), 2.56, .2 * math.sin(a)), (0, 1, 0), .05, .28, arm)
    elif i == 3:
        for a in (-1.0, -.5, 0, .5, 1.0): spike((math.sin(a) * .3, 1.9, -.28), (math.sin(a), .5 * math.cos(a), -.9), .08, 1.1, arm)
        ell((0, 1.75, -.27), (.3, .4, .1), arm)
    elif i == 4:
        for k in range(36): a = k * 2 * math.pi / 36; ball((.84 * math.cos(a), 1.5, .84 * math.sin(a)), .02, arm)
        for k in range(10): a = k * 2 * math.pi / 10; ball((.84 * math.cos(a), 1.5, .84 * math.sin(a)), .08, GLOW)
    elif i == 5:
        ice = mix(body, (255, 255, 255), .3)
        for s in (1, -1):
            spike((s * .3, 2.5, 0), (s * .5, 1, 0), .08, .5, ice); spike((s * .62, 2.0, 0), (s * .7, 1, 0), .1, .6, ice); spike((s * .15, 2.52, -.1), (s * .2, .6, -.6), .06, .4, ice)
        spike((0, 2.55, 0), (0, 1, 0), .1, .7, ice)
    elif i == 6:
        fl = [(255, 200, 60), (255, 120, 20)]
        for k, x in enumerate((-.2, 0, .2)): spike((x, 2.55, 0), (x * 2, 1, -.1), .08, .45 + .25 * (k == 1), fl[k % 2])
        for x in (-.25, 0, .25): spike((x, 1.8, -.28), (x, .5, -1), .12, .8, fl[0 if x == 0 else 1])
    else:
        for a in range(0, 360, 30):
            ball((.7 * math.cos(math.radians(a)) * .85, 1.5 + .7 * math.sin(math.radians(a)) * .85, 1.0), .09, arm)
        ell((0, 1.5, 1.0), (.55, .55, .1), arm); ball((0, 1.5, 1.12), .2, body)
        for s in (1, -1): spike((s * .6, 2.0, 0), (s * .8, 1, 0), .08, .35, arm); spike((s * .45, 2.05, 0), (s * .4, 1, 0), .06, .3, arm)
    return P
MODELS = [build_model(i) for i in range(8)]

def draw_model(surf, i, yaw, cx, cy, sc):
    c, s = math.cos(yaw), math.sin(yaw); L = []
    for (x, y, z, r, col) in MODELS[i]:
        L.append((-x * s + (z - .2) * c, cx + (x * c + (z - .2) * s) * sc, cy - (y - 1.35) * sc, r * sc, col))
    L.sort(key=lambda q: q[0])
    for zr, sx, sy, rr, col in L: ball2d(surf, sx, sy, int(rr), col, 4, .3, True)

# ---------- state ----------
DZ, REACH, DHP = 6.5, 5.6, 500
btns = [R(234 + i * 54, 40, 48, 44) for i in range(8)]
FIRE = (790, 390); FIRE_R = 80
U = dict(mode="menu", sel=0, yaw=.5, frm="menu", flash=None, ft=0, best=0, parts=[[random.randint(0, W), random.randint(0, H), random.uniform(.3, 1.2), random.randint(2, 6)] for _ in range(40)])
touches = {}
try: SAVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stand_save.json")
except Exception: SAVE = "stand_save.json"

def reset(stand=0):
    return dict(px=0.0, pz=3.5, yaw=0.0, ph=0.0, lock=False, stand=stand, t=0, ehp=DHP, a=0.0, av=0.0, flash=0, frozen=0, burn=0, broke=0, score=0,
                ptimer=0, gtimer=0, nextf=0, shake=0, ghosts=[], sparks=[], texts=[],
                fists=[dict(p=None, side=-1, hit=False), dict(p=None, side=1, hit=False)])

g = reset()
def save():
    if SHOT: return
    try: json.dump(dict(stand=g["stand"], best=U["best"]), open(SAVE, "w"))
    except Exception: pass
try:
    d = json.load(open(SAVE)); g["stand"] = int(d.get("stand", 0)) % 8; U["best"] = int(d.get("best", 0))
except Exception: pass

def setmode(m): U["mode"] = m; touches.clear()

def buttons():
    m = U["mode"]
    if m == "menu": return [(R(60, 150, 340, 70), "PLAY", "play", None), (R(60, 235, 340, 70), "STANDS", "stands", None), (R(60, 320, 340, 70), "HOW TO PLAY", "how", None)]
    if m == "how": return [(R(360, 420, 180, 60), "BACK", "back", None)]
    if m == "pause": return [(R(280, 140, 340, 70), "RESUME", "resume", None), (R(280, 225, 340, 70), "STANDS", "stands", None), (R(280, 310, 340, 70), "MAIN MENU", "menu", None)]
    if m == "select":
        L = [(R(20, 240, 80, 80), "<", "prev", None), (R(800, 240, 80, 80), ">", "next", None), (R(20, 430, 140, 60), "BACK", "back", None), (R(740, 430, 140, 60), "EQUIP", "equip", None)]
        return L + [(R(int(450 + (i - 3.5) * 54 - 24), 436, 48, 48), str(i + 1), f"pick:{i}", STANDS[i]["color"]) for i in range(8)]
    if m == "play": return [(R(10, 62, 64, 42), "II", "pause", None), (R(780, 36, 100, 40), "LOCK", "lock", None)] + [(btns[i], str(i + 1), f"stand:{i}", STANDS[i]["color"]) for i in range(8)]
    return []

def do(a):
    global g
    if a == "play": lk = g["lock"]; g = reset(g["stand"]); g["lock"] = lk; setmode("play")
    elif a == "lock": g["lock"] = not g["lock"]
    elif a == "stands": U["frm"] = U["mode"]; U["sel"] = g["stand"]; setmode("select")
    elif a == "how": setmode("how")
    elif a == "back": setmode(U["frm"] if U["mode"] == "select" else "menu")
    elif a == "resume": setmode("play")
    elif a == "menu": save(); setmode("menu")
    elif a == "pause": setmode("pause")
    elif a == "prev": U["sel"] = (U["sel"] - 1) % 8
    elif a == "next": U["sel"] = (U["sel"] + 1) % 8
    elif a.startswith("pick:"): U["sel"] = int(a[5:])
    elif a == "equip": g["stand"] = U["sel"]; save(); setmode(U["frm"])
    elif a.startswith("stand:"): g["stand"] = int(a[6:])

def press(i, x, y):
    for r, lab, a, c in buttons():
        if r.inflate(10, 10).collidepoint(x, y): U["flash"] = r; U["ft"] = 7; do(a); return
    if U["mode"] == "play":
        role = "fire" if (x - FIRE[0]) ** 2 + (y - FIRE[1]) ** 2 < (FIRE_R * 1.3) ** 2 else ("joy" if x < W * .45 and y > 110 else ("look" if y > 110 else None))
        touches[i] = dict(role=role, x=x, y=y, ox=x, oy=y)
    elif U["mode"] == "select": touches[i] = dict(role="rot", x=x, y=y, ox=x, oy=y)
def drag(i, x, y):
    t = touches.get(i)
    if t:
        if t["role"] == "rot": U["yaw"] += (x - t["x"]) * .012
        elif t["role"] in ("look", "fire"): g["yaw"] += (x - t["x"]) * .006
        t["x"], t["y"] = x, y
def release(i): touches.pop(i, None)
FD, FM, FU = (getattr(pygame, n, -1) for n in ("FINGERDOWN", "FINGERMOTION", "FINGERUP"))

# ---------- gameplay ----------
def cam(x, z):
    dx, dz = x - g["px"], z - g["pz"]; c, sn = math.cos(g["yaw"]), math.sin(g["yaw"]); return dx * c - dz * sn, dx * sn + dz * c
def dworld(): return 4.5 * math.sin(g["ph"]), 4.0 + 4.5 * math.cos(g["ph"])
def dummy_pos(): return cam(*dworld())
def aligned():
    Xd, Zd = dummy_pos(); return Zd > .8 and abs(Xd) < .55 * Zd + .5

def torso_target():
    Xd, Zd = dummy_pos(); a = g["a"]; return Xd, -.5 + .7 * math.cos(a), Zd + .7 * math.sin(a) - .52
def burst(x, y, z, col, n=10):
    sx, sy, _ = proj(x, y, z)
    for _ in range(n):
        ang = random.uniform(0, 6.28); sp = random.uniform(3, 11); g["sparks"].append([sx, sy, math.cos(ang) * sp, math.sin(ang) * sp, random.randint(8, 16), col])
def smash(x, y, z):
    g["broke"] = 1; g["av"] = .04; g["score"] += 1; g["shake"] = 14; U["best"] = max(U["best"], g["score"]); burst(x, y, z, (255, 255, 255), 40); save()
def hit(dmg, x, y, z, col, big=False):
    S = STANDS[g["stand"]]
    if g["broke"]: return
    g["ehp"] -= dmg * (1.3 if g["frozen"] > 0 else 1.0); g["av"] += .0085 * dmg * S["knock"] * (2 if big else 1); g["flash"] = 3
    g["shake"] = max(g["shake"], 6 if big else 2) * (1.6 if S["knock"] > 1.5 and big else 1)
    if S.get("freeze"): g["frozen"] = 70
    if S.get("burn"): g["burn"] = 100
    burst(x, y, z, col, 14 if big else 6)
    if g["ehp"] <= 0: smash(x, y, z)

def sim(S, fire, mx, mz):
    global g
    g["t"] += 1
    c, sn = math.cos(g["yaw"]), math.sin(g["yaw"])
    g["px"] += (sn * mz + c * mx) * .06; g["pz"] += (c * mz - sn * mx) * .06
    wx, wz = dworld(); ex, ez = g["px"] - wx, g["pz"] - wz; dd = math.hypot(ex, ez)
    if 0 < dd < 1.3: g["px"] = wx + ex / dd * 1.3; g["pz"] = wz + ez / dd * 1.3
    rr = math.hypot(g["px"], g["pz"] - 4)
    if rr > 8.5: g["px"] *= 8.5 / rr; g["pz"] = 4 + (g["pz"] - 4) * 8.5 / rr
    if g["lock"]:
        diff = (math.atan2(wx - g["px"], wz - g["pz"]) - g["yaw"] + math.pi) % (2 * math.pi) - math.pi; g["yaw"] += diff * .12
    if g["frozen"] <= 0 and not g["broke"]: g["ph"] += .004
    g["a"] += g["av"]
    if not g["broke"]: g["av"] += -.035 * g["a"] - .07 * g["av"]
    else:
        g["a"] = min(1.45, g["a"] + .02); g["broke"] += 1
        if g["broke"] > 90:
            keep = {k: g[k] for k in ("px", "pz", "yaw", "lock", "score")}; g = reset(g["stand"]); g.update(keep); return
    g["flash"] = max(0, g["flash"] - 1); g["frozen"] = max(0, g["frozen"] - 1)
    if g["burn"] > 0:
        g["burn"] -= 1
        if not g["broke"]:
            g["ehp"] -= .2
            if g["ehp"] <= 0: smash(*torso_target())
    Xd, ty, tz = torso_target(); ok = aligned(); in_range = ok and tz <= REACH + .05
    if fire:
        g["gtimer"] += 1; g["ptimer"] += 1
        if g["gtimer"] >= S["rate"]:
            g["gtimer"] = 0
            for off in ((-.9, 0, .9) if S.get("spread") else (0,)):
                sc = .05 if S.get("homing") else .45
                e = (Xd + off * .5 + random.uniform(-sc, sc), ty + random.uniform(-sc, sc * 1.5), min(tz, REACH)) if ok else (off * .5 + random.uniform(-.5, .5), random.uniform(-.4, .4), 4.5)
                g["ghosts"].append(dict(t=0, ok=ok, s=(random.uniform(-.7, .7), random.uniform(-.5, .2), 1.0), e=e))
            if random.random() < .55: g["texts"].append([random.randint(120, 780), random.randint(120, 330), S["cry"], 22, random.randint(34, 56)])
        if g["ptimer"] >= max(4, S["rate"] * 2):
            g["ptimer"] = 0; f = g["fists"][g["nextf"]]; g["nextf"] ^= 1
            if f["p"] is None: f["p"] = 0.0; f["hit"] = False
    for f in g["fists"]:
        if f["p"] is not None:
            f["p"] += 1 / 8
            if f["p"] >= .5 and not f["hit"]:
                f["hit"] = True
                if in_range: hit(S["dmg"] * 2.5, Xd + f["side"] * .13, ty, tz, S["color"], True)
                g["shake"] = max(g["shake"], 3)
            if f["p"] >= 1: f["p"] = None
    for gh in g["ghosts"][:]:
        gh["t"] += .16
        if gh["t"] >= 1:
            g["ghosts"].remove(gh)
            if gh["ok"]: hit(S["dmg"], *gh["e"], S["color"])
    g["shake"] = int(g["shake"] * .8)
    for sp in g["sparks"][:]:
        sp[0] += sp[2]; sp[1] += sp[3]; sp[3] += .5; sp[4] -= 1
        if sp[4] <= 0: g["sparks"].remove(sp)

def seg3(a, b, col, w=1):
    N = .3
    if a[2] < N and b[2] < N: return
    if a[2] < N: t = (N - a[2]) / (b[2] - a[2]); a = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    elif b[2] < N: t = (N - b[2]) / (a[2] - b[2]); b = tuple(b[i] + (a[i] - b[i]) * t for i in range(3))
    line(view, col, proj(*a)[:2], proj(*b)[:2], w)
def draw_room(S, spot=True):
    for y in range(0, H // 2, 10): view.fill(mix((14, 8, 30), (45, 22, 70), y / (H / 2)), (0, y, W, 10))
    rrect(view, (60, 35, 90), (0, H // 2 - 60, W, 60)); hy = H // 2; view.fill((36, 30, 50), (0, hy, W, H - hy)); Y0 = -1.6
    for k in range(-9, 10):
        v = k * 2
        a, b = cam(v, -16), cam(v, 24); seg3((a[0], Y0, a[1]), (b[0], Y0, b[1]), (70, 55, 100))
        a, b = cam(-18, v + 4), cam(18, v + 4); seg3((a[0], Y0, a[1]), (b[0], Y0, b[1]), (70, 55, 100))
    ring = [cam(10 * math.cos(i * math.pi / 32), 4 + 10 * math.sin(i * math.pi / 32)) for i in range(65)]
    for i in range(64): seg3((ring[i][0], Y0, ring[i][1]), (ring[i + 1][0], Y0, ring[i + 1][1]), mix((36, 30, 50), S["color"], .7), 3)
    for i in range(16):
        X, Z = cam(13 * math.cos(i * math.pi / 8), 4 + 13 * math.sin(i * math.pi / 8))
        if Z > .5: a = proj(X, 3.5, Z); b = proj(X, Y0, Z); line(view, (95, 65, 150), a[:2], b[:2], max(2, int(.35 * a[2])))
    if spot:
        Xd, Zd = dummy_pos()
        if Zd > .6: sx, sy, sc = proj(Xd, Y0, Zd); eclip(view, mix((36, 30, 50), S["color"], .25), (sx - 1.2 * sc, sy - .3 * sc, 2.4 * sc, .6 * sc))

def draw_dummy():
    Xd, Zd = dummy_pos()
    if Zd < .6: return
    a = g["a"]; Y0 = -1.6; tint = (150, 225, 255) if g["frozen"] > 0 else None
    def C(c):
        c = mix(c, tint, .6) if tint else c
        return mix(c, (255, 255, 255), .5) if g["flash"] > 0 else c
    def up(y, x=0): return (Xd + x, -.5 + y * math.cos(a), Zd + y * math.sin(a))
    bx, by, bs = proj(Xd, Y0, Zd); eclip(view, (35, 30, 45), (bx - .8 * bs, by - .2 * bs, 1.6 * bs, .4 * bs))
    limb((Xd, Y0 + .1, Zd), (Xd, -.5, Zd), .1, .1, C((120, 120, 135)), 5)
    cloth = C((205, 170, 110)); p = up(.12); sphere(p[0], p[1], p[2], .42, cloth)
    for s in (1, -1): limb(up(.95, s * .5), up(.55, s * .8), .13, .12, cloth, 5)
    p = up(.72); sphere(p[0], p[1], p[2], .54, cloth); h = up(1.6); sphere(h[0], h[1], h[2], .32, cloth)
    t = up(.72); tz = t[2] - .5
    for r, c in ((.32, (200, 40, 40)), (.22, (240, 240, 240)), (.12, (200, 40, 40))):
        sx, sy, s = proj(t[0], t[1], tz); circ(view, C(c), (int(sx), int(sy)), max(1, int(r * s)))
    sx, sy, s = proj(h[0], h[1], h[2] - .3)
    for dxm in (-.1, .1): circ(view, (40, 25, 15), (int(sx + dxm * s), int(sy - .05 * s)), max(1, int(.04 * s)))
    if g["burn"] > 0:
        for _ in range(6): sphere(t[0] + random.uniform(-.4, .4), t[1] + random.uniform(-.3, .9), tz, random.uniform(.08, .18), random.choice([(255, 200, 40), (255, 110, 20), (230, 50, 10)]), glow)

def draw_pov(S, firing):
    Xd, ty, tz = torso_target(); tz_c = min(tz, REACH); ok = aligned()
    for f in g["fists"]:
        s = f["side"]; p = f["p"]; rest = (s * .5, -.58 + math.sin(g["t"] / 25 + s) * .015, 1.2)
        if p is None: pos = rest
        else: e = math.sin(math.pi * p); tgt = (Xd + s * .13, ty + s * .04, tz_c) if ok else (s * .13, 0.0, 4.2); pos = tuple(lerp(rest[i], tgt[i], e) for i in range(3))
        sh = (s * .85, -1.15, .45); limb(sh, pos, .19, S["fist"] * .8, S["color"], 22)
        for tt in (.55, .7, .85):
            q = tuple(lerp(sh[i], pos[i], tt) for i in range(3)); sphere(q[0], q[1], q[2], lerp(.19, S["fist"] * .8, tt) * 1.08, S["dark"] if tt != .7 else S["color"])
        r = S["fist"]; sphere(pos[0], pos[1], pos[2], r, S["color"])
        for k in range(4): sphere(pos[0] + (k - 1.5) * r * .5, pos[1] + r * .32, pos[2] + r * .1, r * .26, mix(S["color"], (255, 255, 255), .25))
        sphere(pos[0] - s * r * .85, pos[1] - r * .05, pos[2] - r * .1, r * .3, S["color"])
        if firing: sx, sy, sc = proj(*pos); circ(glow, S["color"] + (60,), (int(sx), int(sy)), int(min(r * sc * 1.7, 600)))

def render_game(S, fire):
    glow.fill((0, 0, 0, 0)); draw_room(S); draw_dummy()
    for gh in sorted(g["ghosts"], key=lambda q: -q["e"][2]):
        pos = tuple(lerp(gh["s"][i], gh["e"][i], gh["t"]) for i in range(3)); prev = tuple(lerp(gh["s"][i], gh["e"][i], max(0, gh["t"] - .35)) for i in range(3))
        line(glow, S["color"] + (90,), proj(*prev)[:2], proj(*pos)[:2], max(2, int(.05 * proj(*pos)[2]))); sphere(pos[0], pos[1], pos[2], .14, S["color"])
    draw_pov(S, fire)
    ox, oy = (random.randint(-g["shake"], g["shake"]), random.randint(-g["shake"], g["shake"])) if g["shake"] else (0, 0)
    view.blit(glow, (0, 0)); screen.fill((0, 0, 0)); screen.blit(view, (ox, oy))
    for s in g["sparks"]: circ(screen, s[5], (int(s[0]), int(s[1])), max(1, s[4] // 4))
    for t in g["texts"][:]:
        if U["mode"] == "play": t[3] -= 1; t[1] -= 1.5
        if t[3] <= 0: g["texts"].remove(t); continue
        text(screen, t[2], t[4], S["color"], t[0], t[1], "l")
    Xd, ty, tz = torso_target()
    rrect(screen, (60, 60, 60), (690, 10, 200, 16)); rrect(screen, (230, 60, 60), (690, 10, 200 * max(0, g["ehp"]) / DHP, 16))
    text(screen, f"{S['name']} - {S['desc']}", 19, S["color"], 10, 18, "l"); text(screen, f"Dummies broken: {g['score']}", 19, (255, 255, 255), 10, 44, "l")
    Xh, Zh = dummy_pos()
    if not g["broke"]:
        if not aligned(): text(screen, "<< TURN" if Xh < 0 else "TURN >>", 30, (255, 255, 120), W // 2 + (-300 if Xh < 0 else 300), 250)
        elif tz > REACH + .05: text(screen, "MOVE CLOSER!", 30, (255, 255, 120), W // 2, 120)
    rx, ry = 845, 128; circ(screen, (110, 100, 150), (rx, ry), 42, 2); vx, vy = Xh * 5, -Zh * 5; dv = math.hypot(vx, vy)
    if dv > 38: vx, vy = vx * 38 / dv, vy * 38 / dv
    circ(screen, (230, 60, 60), (rx + vx, ry + vy), 6); circ(screen, S["color"], (rx, ry), 5)
    if g["broke"]: text(screen, "BROKEN!", 56, (255, 255, 255), W // 2, 130)
    joy = next((t for t in touches.values() if t["role"] == "joy"), None); jx, jy = (joy["ox"], joy["oy"]) if joy else (120, 400)
    circ(screen, (110, 100, 150), (int(jx), int(jy)), 60, 3)
    if joy:
        dx, dy = joy["x"] - jx, joy["y"] - jy; d = max(1, math.hypot(dx, dy)); c = min(d, 60) / d
        circ(screen, (170, 160, 220), (int(jx + dx * c), int(jy + dy * c)), 26)
    else: circ(screen, (110, 100, 150), (int(jx), int(jy)), 26, 3)
    held = any(t["role"] == "fire" for t in touches.values())
    circ(screen, S["color"] if held else (70, 60, 100), FIRE, FIRE_R); circ(screen, S["color"], FIRE, FIRE_R, 4); text(screen, "BARRAGE", 26, (255, 255, 255), *FIRE)

def draw_ui():
    S = STANDS[g["stand"]]
    for r, lab, a, c in buttons():
        base = c or (70, 60, 120)
        if U["ft"] > 0 and U["flash"] == r: base = mix(base, (255, 255, 255), .5)
        rrect(screen, base, r, border_radius=14)
        sel = (a == f"pick:{U['sel']}") or (a == f"stand:{g['stand']}") or (a == "lock" and g["lock"])
        rrect(screen, (255, 255, 255) if sel else (S["color"] if not c else mix(c, (0, 0, 0), .4)), r, 4 if sel else 3, border_radius=14)
        text(screen, lab, 30 if r.h > 55 and not c else 24, (20, 20, 30) if c else (255, 255, 255), r.centerx, r.centery, shadow=not c)
    U["ft"] = max(0, U["ft"] - 1)

def menu_bg(S):
    g["yaw"] += .004
    draw_room(S, False); screen.blit(view, (0, 0))
    for p in U["parts"]:
        p[1] -= p[2]
        if p[1] < -10: p[0] = random.randint(0, W); p[1] = H + 10
        circ(screen, mix((20, 10, 40), S["color"], .5), (int(p[0]), int(p[1])), p[3])

def stand_stage(i, cx, cy, sc):
    S = STANDS[i]; glow.fill((0, 0, 0, 0)); circ(glow, S["color"] + (45,), (cx, cy), int(sc * 1.6)); eclip(glow, (0, 0, 0, 120), (cx - sc * .7, cy + sc * 1.3, sc * 1.4, sc * .3))
    screen.blit(glow, (0, 0)); draw_model(screen, i, U["yaw"], cx, cy, sc)

def render_menu():
    S = STANDS[g["stand"]]; menu_bg(S); stand_stage(g["stand"], 660, 270, 105)
    text(screen, "STAND", 70, S["color"], 60, 52, "l"); text(screen, "BARRAGE", 70, (255, 255, 255), 60, 112, "l")
    text(screen, f"Equipped: {S['name']}   |   Best: {U['best']} dummies", 20, (200, 200, 230), 60, 420, "l"); draw_ui()

def render_select():
    i = U["sel"]; S = STANDS[i]; menu_bg(S); stand_stage(i, 450, 262, 100)
    text(screen, S["name"].upper(), 48, S["color"], W // 2, 38); text(screen, S["desc"], 22, (220, 220, 240), W // 2, 82)
    mxd = 2.2
    for k, (lab, v) in enumerate((("POWER", S["dmg"] / mxd), ("SPEED", 1 - (S["rate"] - 2) / 5 * .8))):
        y = 140 + k * 30; text(screen, lab, 18, (255, 255, 255), 130, y, "r"); rrect(screen, (60, 60, 80), (140, y - 8, 150, 16), border_radius=6); rrect(screen, S["color"], (140, y - 8, int(150 * v), 16), border_radius=6)
    text(screen, "EQUIPPED" if i == g["stand"] else "Drag to spin", 18, (255, 255, 120) if i == g["stand"] else (170, 170, 200), W // 2, 410)
    draw_ui()

def render_how():
    S = STANDS[g["stand"]]; menu_bg(S); rrect(screen, (20, 12, 40), (120, 70, 660, 330), border_radius=18); rrect(screen, S["color"], (120, 70, 660, 330), 4, border_radius=18)
    text(screen, "HOW TO PLAY", 44, S["color"], W // 2, 110)
    for k, ln in enumerate(("Drag the LEFT side to walk.", "Drag the RIGHT side to look around.", "Hold BARRAGE to punch (drag it to turn too).", "Tap LOCK to auto-face the dummy.", "Break the dummy to score!")):
        text(screen, ln, 24, (255, 255, 255), W // 2, 180 + k * 48)
    draw_ui()

# ---------- main loop ----------
if SHOT:
    U["mode"] = SHOT[0]; g["stand"] = U["sel"] = int(SHOT[1]) if len(SHOT) > 1 else 0
    for a_ in SHOT[2:]:
        if a_.startswith("yaw="): g["yaw"] = float(a_[4:])
        if a_ == "lock": g["lock"] = True
frame = 0
try:
    if True:
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT: save(); raise SystemExit
                elif e.type == pygame.KEYDOWN:
                    m = U["mode"]
                    if pygame.K_1 <= e.key <= pygame.K_8:
                        (U.__setitem__("sel", e.key - pygame.K_1) if m == "select" else g.__setitem__("stand", e.key - pygame.K_1))
                    elif e.key == pygame.K_r and m == "play": g = reset(g["stand"])
                    elif e.key in (pygame.K_ESCAPE, pygame.K_p):
                        if m == "play": setmode("pause")
                        elif m == "pause": setmode("play")
                        elif m in ("select", "how"): do("back")
                        elif m == "menu" and e.key == pygame.K_ESCAPE: save(); raise SystemExit
                    elif e.key == pygame.K_RETURN and m == "menu": do("play")
                elif e.type == FD: press(e.finger_id, e.x * W, e.y * H)
                elif e.type == FM: drag(e.finger_id, e.x * W, e.y * H)
                elif e.type == FU: release(e.finger_id)
                elif e.type == pygame.MOUSEBUTTONDOWN and not getattr(e, "touch", False): press("m", *e.pos)
                elif e.type == pygame.MOUSEMOTION and not getattr(e, "touch", False): drag("m", *e.pos)
                elif e.type == pygame.MOUSEBUTTONUP and not getattr(e, "touch", False): release("m")

            S = STANDS[g["stand"]]; m = U["mode"]
            if not any(t["role"] == "rot" for t in touches.values()): U["yaw"] += .02
            fire = False
            if m == "play":
                k = pygame.key.get_pressed()
                mx = (k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a]); mz = (k[pygame.K_UP] or k[pygame.K_w]) - (k[pygame.K_DOWN] or k[pygame.K_s]); fire = bool(k[pygame.K_SPACE]); g["yaw"] += (int(k[pygame.K_e]) - int(k[pygame.K_q])) * .04
                for t in touches.values():
                    if t["role"] == "fire": fire = True
                    elif t["role"] == "joy":
                        dx, dy = t["x"] - t["ox"], t["y"] - t["oy"]; d = math.hypot(dx, dy)
                        if d > 8: sc = min(d, 60) / 60; mx += dx / d * sc; mz -= dy / d * sc
                if SHOT: fire = True
                sim(S, fire, mx, mz); S = STANDS[g["stand"]]
            if m in ("play", "pause"):
                render_game(S, fire)
                if m == "pause":
                    ov = pygame.Surface((W, H), pygame.SRCALPHA); ov.fill((10, 5, 25, 170)); screen.blit(ov, (0, 0)); text(screen, "PAUSED", 56, S["color"], W // 2, 85)
                draw_ui()
            elif m == "menu": render_menu()
            elif m == "select": render_select()
            elif m == "how": render_how()
            pygame.display.flip(); clock.tick(60); frame += 1
            if SHOT and frame == 50: pygame.image.save(screen, f"/tmp/shot_{SHOT[0]}.png"); break

except SystemExit: raise
except Exception:
    import traceback
    tb = traceback.format_exc()
    if SHOT: print(tb); raise SystemExit
    try: open(os.path.join(os.path.dirname(SAVE), "crash_log.txt"), "w").write(tb)
    except Exception: pass
    small = pygame.font.Font(None, 22); lines = tb.strip().split("\n")[-9:]
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT: raise SystemExit
        screen.fill((30, 0, 0)); text(screen, "OOPS - screenshot this and send it to Claude", 30, (255, 220, 120), W // 2, 40)
        for k, ln in enumerate(lines): screen.blit(small.render(ln[:110], True, (255, 255, 255)), (20, 90 + k * 26))
        pygame.display.flip(); clock.tick(10)
