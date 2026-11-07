#!/usr/bin/env python3
"""Guts 2-kun: to'liq jonli 2D video (qahramon kesilmalari + procedural fonlar + effektlar)."""
import cv2, numpy as np, math, random, subprocess, sys, os, json, wave
from PIL import Image, ImageDraw, ImageFont

D2 = os.path.dirname(os.path.abspath(__file__))
CUT = f'{D2}/cut'
W, H, FPS = 1280, 720, 30
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
FM = next((p for p in ['/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf',
                       '/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf'] if os.path.exists(p)), FB)

# ------------------------------------------------------------------ ssenariy
SCENES = [
 dict(key='dawn', tag='2-KUN', sub='06:40', mode='stand', portrait='front',
      A="Men tirik qoldim. Lekin ikkinchi kun birinchisidan qiyinroq.",
      B="Hayajon tugadi. Endi haqiqiy omon qolish boshlanadi."),
 dict(key='kitchen', tag='1-QOIDA', sub='SUVNI HISOBLA', mode='stand',
      A="Suvni hisobla. Ichish uchun kuniga kamida uch litr kerak.",
      B="Yuvinish uchun suvni juda tejab ishlat."),
 dict(key='nofire', tag='2-QOIDA', sub="OLOV YOQMA", mode='stand',
      A="Olov va tutun uzoqdan ko'rinadi.",
      B="Ovqatni tutunsiz tayyorla. Konserva sovuq holda ham yeyiladi."),
 dict(key='radio', tag='3-QOIDA', sub='RADIONI TINGLA', mode='crouch', portrait='scared',
      A="Batareyali radioni juda past ovozda yoq.",
      B="Rasmiy xabarlar yagona ishonchli yo'l."),
 dict(key='firstaid', tag='4-QOIDA', sub="JAROHATNI TOZALA", mode='stand',
      A="Har bir tirnalishni sovun va toza suv bilan yuv.",
      B="Kichik jarohat ham kattaga aylanib ketishi mumkin."),
 dict(key='quiet', tag='5-QOIDA', sub="SHOVQINDAN QOCH", mode='crouch', portrait='scared',
      A="Shovqin eng katta xavf. Eshiklarni sekin yop.",
      B="Poyabzalingni yumshoq, tovushsiz tanla."),
 dict(key='map', tag='6-QOIDA', sub="YO'L REJASI", mode='stand',
      A="Xaritada ikkita chiqish yo'lini belgila.",
      B="Biri asosiy bo'lsin, biri zaxira."),
 dict(key='neighbors', tag='7-QOIDA', sub="JAMOA BO'L", mode='stand',
      A="Ishonchli qo'shni topsang, navbatma-navbat qorovul tur.",
      B="Yolg'iz odam tez charchaydi, jamoa esa bardosh beradi."),
 dict(key='run', tag='KUTILMAGAN', sub='19:42', mode='run', portrait='scared',
      A="Kechga yaqin pastdan baqiriq va qadam tovushlari eshitildi.",
      B="O'ylashga vaqt yo'q edi. Men yugurdim."),
 dict(key='roof', tag='2-KUN TUGADI', sub="OBUNA BO'LING", mode='back',
      A="Ikkinchi kun tugadi. Men hali tirikman.",
      B="Uchinchi kunda nima bo'lishini keyingi videoda ko'rasiz."),
]


def win(text):
    return len(text) / 10.0 + 0.7


def timeline():
    t = 0.0
    out = []
    for s in SCENES:
        a0 = 0.9
        a1 = a0 + win(s['A'])
        b0 = a1 + 0.4
        b1 = b0 + win(s['B'])
        dur = b1 + 1.0
        out.append(dict(s, start=t, dur=dur, cues=[(a0, a1, s['A']), (b0, b1, s['B'])]))
        t += dur
    return out, t


# ------------------------------------------------------------------ yordamchilar
def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def write_srt(path):
    tl, _ = timeline()
    n = 1; out = []
    for sc in tl:
        for a, b, t in sc['cues']:
            out.append(f"{n}\n{ts(sc['start'] + a)} --> {ts(sc['start'] + b)}\n{t}\n"); n += 1
    open(path, 'w', encoding='utf-8').write("\n".join(out))


def vgrad(top, bot, h=H, w=W):
    t = np.array(top, np.float32); b = np.array(bot, np.float32)
    k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return np.repeat((t * (1 - k) + b * k), w, axis=1).astype(np.uint8)


def glow(img, cx, cy, r, color, strength=1.0):
    yy, xx = np.ogrid[:img.shape[0], :img.shape[1]]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    img[:] = np.clip(img.astype(np.float32) + a[..., None] * np.array(color, np.float32), 0, 255).astype(np.uint8)


def rrect(img, x0, y0, x1, y1, r, color, thick=-1):
    r = int(min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    if thick == -1:
        cv2.rectangle(img, (x0 + r, y0), (x1 - r, y1), color, -1)
        cv2.rectangle(img, (x0, y0 + r), (x1, y1 - r), color, -1)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
            cv2.circle(img, (cx, cy), r, color, -1, cv2.LINE_AA)
    else:
        cv2.rectangle(img, (x0, y0), (x1, y1), color, thick, cv2.LINE_AA)


def over(dst, src_bgr, mask, dx=0, dy=0):
    """mask 0..1 float, src same size as mask; kichik bo'laklar uchun ROI."""
    h, w = mask.shape[:2]
    x0, y0 = max(dx, 0), max(dy, 0); x1, y1 = min(dx + w, dst.shape[1]), min(dy + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return
    m = mask[y0 - dy:y1 - dy, x0 - dx:x1 - dx, None]
    s = src_bgr[y0 - dy:y1 - dy, x0 - dx:x1 - dx].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (d * (1 - m) + s * m).astype(np.uint8)


def skyline(width, height, base, hmin, hmax, color, seed, wprob=0.25, ruin=True):
    rng = random.Random(seed)
    img = np.zeros((height, width, 3), np.uint8); mask = np.zeros((height, width), np.uint8)
    wins = []
    x = -20
    while x < width:
        bw = rng.randint(50, 130); bh = rng.randint(hmin, hmax)
        top = base - bh
        cv2.rectangle(img, (x, top), (x + bw, base), color, -1); cv2.rectangle(mask, (x, top), (x + bw, base), 255, -1)
        if ruin and rng.random() < 0.4:  # sinib tushgan tom
            pts = np.array([[x, top], [x + bw // 3, top - rng.randint(6, 22)], [x + bw // 2, top + rng.randint(4, 18)],
                            [x + bw * 3 // 4, top - rng.randint(0, 14)], [x + bw, top]], np.int32)
            cv2.fillPoly(img, [pts], color); cv2.fillPoly(mask, [pts], 255)
        if rng.random() < 0.3:
            ax = x + rng.randint(8, bw - 8)
            cv2.line(img, (ax, top), (ax, top - rng.randint(15, 40)), color, 2); cv2.line(mask, (ax, top), (ax, top - 30), 255, 2)
        for wy in range(top + 12, base - 8, 16):
            for wx in range(x + 8, x + bw - 8, 14):
                if rng.random() < wprob: wins.append((wx, wy, rng.random() * 6.28, rng.random()))
        x += bw + rng.randint(-8, 6)
    return img, mask, wins


def make_zombie(h=120, seed=0):
    rng = random.Random(seed)
    w = int(h * 0.9)
    img = np.zeros((h, w, 4), np.uint8)
    c = (28, 24, 36, 255)
    cx = w // 2
    # oyoqlar
    cv2.line(img, (cx - 6, int(h * .55)), (cx - 12 + rng.randint(-4, 4), h - 2), c, max(4, h // 14), cv2.LINE_AA)
    cv2.line(img, (cx + 6, int(h * .55)), (cx + 14 + rng.randint(-4, 4), h - 2), c, max(4, h // 14), cv2.LINE_AA)
    # tana
    pts = np.array([[cx - h // 9, int(h * .24)], [cx + h // 9, int(h * .24)], [cx + h // 12, int(h * .6)], [cx - h // 12, int(h * .6)]], np.int32)
    cv2.fillPoly(img, [pts], c, cv2.LINE_AA)
    # bosh (engashgan)
    cv2.circle(img, (cx + h // 14, int(h * .16)), h // 9, c, -1, cv2.LINE_AA)
    # qo'llar oldinga
    cv2.line(img, (cx, int(h * .3)), (cx + int(h * .42), int(h * .36)), c, max(3, h // 18), cv2.LINE_AA)
    cv2.line(img, (cx, int(h * .32)), (cx + int(h * .36), int(h * .46)), c, max(3, h // 18), cv2.LINE_AA)
    # ko'zlar (xira qizil)
    cv2.circle(img, (cx + h // 10, int(h * .15)), 2, (60, 60, 230, 255), -1)
    return img


def paste_rgba(dst, spr, x, y, alpha=1.0):
    h, w = spr.shape[:2]
    over(dst, spr[..., :3], spr[..., 3].astype(np.float32) / 255 * alpha, int(x), int(y))


# ------------------------------------------------------------------ qahramon spritelari
class Sprite:
    def __init__(self, name, height, hair_box=None):
        p = cv2.imread(f'{CUT}/{name}.png', -1)
        ys, xs = np.where(p[..., 3] > 20)
        p = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        self.o = p; self.off = (xs.min(), ys.min())
        self.scale = height / p.shape[0]
        self.img = cv2.resize(p, None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA)
        self.h, self.w = self.img.shape[:2]
        self.hair = None
        if hair_box:
            x0, y0, x1, y1 = [int(v * self.scale) for v in hair_box]
            x0 -= int(self.off[0] * self.scale); x1 -= int(self.off[0] * self.scale)
            y0 -= int(self.off[1] * self.scale); y1 -= int(self.off[1] * self.scale)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, self.w), min(y1, self.h)
            g = cv2.cvtColor(self.img[..., :3], cv2.COLOR_BGR2GRAY)
            hm = cv2.GaussianBlur((g[y0:y1, x0:x1] < 60).astype(np.float32), (0, 0), 2.0)
            self.hair = (x0, y0, x1, y1, np.clip(hm * 1.5, 0, 1))

    def frame(self, t, amp=2.0, speed=1.0):
        im = self.img.copy()
        if self.hair is not None:
            x0, y0, x1, y1, hm = self.hair
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            ramp = np.clip((y1 - yy) / max(y1 - y0, 1), 0, 1) ** 1.2
            dx = amp * ramp * hm * (0.7 * np.sin(2 * math.pi * 0.55 * speed * t + yy / 20 + xx / 30) + 0.3 * np.sin(2 * math.pi * 1.3 * speed * t + xx / 12))
            dy = 0.3 * amp * ramp * hm * np.sin(2 * math.pi * 0.7 * speed * t + xx / 25)
            im[y0:y1, x0:x1] = cv2.remap(im[y0:y1, x0:x1], (xx - x0 - dx).astype(np.float32), (yy - y0 - dy).astype(np.float32),
                                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return im


def place(frame, spr, x, y_feet, rot=0.0, sx=1.0, sy=1.0, tint=(1, 1, 1), alpha=1.0, flip=False):
    """spr: BGRA (float emas). Pastki o'rtadagi nuqta (x, y_feet) atrofida aylantiradi/siqadi."""
    h, w = spr.shape[:2]
    if flip: spr = spr[:, ::-1]
    cx, cy = w / 2, h
    M = cv2.getRotationMatrix2D((cx, cy), rot, 1.0)
    M[0, 0] *= sx; M[0, 1] *= sx; M[1, 0] *= sy; M[1, 1] *= sy
    M[0, 2] += x - cx; M[1, 2] += y_feet - cy
    corners = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float32) @ M.T
    bx0, by0 = int(max(corners[:, 0].min() - 2, 0)), int(max(corners[:, 1].min() - 2, 0))
    bx1, by1 = int(min(corners[:, 0].max() + 2, W)), int(min(corners[:, 1].max() + 2, H))
    if bx1 <= bx0 or by1 <= by0: return
    M2 = M.copy(); M2[0, 2] -= bx0; M2[1, 2] -= by0
    warped = cv2.warpAffine(np.ascontiguousarray(spr), M2, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    rgb = warped[..., :3].astype(np.float32) * np.array(tint, np.float32)
    over(frame, np.clip(rgb, 0, 255).astype(np.uint8), warped[..., 3].astype(np.float32) / 255 * alpha, bx0, by0)


EYES = {'front': [(122, 170, 33, 16), (201, 170, 31, 15)], 'scared': [(105, 152, 30, 22), (177, 152, 29, 21)]}
BLINK = [0.35, 0.8, 1.0, 1.0, 0.7, 0.3]


def blink_amt(k, lt):
    rng = random.Random(k * 31 + 5); t = rng.uniform(1.6, 2.6); fi = int(lt * FPS)
    while t < 40:
        s = int(t * FPS)
        if 0 <= fi - s < len(BLINK): return BLINK[fi - s]
        if rng.random() < .25 and 0 <= fi - s - 9 < len(BLINK): return BLINK[fi - s - 9]
        t += rng.uniform(2.4, 4.2)
    return 0.0


def head_frame(name, lt, k, blink=True):
    p = cv2.imread(f'{CUT}/head{name}.png', -1)
    spr = HEAD_CACHE.get(name)
    if spr is None:
        spr = Sprite(f'head{name}', 250, hair_box=(0, 0, p.shape[1], int(p.shape[0] * .55)))
        sc = spr.scale; spr.eyes = [(int((e[0] - spr.off[0]) * sc), int((e[1] - spr.off[1]) * sc), e[2] * sc, e[3] * sc) for e in EYES[name]]
        reg = spr.img[..., :3].reshape(-1, 3).astype(np.int32); g = reg.sum(1) // 3
        spr.skin = tuple(int(v) for v in np.median(reg[(g > 100) & (g < 190) & (spr.img[..., 3].reshape(-1) > 200)], 0))
        HEAD_CACHE[name] = spr
    im = spr.frame(lt, amp=2.4, speed=1.2)
    c = blink_amt(k, lt) if blink else 0
    if c > 0:
        for (ex, ey, w, h) in spr.eyes:
            rx, ry = int(w / 2 + 4), int(h / 2 + 4)
            lay = np.zeros((ry * 2 + 6, rx * 2 + 6), np.uint8)
            cv2.ellipse(lay, (rx + 3, ry + 3), (rx, ry), 0, 0, 360, 255, -1)
            edge = int(2 * ry * c) + 3
            lay[edge:] = 0
            m = cv2.GaussianBlur(lay, (0, 0), 1.6).astype(np.float32) / 255
            ly0, lx0 = int(ey - ry - 3), int(ex - rx - 3)
            if ly0 < 0 or lx0 < 0: continue
            reg = im[ly0:ly0 + lay.shape[0], lx0:lx0 + lay.shape[1]]
            if reg.shape[:2] != lay.shape: continue
            reg[..., :3] = (reg[..., :3] * (1 - m[..., None]) + np.array(spr.skin, np.float32) * m[..., None]).astype(np.uint8)
            lash = np.zeros_like(lay); cv2.ellipse(lash, (rx + 3, edge - 5), (max(rx - 3, 3), 5), 0, 5, 175, 255, 2, cv2.LINE_AA)
            lm = cv2.GaussianBlur(lash, (0, 0), .7).astype(np.float32)[..., None] / 255
            reg[..., :3] = (reg[..., :3] * (1 - lm * .85) + np.array((25, 18, 20), np.float32) * lm * .85).astype(np.uint8)
    return im


HEAD_CACHE = {}
SPR = {}


def sprites():
    if SPR: return SPR
    SPR['stand'] = Sprite('stand', 470, hair_box=(125, 8, 250, 135))
    SPR['crouch'] = Sprite('crouch', 360, hair_box=(160, 28, 270, 100))
    SPR['run'] = Sprite('run', 400, hair_box=(215, 5, 315, 75))
    SPR['back'] = Sprite('back', 560, hair_box=(70, 0, 190, 80))
    return SPR


# ------------------------------------------------------------------ fonlar
class Scene:
    """static: BGR fon; dyn(frame, lt): animatsiyalar (fon ustiga, qahramon ostida)."""
    pass


def room_base(top=(40, 32, 56), bot=(22, 18, 34), floor_y=585):
    img = vgrad(top, bot)
    fl = vgrad((46, 38, 52), (26, 22, 34), H - floor_y, W)
    img[floor_y:] = fl
    cv2.line(img, (0, floor_y), (W, floor_y), (70, 58, 80), 3)
    for x in range(-200, W + 200, 120):  # taxta chiziqlar
        cv2.line(img, (int(W / 2 + (x - W / 2) * 1.0), floor_y), (int(W / 2 + (x - W / 2) * 1.9), H), (34, 28, 42), 2)
    return img


def sky_dawn():
    img = vgrad((70, 40, 90), (110, 150, 255), 460, 640)  # tepada binafsha -> pastda to'q sariq (BGR)
    img = np.ascontiguousarray(img)
    glow(img, 380, 400, 380, (60, 150, 255), 0.9)
    return img


def window_view(x0, y0, x1, y1, sky_fn, seed=3):
    """oyna ichidagi manzara: osmon + 2 qatlam shahar + tutun. (static, wins) qaytaradi."""
    w, h = x1 - x0, y1 - y0
    sky = sky_fn(w, h)
    far, fm, fw = skyline(w + 40, h, h, int(h * .18), int(h * .4), (110, 74, 120), seed, 0.1)
    near, nm, nw = skyline(w + 40, h, h, int(h * .28), int(h * .55), (52, 34, 62), seed + 9, 0.3)
    over(sky, far, fm.astype(np.float32) / 255, 0, 0)
    over(sky, near, nm.astype(np.float32) / 255, 0, 0)
    return sky, nw


def dawn_sky(w, h):
    top = np.array((96, 52, 76), np.float32); bot = np.array((90, 160, 255), np.float32)
    k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None] ** 1.3
    img = np.repeat(top * (1 - k) + bot * k, w, axis=1).astype(np.uint8)
    img = np.ascontiguousarray(img)
    glow(img, int(w * .3), int(h * .88), int(w * .7), (60, 150, 255), 1.0)
    cv2.circle(img, (int(w * .3), int(h * .8)), 38, (170, 220, 255), -1, cv2.LINE_AA)
    return img


def night_sky(w, h):
    img = vgrad((30, 14, 18), (60, 30, 52), h, w)
    return np.ascontiguousarray(img)


def dusk_red(w, h):
    img = vgrad((52, 24, 70), (70, 80, 230), h, w)
    glow(img, int(w * .6), int(h * .85), int(w * .6), (40, 100, 255), .9)
    return np.ascontiguousarray(img)


def draw_window_frame(img, x0, y0, x1, y1, t=10, col=(18, 14, 24)):
    cv2.rectangle(img, (x0, y0), (x1, y1), col, t * 2)
    cv2.line(img, ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), col, t)
    cv2.line(img, (x0, (y0 + y1) // 2 - 40), (x1, (y0 + y1) // 2 - 40), col, t)


def icon_jug(img, x, y, h=110, fill=(255, 190, 90), level=.8):
    w = int(h * .6)
    rrect(img, x, y + int(h * .18), x + w, y + h, 14, (90, 70, 50))
    rrect(img, x + 3, y + int(h * .18) + 3, x + w - 3, y + h - 3, 12, (40, 28, 22))
    top = y + int(h * .18) + 6 + int((h * .8 - 12) * (1 - level))
    rrect(img, x + 6, top, x + w - 6, y + h - 6, 10, fill)
    cv2.rectangle(img, (x + w // 3, y), (x + w * 2 // 3, y + int(h * .2)), (200, 120, 40), -1)
    cv2.rectangle(img, (x + w // 3 - 3, y - 5), (x + w * 2 // 3 + 3, y + 5), (220, 140, 60), -1)
    cv2.line(img, (x + 12, y + int(h * .32)), (x + 12, y + h - 16), (255, 255, 255), 2, cv2.LINE_AA)


def icon_flame(img, cx, cy, s=1.0, col=(40, 120, 255)):
    pts = np.array([[cx, cy - 50 * s], [cx + 26 * s, cy - 8 * s], [cx + 18 * s, cy + 34 * s], [cx, cy + 46 * s],
                    [cx - 18 * s, cy + 34 * s], [cx - 26 * s, cy - 8 * s]], np.int32)
    cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
    cv2.circle(img, (cx, cy + 22), int(14 * s), (120, 220, 255), -1, cv2.LINE_AA)


def icon_radio(img, x, y, w=250, h=150):
    rrect(img, x, y, x + w, y + h, 18, (50, 60, 70))
    rrect(img, x + 6, y + 6, x + w - 6, y + h - 6, 14, (30, 38, 46))
    cv2.circle(img, (x + 70, y + h // 2), 48, (20, 24, 30), -1, cv2.LINE_AA)
    for r in (40, 28, 16): cv2.circle(img, (x + 70, y + h // 2), r, (60, 70, 80), 2, cv2.LINE_AA)
    cv2.circle(img, (x + w - 60, y + 46), 20, (80, 90, 100), -1, cv2.LINE_AA)
    cv2.line(img, (x + w - 60, y + 46), (x + w - 70, y + 34), (220, 220, 230), 3, cv2.LINE_AA)
    cv2.rectangle(img, (x + w - 110, y + h - 60), (x + w - 24, y + h - 36), (40, 120, 90), -1)
    cv2.line(img, (x + w - 30, y), (x + w + 40, y - 120), (150, 150, 160), 4, cv2.LINE_AA)


def icon_aid(img, x, y, s=170):
    rrect(img, x, y, x + s, y + int(s * .78), 16, (235, 235, 240))
    rrect(img, x, y, x + s, y + int(s * .78), 16, (200, 200, 205), 3)
    cx, cy = x + s // 2, y + int(s * .39)
    cv2.rectangle(img, (cx - 14, cy - 42), (cx + 14, cy + 42), (60, 50, 220), -1)
    cv2.rectangle(img, (cx - 42, cy - 14), (cx + 42, cy + 14), (60, 50, 220), -1)
    rrect(img, x + s // 2 - 30, y - 18, x + s // 2 + 30, y + 4, 8, (200, 200, 205))


def icon_soap(img, x, y):
    rrect(img, x, y, x + 100, y + 54, 20, (200, 170, 90)); rrect(img, x + 6, y + 6, x + 94, y + 48, 16, (230, 200, 120))
    for (bx, by, r) in ((x + 30, y - 14, 10), (x + 62, y - 26, 14), (x + 84, y - 8, 8)):
        cv2.circle(img, (bx, by), r, (255, 240, 220), 2, cv2.LINE_AA)


def icon_map(img, x, y, w=420, h=290):
    rrect(img, x, y, x + w, y + h, 10, (170, 205, 225)); rrect(img, x, y, x + w, y + h, 10, (110, 150, 175), 4)
    for gx in range(x + 60, x + w, 90): cv2.line(img, (gx, y + 6), (gx, y + h - 6), (150, 185, 205), 2)
    for gy in range(y + 60, y + h, 80): cv2.line(img, (x + 6, gy), (x + w - 6, gy), (150, 185, 205), 2)
    cv2.rectangle(img, (x + 150, y + 90), (x + 230, y + 160), (140, 175, 195), -1)   # bloklar
    cv2.rectangle(img, (x + 270, y + 170), (x + 360, y + 240), (140, 175, 195), -1)


def icon_pin(img, x, y, col, s=1.0):
    cv2.circle(img, (x, y - int(26 * s)), int(16 * s), col, -1, cv2.LINE_AA)
    pts = np.array([[x - 11 * s, y - 18 * s], [x + 11 * s, y - 18 * s], [x, y]], np.int32); cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
    cv2.circle(img, (x, y - int(26 * s)), int(6 * s), (255, 255, 255), -1, cv2.LINE_AA)


def icon_door(img, x, y, w=150, h=300, num='12', lit=False):
    cv2.rectangle(img, (x - 10, y - 10), (x + w + 10, y + h), (30, 24, 38), -1)
    rrect(img, x, y, x + w, y + h, 6, (60, 80, 110)); rrect(img, x + 14, y + 16, x + w - 14, y + h // 2 - 8, 4, (48, 66, 92))
    rrect(img, x + 14, y + h // 2 + 8, x + w - 14, y + h - 16, 4, (48, 66, 92))
    cv2.circle(img, (x + w - 22, y + h // 2), 7, (120, 180, 230), -1, cv2.LINE_AA)
    cv2.putText(img, num, (x + w // 2 - 22, y + 48), cv2.FONT_HERSHEY_DUPLEX, 1.0, (150, 190, 220), 2, cv2.LINE_AA)


def speech_bubble(img, x, y, w, h, col=(235, 235, 240)):
    rrect(img, x, y, x + w, y + h, 22, col)
    pts = np.array([[x + 30, y + h - 4], [x + 60, y + h - 4], [x + 24, y + h + 28]], np.int32); cv2.fillPoly(img, [pts], col, cv2.LINE_AA)


def mute_icon(img, cx, cy, s=1.0, col=(235, 235, 240)):
    pts = np.array([[cx - 40 * s, cy - 18 * s], [cx - 20 * s, cy - 18 * s], [cx + 10 * s, cy - 44 * s], [cx + 10 * s, cy + 44 * s], [cx - 20 * s, cy + 18 * s], [cx - 40 * s, cy + 18 * s]], np.int32)
    cv2.fillPoly(img, [pts], col, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), int(62 * s), (60, 50, 230), 7, cv2.LINE_AA)
    cv2.line(img, (cx - int(44 * s), cy + int(44 * s)), (cx + int(44 * s), cy - int(44 * s)), (60, 50, 230), 7, cv2.LINE_AA)


def build_scene(key):
    S = Scene(); S.zombies = []; S.stars = False; S.warm = (1, 1, 1)
    S.light = None
    if key == 'dawn':
        img = room_base()
        x0, y0, x1, y1 = 640, 60, 1240, 520
        view, wins = window_view(x0, y0, x1, y1, dawn_sky, seed=3)
        img[y0:y1, x0:x1] = view
        draw_window_frame(img, x0, y0, x1, y1)
        glow(img, 930, 560, 420, (40, 80, 150), .35)
        S.wins = [(x0 + a, y0 + b, p, q) for a, b, p, q in wins]; S.smoke = [(x0 + 170, y1 - 70), (x0 + 330, y1 - 90)]
        S.warm = (0.97, 0.98, 1.0)
        S.zombies = [(x0 + 300, y1 - 52, 36), (x0 + 380, y1 - 50, 30), (x0 + 520, y1 - 55, 34)]
    elif key == 'kitchen':
        img = room_base((36, 36, 50), (22, 22, 34))
        rrect(img, 560, 380, 1240, 600, 6, (44, 52, 72)); cv2.rectangle(img, (540, 360), (1260, 392), (90, 108, 140), -1)
        cv2.line(img, (900, 392), (900, 600), (30, 36, 52), 3)
        icon_jug(img, 620, 262, 130, level=.9); icon_jug(img, 760, 262, 130, level=.8); icon_jug(img, 900, 262, 130, level=.65)
        for i in range(4): rrect(img, 1060 + i * 38, 296, 1088 + i * 38, 362, 8, (255, 200, 120)); cv2.rectangle(img, (1064 + i * 38, 284), (1084 + i * 38, 298), (230, 150, 60), -1)
        rrect(img, 700, 90, 1180, 112, 4, (70, 80, 100))
        for i in range(5): cv2.rectangle(img, (720 + i * 90, 50), (770 + i * 90, 90), (60, 90, 140), -1); cv2.rectangle(img, (720 + i * 90, 66), (770 + i * 90, 74), (200, 210, 230), -1)
        S.tap = (1190, 150)
        glow(img, 900, 300, 380, (70, 60, 25), .4)
    elif key == 'nofire':
        img = room_base((26, 24, 40), (16, 14, 26))
        x0, y0, x1, y1 = 880, 70, 1230, 420
        v, wins = window_view(x0, y0, x1, y1, night_sky, seed=5)
        img[y0:y1, x0:x1] = v; draw_window_frame(img, x0, y0, x1, y1, 8)
        S.wins = [(x0 + a, y0 + b, p, q) for a, b, p, q in wins]
        rrect(img, 560, 470, 880, 500, 6, (60, 50, 70)); cv2.rectangle(img, (590, 500), (606, 600), (50, 42, 60), -1); cv2.rectangle(img, (834, 500), (850, 600), (50, 42, 60), -1)
        # konserva
        for i, cx in enumerate((640, 720, 800)):
            cv2.rectangle(img, (cx - 24, 420), (cx + 24, 470), (150, 160, 180), -1); cv2.rectangle(img, (cx - 24, 436), (cx + 24, 454), (50, 70, 200), -1)
            cv2.ellipse(img, (cx, 420), (24, 7), 0, 0, 360, (200, 205, 215), -1)
        S.nofire = (770, 250)
        S.zombies = [(x0 + 160, y1 - 40, 30), (x0 + 250, y1 - 38, 26)]
        S.warm = (0.9, 0.92, 1.0)
    elif key == 'radio':
        img = room_base((24, 22, 36), (14, 12, 24))
        rrect(img, 520, 420, 1160, 450, 6, (60, 52, 70)); cv2.rectangle(img, (550, 450), (566, 600), (48, 40, 58), -1); cv2.rectangle(img, (1110, 450), (1126, 600), (48, 40, 58), -1)
        icon_radio(img, 720, 280, 260, 140)
        glow(img, 850, 330, 320, (60, 90, 40), .5)
        S.radio = (720, 280, 260, 140)
        # chiroq nuri
        S.warm = (0.92, 0.95, 1.0)
    elif key == 'firstaid':
        img = room_base((38, 38, 52), (24, 24, 36))
        rrect(img, 560, 400, 1240, 440, 6, (96, 110, 140)); cv2.rectangle(img, (580, 440), (1220, 600), (52, 58, 78), -1)
        icon_aid(img, 640, 250, 190); icon_soap(img, 920, 388)
        # kranli lavabo
        rrect(img, 1040, 330, 1220, 440, 20, (170, 180, 200)); cv2.rectangle(img, (1120, 250), (1136, 330), (190, 195, 210), -1); cv2.rectangle(img, (1120, 244), (1190, 262), (190, 195, 210), -1)
        S.tap = (1186, 262); S.dropx = 1186
        glow(img, 800, 300, 360, (70, 60, 30), .35)
    elif key == 'quiet':
        img = room_base((28, 22, 40), (16, 12, 26))
        x0, y0, x1, y1 = 760, 70, 1230, 440
        v, wins = window_view(x0, y0, x1, y1, dusk_red, seed=8)
        img[y0:y1, x0:x1] = v; draw_window_frame(img, x0, y0, x1, y1)
        S.wins = [(x0 + a, y0 + b, p, q) for a, b, p, q in wins]
        S.zombies = [(x0 + 120, y1 - 60, 40), (x0 + 210, y1 - 56, 34), (x0 + 330, y1 - 60, 44), (x0 + 400, y1 - 54, 30)]
        S.mute = (560, 250)
        S.warm = (0.95, 0.9, 1.0)
    elif key == 'map':
        img = room_base((38, 34, 48), (24, 20, 34))
        rrect(img, 560, 440, 1240, 470, 6, (80, 70, 90)); cv2.rectangle(img, (590, 470), (606, 600), (56, 48, 66), -1); cv2.rectangle(img, (1190, 470), (1206, 600), (56, 48, 66), -1)
        icon_map(img, 640, 150, 500, 300)
        S.mapbox = (640, 150, 500, 300)
        glow(img, 880, 250, 380, (80, 70, 40), .45)
    elif key == 'neighbors':
        img = room_base((34, 32, 46), (20, 18, 32))
        icon_door(img, 640, 250, 150, 340, '12'); icon_door(img, 880, 250, 150, 340, '13'); icon_door(img, 1090, 250, 120, 340, '14')
        cv2.rectangle(img, (540, 160), (1250, 190), (50, 44, 62), -1)
        S.lampx = 900
        S.bubbles = True
    elif key == 'run':
        S.layers = []
        sky = dusk_red(W, 520); base = np.zeros((H, W, 3), np.uint8)
        base[:520] = sky; base[520:] = vgrad((40, 30, 50), (22, 18, 30), H - 520, W)
        glow(base, 880, 470, 520, (40, 100, 255), .8)
        cv2.circle(base, (880, 430), 70, (150, 210, 255), -1, cv2.LINE_AA)
        img = base
        for (col, hmin, hmax, seed, sp, wp) in (((110, 66, 110), 120, 230, 21, 25, .08), ((70, 44, 80), 170, 320, 22, 60, .15), ((40, 28, 52), 240, 400, 23, 130, .2)):
            im, m, wins = skyline(W * 3, H, 520, hmin, hmax, col, seed, wp)
            S.layers.append((im, m, wins, sp))
        S.zombies = [(90, 520, 70), (190, 520, 78), (300, 520, 66)]
    elif key == 'roof':
        img = np.zeros((H, W, 3), np.uint8); img[:] = vgrad((24, 10, 16), (62, 32, 56), H, W)
        glow(img, 980, 160, 260, (140, 130, 100), .5)
        cv2.circle(img, (980, 160), 54, (215, 225, 235), -1, cv2.LINE_AA)
        far, fm, fw = skyline(W + 40, 400, 400, 60, 160, (62, 40, 70), 31, .12)
        near, nm, nw = skyline(W + 40, 400, 400, 100, 230, (34, 22, 44), 32, .25)
        over(img, far, fm.astype(np.float32) / 255, 0, 240); over(img, near, nm.astype(np.float32) / 255, 0, 290)
        S.wins = [(a, b + 290, p, q) for a, b, p, q in nw]
        S.fires = [(260, 560), (620, 540), (1080, 570)]
        rng = random.Random(4); S.starlist = [(rng.randint(0, W), rng.randint(0, 220), rng.random() * 6.28) for _ in range(70)]
        # parapet (old plan)
        cv2.rectangle(img, (0, 610), (W, H), (22, 18, 30), -1); cv2.rectangle(img, (0, 600), (W, 618), (54, 46, 66), -1)
        S.parapet = True
    else:
        img = room_base()
    S.static = img
    return S


def additive(frame, layer, k=1.0):
    frame[:] = np.clip(frame.astype(np.float32) + layer * k, 0, 255).astype(np.uint8)


def dyn_scene(S, key, frame, lt, dur):
    t = lt
    # chiroqlangan derazalar (miltillash)
    for (x, y, ph, q) in getattr(S, 'wins', []):
        a = 0.55 + 0.45 * math.sin(t * (1.2 + q * 2) + ph)
        if q > .55:
            cv2.rectangle(frame, (x, y), (x + 5, y + 7), (int(120 * a), int(205 * a), int(255 * a)), -1)
    # tutun ustunlari
    for (sx, sy) in getattr(S, 'smoke', []):
        sm = np.zeros((H, W, 3), np.float32)
        for i in range(9):
            yy = sy - ((t * 18 + i * 22) % 200); xx = sx + 14 * math.sin(t * .6 + i) + i * 3
            cv2.circle(sm, (int(xx), int(yy)), int(10 + i * 3.2), (28, 22, 34), -1, cv2.LINE_AA)
        sm = cv2.GaussianBlur(sm, (0, 0), 9)
        m = np.clip(sm.max(2) / 28, 0, 1)[..., None] * 0.55
        frame[:] = (frame * (1 - m) + sm * m).astype(np.uint8)
    # zombi silhuetlari
    for i, (zx, zy, zh) in enumerate(getattr(S, 'zombies', [])):
        if key == 'run': continue
        z = ZOMB.setdefault(zh, make_zombie(zh, zh))
        sway = 4 * math.sin(t * 1.4 + i * 1.7); bob = 2 * abs(math.sin(t * 2.1 + i))
        paste_rgba(frame, z, zx - z.shape[1] // 2 + sway + t * 3 * (1 if i % 2 else -1) % 12, zy - zh - bob, .85)
    if key == 'kitchen':
        tx, ty = S.tap
        cv2.rectangle(frame, (tx - 8, 0), (tx + 8, ty + 10), (190, 195, 210), -1); cv2.rectangle(frame, (tx - 40, ty - 36), (tx + 8, ty - 22), (190, 195, 210), -1)
        ph = (t * 1.1) % 1.0
        cv2.circle(frame, (tx - 34, int(ty - 14 + ph * ph * 190)), 6, (255, 200, 110), -1, cv2.LINE_AA)
        lvl = .9 - 0.0
        # litr nishoni
        pulse = 1 + .06 * math.sin(t * 3)
        cv2.putText(frame, "3 L / KUN", (640, 232), cv2.FONT_HERSHEY_DUPLEX, 1.05 * pulse, (255, 220, 140), 2, cv2.LINE_AA)
    elif key == 'firstaid':
        tx, ty = S.tap
        for j in range(3):
            ph = (t * 1.4 + j * .33) % 1.0
            cv2.circle(frame, (tx - 34 + j % 2 * 3, int(ty + 10 + ph * ph * 90)), 5, (255, 200, 110), -1, cv2.LINE_AA)
        for j in range(5):
            ph = (t * .5 + j * .21) % 1.0
            cv2.circle(frame, (960 + int(30 * math.sin(j * 2 + t)), int(388 - ph * 90)), int(6 + 5 * (1 - ph)), (255, 240, 220), 2, cv2.LINE_AA)
        pulse = .5 + .5 * math.sin(t * 3)
        glow(frame, 735, 345, 130, (30, 30, int(60 + 60 * pulse)), .8)
    elif key == 'nofire':
        cx, cy = S.nofire
        a = .6 + .4 * math.sin(t * 4)
        icon_flame(frame, cx, cy, 1.5 + .05 * math.sin(t * 7), (40, int(110 + 40 * a), 255))
        cv2.circle(frame, (cx, cy), 115, (60, 50, 230), 12, cv2.LINE_AA)
        cv2.line(frame, (cx - 82, cy - 82), (cx + 82, cy + 82), (60, 50, 230), 12, cv2.LINE_AA)
        glow(frame, cx, cy, 200, (20, 30, 120), .5 * a)
    elif key == 'radio':
        x, y, w, h = S.radio
        for i in range(24):
            amp = (.25 + .75 * abs(math.sin(t * 5 + i * .7) * math.sin(t * 2.3 + i * .31))) * 70
            cv2.rectangle(frame, (700 + i * 12, 240 - int(amp)), (708 + i * 12, 240), (110, int(220), 130), -1)
        cv2.circle(frame, (x + 70, y + h // 2), 10, (120, 255, 150), -1, cv2.LINE_AA)
        cv2.putText(frame, "FM 98.4", (x + w - 108, y + h - 40), cv2.FONT_HERSHEY_SIMPLEX, .6, (150, 255, 190), 2, cv2.LINE_AA)
        for r in range(3):
            ph = (t * .8 + r / 3) % 1.0
            cv2.ellipse(frame, (x + w // 2, y + 20), (int(40 + ph * 160), int(20 + ph * 80)), 0, 200, 340, (150, 230, 150), 2, cv2.LINE_AA)
    elif key == 'quiet':
        mx, my = S.mute
        s = 1 + .06 * math.sin(t * 3)
        mute_icon(frame, mx, my, 1.3 * s)
        for r in range(3):
            ph = (t * .5 + r / 3) % 1.0
            cv2.circle(frame, (1000, 260), int(20 + ph * 220), (80, 70, int(255 * (1 - ph))), 2, cv2.LINE_AA)
    elif key == 'map':
        x, y, w, h = S.mapbox
        p = min(1, max(0, (t - 1.2) / 3.0)); p2 = min(1, max(0, (t - 3.2) / 3.0))
        a = [(x + 40, y + 250), (x + 40, y + 120), (x + 200, y + 120), (x + 200, y + 50), (x + 440, y + 50)]
        b = [(x + 40, y + 250), (x + 240, y + 250), (x + 240, y + 190), (x + 440, y + 190), (x + 440, y + 50)]
        def draw_route(pts, prog, col):
            tot = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)); acc = 0; need = tot * prog
            for i in range(len(pts) - 1):
                d = math.dist(pts[i], pts[i + 1])
                if acc + d <= need: cv2.line(frame, pts[i], pts[i + 1], col, 7, cv2.LINE_AA)
                elif need > acc:
                    f = (need - acc) / d; q = (int(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f), int(pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
                    cv2.line(frame, pts[i], q, col, 7, cv2.LINE_AA)
                acc += d
        draw_route(a, p, (80, 220, 90)); draw_route(b, p2, (50, 160, 255))
        icon_pin(frame, x + 40, y + 250, (255, 255, 255), .9)
        if p > .98: icon_pin(frame, x + 440, y + 50 - int(4 * abs(math.sin(t * 4))), (80, 220, 90), 1.1)
        cv2.putText(frame, "A", (x + 270, y + 38), cv2.FONT_HERSHEY_DUPLEX, 1, (60, 170, 60), 2, cv2.LINE_AA)
        cv2.putText(frame, "B", (x + 330, y + 216), cv2.FONT_HERSHEY_DUPLEX, 1, (40, 120, 220), 2, cv2.LINE_AA)
    elif key == 'neighbors':
        # 13-eshik ochilib, iliq yorug'lik
        op = min(1, max(0, (t - 1.0) / 1.5))
        pts = np.array([[880, 250], [880 + int(100 * op), 262], [880 + int(100 * op), 560], [880, 590]], np.int32)
        cv2.fillPoly(frame, [pts], (90, 190, 255), cv2.LINE_AA)
        glow(frame, 940, 420, 300, (60, 130, 220), op * .8)
        for i, (bx, by) in enumerate(((700, 150), (940, 120))):
            if t > 2.5 + i * 1.5:
                sc = min(1, (t - 2.5 - i * 1.5) * 3)
                cv2.ellipse(frame, (bx + 60, by + 25), (int(60 * sc), int(32 * sc)), 0, 0, 360, (235, 235, 240), -1, cv2.LINE_AA)
                for d in range(3): cv2.circle(frame, (bx + 36 + d * 24, by + 25), 5, (80, 70, 90), -1, cv2.LINE_AA)
    elif key == 'run':
        for i, (im, m, wins, sp) in enumerate(S.layers):
            off = int((t * sp * (1 + .6 * (t < 99))) % W)
            for rep in (0, 1):
                sx = -off + rep * W
                sl = (im[:, off:off + W], m[:, off:off + W]) if rep == 0 else None
            seg = im[:, off:off + W]; mm = m[:, off:off + W].astype(np.float32) / 255
            over(frame, seg, mm, 0, 0)
            for (x, y, ph, q) in wins:
                xx = x - off
                if 0 <= xx < W and q > .6: cv2.rectangle(frame, (xx, y), (xx + 5, y + 7), (90, int(170 * (.6 + .4 * math.sin(t * 3 + ph))), 255), -1)
        # yo'l
        cv2.rectangle(frame, (0, 598), (W, H), (30, 26, 40), -1); cv2.line(frame, (0, 598), (W, 598), (80, 66, 90), 3)
        for k in range(-1, 12):
            x = int(k * 180 - (t * 520) % 180); cv2.rectangle(frame, (x, 660), (x + 90, 668), (150, 140, 160), -1)
        # orqadagi zombilar (yaqinlashadi)
        for i, (zx, zy, zh) in enumerate(S.zombies):
            z = ZOMB.setdefault(zh, make_zombie(zh, zh + i))
            bx = zx + 14 * t + 4 * math.sin(t * 5 + i); by = 598 - zh + 3 * abs(math.sin(t * 6 + i))
            paste_rgba(frame, z, bx - z.shape[1] // 2, by, .95)
        # tezlik chiziqlari
        for k in range(10):
            yy = 120 + (k * 53) % 440; xx = int((W - (t * 900 + k * 211) % (W + 300)))
            cv2.line(frame, (xx, yy), (xx + 140, yy), (210, 190, 200), 2, cv2.LINE_AA)
    elif key == 'roof':
        for (x, y, ph) in S.starlist:
            a = .4 + .6 * abs(math.sin(t * 1.3 + ph)); cv2.circle(frame, (x, y), 1, (int(255 * a),) * 3, -1)
        for i, (fx, fy) in enumerate(S.fires):
            for j in range(6):
                ph = (t * .7 + j / 6 + i * .13) % 1
                cv2.circle(frame, (fx + int(8 * math.sin(t * 2 + j)), fy - int(ph * 70)), int(10 * (1 - ph) + 2), (40, int(120 + 80 * (1 - ph)), 255), -1, cv2.LINE_AA)
            glow(frame, fx, fy - 10, 90, (20, 70, 160), .5)


ZOMB = {}


def particles(frame, lt, k, fade, warm=False):
    rng = np.random.RandomState(k + 3)
    pts = np.c_[rng.rand(50) * W, rng.rand(50) * 560, rng.rand(50) * 2 + 1, rng.rand(50) * 6.28, rng.rand(50) * .5 + .4]
    layer = np.zeros((H, W), np.float32)
    for px, py, r, p0, a in pts:
        x = (px + 18 * math.sin(lt * .5 + p0) + lt * 6 * r) % W; y = (py - lt * 9 * r) % 560
        cv2.circle(layer, (int(x), int(y)), int(r), a * (.45 + .3 * math.sin(lt * 1.5 + p0)), -1, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 1.2) * 110 * fade
    tint = np.array((130, 175, 255) if warm else (200, 215, 255), np.float32) / 255
    frame[:] = np.clip(frame.astype(np.float32) + layer[..., None] * tint, 0, 255).astype(np.uint8)


VG = None


def finish(frame, lt, k, fade, grain=True):
    global VG
    if VG is None:
        X, Y = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
        VG = np.clip(1 - .28 * (X ** 2 * .7 + Y ** 2), .75, 1).astype(np.float32)[..., None]
    f = frame.astype(np.float32)
    lum = f.max(2)
    br = np.clip((lum - 190) / 65., 0, 1)
    bloom = cv2.GaussianBlur(f * br[..., None], (0, 0), 16)
    f += bloom * .5 * (1 + .08 * math.sin(lt * 5))
    f *= VG
    if grain:
        g = cv2.resize(np.random.normal(0, 3, (H // 2, W // 2)).astype(np.float32), (W, H)); f += g[..., None]
    frame[:] = np.clip(f, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ UI (sarlavha + subtitr)
def text_png(text, font_path, size, color=(245, 245, 245), stroke=0):
    f = ImageFont.truetype(font_path, size)
    im = Image.new('RGBA', (1, 1)); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    im = Image.new('RGBA', (b[2] - b[0] + 6, b[3] - b[1] + 12), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((3 - b[0], 3 - b[1]), text, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return np.array(im)


def tag_overlay(tag, sub):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    f1 = ImageFont.truetype(FB, 46); f2 = ImageFont.truetype(FB, 22)
    w1 = d.textlength(tag, font=f1); w2 = d.textlength(sub, font=f2); bw = int(max(w1, w2) + 52)
    d.rounded_rectangle((26, 22, 26 + bw, 108), 16, fill=(8, 8, 14, 215)); d.rectangle((26, 22, 34, 108), fill=(255, 150, 40, 255))
    d.text((52, 28), tag, font=f1, fill=(245, 245, 245, 255)); d.text((52, 78), sub, font=f2, fill=(255, 160, 50, 255))
    return np.array(img)


def sub_overlay(text):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FM, 30)
    words = text.split(); lines = []; cur = ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if d.textlength(t, font=f) > 1020 and cur: lines.append(cur); cur = wd
        else: cur = t
    lines.append(cur)
    lh = 42; bh = len(lines) * lh + 26; y0 = H - 24 - bh
    bw = int(max(d.textlength(l, font=f) for l in lines) + 70)
    d.rounded_rectangle(((W - bw) // 2, y0, (W + bw) // 2, y0 + bh), 20, fill=(0, 0, 0, 175))
    for i, l in enumerate(lines):
        d.text((W // 2, y0 + 13 + i * lh + lh // 2), l, font=f, fill=(245, 245, 245, 255), anchor='mm')
    return np.array(img)


def blend_rgba(frame, ov, alpha=1.0):
    a = ov[..., 3:4].astype(np.float32) / 255 * alpha
    frame[:] = (frame.astype(np.float32) * (1 - a) + ov[..., [2, 1, 0]].astype(np.float32) * a).astype(np.uint8)


def portrait(frame, name, lt, k, t0, t1, pos):
    if not (t0 - .01 <= lt <= t1 + .3): return
    pop = min(1, (lt - t0) / .35); pop = 1 - (1 - pop) ** 3 * (1 + 2 * (1 - pop))  # sakrab chiqish
    out = max(0, min(1, (t1 + .3 - lt) / .3)); s = max(0.01, pop) * out + (0 if out else 0)
    spr = head_frame(name, lt, k)
    card = 250
    px, py = pos
    layer = np.zeros((card, card, 3), np.uint8); layer[:] = vgrad((34, 26, 46), (18, 14, 28), card, card)
    glow(layer, card // 2, card // 2, 170, (30, 70, 140), .6)
    ox = (card - spr.shape[1]) // 2; oy = card - spr.shape[0]
    over(layer, spr[..., :3], spr[..., 3].astype(np.float32) / 255, ox, oy)
    mask = np.zeros((card, card), np.uint8); rrect(mask, 0, 0, card - 1, card - 1, 28, 255)
    ring = np.zeros_like(layer); rrect(ring, 1, 1, card - 2, card - 2, 28, (40, 150, 255), 4)
    layer = np.where(ring > 0, ring, layer)
    sc = max(.05, min(1.12, s))
    big = cv2.resize(layer, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA); mk = cv2.resize(mask, None, fx=sc, fy=sc)
    over(frame, big, mk.astype(np.float32) / 255, int(px + (card - big.shape[1]) / 2), int(py + (card - big.shape[0]) / 2))


# ------------------------------------------------------------------ sahnani chizish
def render_scene(idx, sc, writer, total_dur, stop=None):
    S = build_scene(sc['key']); sp = sprites(); key = sc['key']; mode = sc['mode']
    nfr = int(sc['dur'] * FPS)
    cue_ov = [(a, b, sub_overlay(t)) for a, b, t in sc['cues']]
    tag = tag_overlay(sc['tag'], sc['sub'])
    for fi in range(nfr):
        lt = fi / FPS
        fade = min(1.0, lt / .45, (sc['dur'] - lt) / .45)
        frame = S.static.copy()
        dyn_scene(S, key, frame, lt, sc['dur'])
        # qahramon
        tint = S.warm
        if mode == 'stand':
            enter = min(1, lt / 1.2); ex = 1 - (1 - enter) ** 3
            x = -120 + (300 + 120) * ex; walking = enter < 1
            bob = (7 * abs(math.sin(lt * 9)) if walking else 0)
            br = 1 + .006 * math.sin(lt * 2.0)
            rot = (1.4 * math.sin(lt * 9) if walking else .5 * math.sin(lt * .8))
            im = sp['stand'].frame(lt, amp=2.0)
            place(frame, im, x, 596 - bob, rot, 1, br, tint)
            cv2.ellipse(frame, (int(x), 600), (80, 10), 0, 0, 360, (10, 8, 16), -1, cv2.LINE_AA)
        elif mode == 'crouch':
            enter = min(1, lt / 1.0); ex = 1 - (1 - enter) ** 3
            x = -150 + (340 + 150) * ex + 10 * math.sin(lt * .6)
            br = 1 + .012 * math.sin(lt * 2.4)
            im = sp['crouch'].frame(lt, amp=2.4)
            place(frame, im, x, 596, .4 * math.sin(lt * 1.1), 1, br, tint)
        elif mode == 'run':
            bob = 10 * abs(math.sin(lt * 8.5)); sq = 1 + .035 * math.sin(lt * 17)
            im = sp['run'].frame(lt, amp=3.2, speed=2.0)
            place(frame, im, 470, 600 - bob, 1.2 * math.sin(lt * 8.5), 1 / sq, sq, tint)
            cv2.ellipse(frame, (470, 604), (110, 9), 0, 0, 360, (10, 8, 16), -1, cv2.LINE_AA)
            for j in range(4):  # chang
                ph = (lt * 3 + j * .25) % 1
                cv2.circle(frame, (int(330 - ph * 120), int(596 - ph * 14)), int(8 + ph * 16), (int(70 - 30 * ph),) * 3, -1, cv2.LINE_AA)
        elif mode == 'back':
            im = sp['back'].frame(lt, amp=2.0)
            place(frame, im, 330, 672 + 8 * math.sin(lt * 1.0) * 0, .4 * math.sin(lt * .7), 1, 1 + .008 * math.sin(lt * 1.8), (.8, .82, .95))
            cv2.rectangle(frame, (0, 610), (W, H), (22, 18, 30), -1); cv2.rectangle(frame, (0, 600), (W, 618), (54, 46, 66), -1)
        if sc.get('portrait'):
            (a0, a1, _), (b0, b1, _) = sc['cues']
            portrait(frame, sc['portrait'], lt, idx, b0, b1, (1000, 100) if key not in ('kitchen',) else (1000, 90))
        # kamera yaqinlashishi
        z = 1.0 + .035 * (lt / sc['dur'])
        if z > 1.0001:
            M = np.array([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H * .55]], np.float32)
            frame = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        particles(frame, lt, idx, fade, warm=key in ('dawn', 'run'))
        finish(frame, lt, idx, fade)
        # UI
        blend_rgba(frame, tag, min(1, lt / .4) * fade if lt < 4.0 else max(0, 1 - (lt - 4.0) / .5) * fade)
        for a, b, ov in cue_ov:
            if a - .05 <= lt <= b + .2:
                al = min(1, (lt - a + .05) / .25, (b + .2 - lt) / .25)
                blend_rgba(frame, ov, max(0, al) * fade)
        frame = (frame.astype(np.float32) * fade).astype(np.uint8)
        writer.stdin.write(frame.tobytes())
        if stop is not None and fi >= stop: return


def run_scene(i, out):
    tl, _ = timeline(); sc = tl[i]
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    random.seed(i); np.random.seed(i)
    render_scene(i, sc, ff, sc['dur'])
    ff.stdin.close(); ff.wait()


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'srt':
        write_srt(sys.argv[2]); print(timeline()[1])
    elif cmd == 'scene':
        os.makedirs(f'{D2}/chunks', exist_ok=True)
        for a in sys.argv[2].split(','):
            i = int(a); run_scene(i, f'{D2}/chunks/s{i:02d}.mp4'); print('done', i, flush=True)
    elif cmd == 'still':   # sinov: bitta sahnaning bitta kadri
        i = int(sys.argv[2]); lt = float(sys.argv[3])
        tl, _ = timeline()
        class Cap:
            class stdin:
                frames = []
                @staticmethod
                def write(b): Cap.stdin.frames.append(b)
        sc = dict(tl[i])
        render_scene(i, sc, Cap, sc['dur'], stop=int(lt * FPS))
        fr = np.frombuffer(Cap.stdin.frames[-1], np.uint8).reshape(H, W, 3)
        cv2.imwrite(f'{D2}/still_{i}.jpg', fr)
