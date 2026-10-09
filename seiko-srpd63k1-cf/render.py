import sys, subprocess, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

SRC, OUT, D = sys.argv[1], sys.argv[2], sys.argv[3]
F = D + '/fonts/'
W, H, FPS = 1080, 1920, 30
DUR = 24.0
N = int(DUR * FPS)

# ---------- source ----------
shot = Image.open(SRC).convert('RGB')
photo = shot.crop((0, 140, 720, 858))            # 720x718 product photo
S = 3                                             # supersample factor
src = photo.resize((720 * S, 718 * S), Image.LANCZOS)
src = src.filter(ImageFilter.UnsharpMask(radius=3, percent=90, threshold=2))
src = ImageEnhance.Contrast(src).enhance(1.08)
src = ImageEnhance.Color(src).enhance(1.12)

def crop_view(cx, cy, w, out=(W, H)):
    """Sub-pixel 9:16 crop centred at photo coords (cx,cy), width w (photo px)."""
    h = w * out[1] / out[0]
    sx = w * S / out[0]
    x0, y0 = (cx - w / 2) * S, (cy - h / 2) * S
    return src.transform(out, Image.AFFINE, (sx, 0, x0, 0, sx, y0), Image.BICUBIC)

# blurred backdrop for the hero/end shots
bg_base = photo.resize((W, int(W * 718 / 720)), Image.LANCZOS)
bg_base = bg_base.resize((int(H * 720 / 718), H), Image.LANCZOS).crop((0, 0, W, H))
bg_base = bg_base.filter(ImageFilter.GaussianBlur(40))
bg_base = ImageEnhance.Brightness(bg_base).enhance(0.35)

# vignette + bottom gradient masks
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG = np.clip(1.0 - 0.75 * np.clip(r - 0.45, 0, 1) ** 1.4, 0, 1)[..., None]
GRAD = np.clip((yy - H * 0.55) / (H * 0.18), 0, 1)[..., None] ** 1.2

# ---------- fonts / text ----------
_fc = {}
def font(kind, size):
    k = (kind, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(F + kind + '.ttf', size)
    return _fc[k]

def is_hangul(c):
    return 0xAC00 <= ord(c) <= 0xD7A3 or 0x3130 <= ord(c) <= 0x318F

def text_img(text, size, weight=700, color=(255, 255, 255), spacing=0, serif=False):
    """Render mixed Hangul/Latin text to an RGBA image."""
    kor = font(f'korean{weight}', size)
    lat = font(('pf700' if weight >= 700 else 'pf400') if serif else f'latin{weight}', size)
    runs, x = [], 0
    for ch in text:
        f = kor if is_hangul(ch) else lat
        adv = f.getlength(ch)
        runs.append((ch, f, x))
        x += adv + spacing
    width = int(x - spacing) + 8
    asc = max(kor.getmetrics()[0], lat.getmetrics()[0])
    hgt = int(size * 1.45)
    im = Image.new('RGBA', (max(width, 1), hgt), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for ch, f, x in runs:
        d.text((x + 2, asc - f.getmetrics()[0] + 2), ch, font=f, fill=color + (255,))
    return im

def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)

def ease_out(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3

_tc = {}
def put_text(frame, spec, t_local, t_in, t_out, y, x='center', dy=40, shadow=True):
    """Fade/slide a cached text image onto frame."""
    key = spec
    if key not in _tc:
        txt, size, weight, color, spacing, serif = spec
        _tc[key] = text_img(txt, size, weight, color, spacing, serif)
    im = _tc[key]
    a = ease_out((t_local - t_in) / 0.6) * (1 - ease((t_local - t_out) / 0.4))
    if a <= 0:
        return
    off = (1 - ease_out((t_local - t_in) / 0.7)) * dy
    px = (W - im.width) // 2 if x == 'center' else x
    py = int(y + off)
    alpha = im.split()[3].point(lambda v: int(v * a))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        sh.putalpha(alpha.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.8)))
        frame.paste(sh, (px + 3, py + 4), sh)
    layer = im.copy()
    layer.putalpha(alpha)
    frame.paste(layer, (px, py), layer)

GOLD = (222, 196, 140)
GREEN = (120, 196, 150)
WHITE = (255, 255, 255)
GREY = (205, 210, 205)

def T(txt, size, weight=700, color=WHITE, spacing=0, serif=False):
    return (txt, size, weight, color, spacing, serif)

def line(frame, t_local, t_in, y, length=220, color=GOLD):
    p = ease_out((t_local - t_in) / 0.8)
    if p <= 0:
        return
    d = ImageDraw.Draw(frame)
    L = int(length * p)
    d.rectangle((W // 2 - L // 2, y, W // 2 + L // 2, y + 3), fill=color)

def darken(img, grad):
    return Image.fromarray(np.clip(np.asarray(img, dtype=np.float32) * (1 - GRAD * grad), 0, 255).astype(np.uint8))

def finish(frame_np, grad=0.0):
    f = frame_np * VIG
    if grad:
        f = f * (1 - GRAD * grad)
    return f

# ---------- shots ----------
lerp = lambda a, b, p: a + (b - a) * p

def shot_intro(t):            # 0 - 3.4 s : black, tagline
    fr = Image.new('RGB', (W, H), (4, 8, 6))
    # faint green glow pulse
    g = 0.5 + 0.5 * math.sin(t * 2.2)
    glow = Image.new('RGB', (W, H), (10, 40 + int(14 * g), 26))
    m = Image.fromarray((np.clip(1 - r, 0, 1) ** 2 * 255).astype('uint8'))
    fr = Image.composite(glow, fr, m)
    put_text(fr, T('시간의 깊이를', 92, 300, GREY), t, 0.3, 9, 760)
    put_text(fr, T('손목 위에 새기다', 104, 900, WHITE), t, 1.0, 9, 900)
    line(fr, t, 1.6, 1080, 260)
    put_text(fr, T('SEIKO', 46, 700, GOLD, 18, True), t, 1.9, 9, 1120, dy=20)
    return finish(np.asarray(fr, dtype=np.float32))

def shot_hero(t):             # full watch, slow push-in
    p = t / 4.2
    fr = bg_base.copy()
    size = int(lerp(1000, 1100, ease(p)))
    sq = src.resize((size, int(size * 718 / 720)), Image.BICUBIC)
    fr.paste(sq, ((W - size) // 2, int(H * 0.40 - sq.height / 2)))
    fr = darken(fr, 0.6)
    put_text(fr, T('SEIKO 5 SPORTS', 84, 700, WHITE, 6, True), t, 0.4, 9, 1330)
    line(fr, t, 0.9, 1465, 200)
    put_text(fr, T('그린 다이버 오토매틱', 60, 700, GREEN), t, 1.1, 9, 1500)
    put_text(fr, T('SRPD63K1', 46, 300, GREY, 10), t, 1.5, 9, 1600)
    return finish(np.asarray(fr, dtype=np.float32))

def closeup(t, dur, a, b, lines):
    p = ease(t / dur)
    cx, cy, w = (lerp(a[i], b[i], p) for i in range(3))
    fr = darken(crop_view(cx, cy, w), 0.92)
    y = 1440
    for i, spec in enumerate(lines):
        if spec == 'LINE':
            line(fr, t, 0.5 + 0.25 * i, y + 10, 160)
            y += 50
            continue
        put_text(fr, spec, t, 0.35 + 0.25 * i, 9, y)
        y += int(spec[1] * 1.45)
    return finish(np.asarray(fr, dtype=np.float32))

def shot_dial(t):
    return closeup(t, 3.6, (372, 345, 300), (378, 352, 235), [
        T('MOVEMENT', 38, 700, GOLD, 12), T('4R36 오토매틱 무브먼트', 66, 900), 'LINE',
        T('24석 · 21,600 vph · 파워리저브 약 41시간', 40, 300, GREY)])

def shot_bezel(t):
    return closeup(t, 3.4, (450, 360, 250), (470, 330, 215), [
        T('BEZEL', 38, 700, GOLD, 12), T('강렬한 그린 회전 베젤', 66, 900), 'LINE',
        T('다이버 감성을 그대로 담은 스포츠 디자인', 40, 300, GREY)])

def shot_daydate(t):
    return closeup(t, 3.2, (440, 330, 190), (452, 326, 150), [
        T('DAY-DATE', 38, 700, GOLD, 12), T('요일 · 날짜 동시 표시', 66, 900), 'LINE',
        T('비즈니스와 일상을 아우르는 실용성', 40, 300, GREY)])

def shot_bracelet(t):
    return closeup(t, 3.4, (330, 160, 260), (360, 520, 260), [
        T('BUILD', 38, 700, GOLD, 12), T('10기압 방수 · 스테인리스', 66, 900), 'LINE',
        T('견고한 메탈 브레이슬릿, 매일 차는 시계', 40, 300, GREY)])

def shot_end(t):
    fr = bg_base.copy()
    p = ease_out(t / 1.2)
    size = int(lerp(820, 760, p))
    sq = src.resize((size, int(size * 718 / 720)), Image.BICUBIC)
    m = Image.new('L', sq.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, sq.width, sq.height), 36, fill=255)
    fr.paste(sq, ((W - size) // 2, 300), m)
    put_text(fr, T('SEIKO 5 SPORTS', 80, 700, WHITE, 6, True), t, 0.3, 99, 1150)
    put_text(fr, T('SRPD63K1  ·  GREEN DIVER', 40, 300, GOLD, 6), t, 0.6, 99, 1275)
    line(fr, t, 0.9, 1360, 300)
    put_text(fr, T('당신의 시간을 바꿀 단 하나의 선택', 50, 700, WHITE), t, 1.1, 99, 1410)
    # CTA pill
    a = ease_out((t - 1.7) / 0.6)
    if a > 0:
        pulse = 1 + 0.03 * math.sin((t - 1.7) * 5) if t > 2.4 else 1
        pw, ph = int(560 * pulse), int(120 * pulse)
        pill = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
        ImageDraw.Draw(pill).rounded_rectangle((0, 0, pw - 1, ph - 1), ph // 2, fill=(46, 120, 78, int(255 * a)))
        fr.paste(pill, ((W - pw) // 2, 1580 - (ph - 120) // 2), pill)
        put_text(fr, T('지금 바로 만나보세요', 52, 900, WHITE), t, 1.7, 99, 1597, dy=0, shadow=False)
    return finish(np.asarray(fr, dtype=np.float32))

SHOTS = [  # (start, dur, fn)
    (0.0, 3.4, shot_intro),
    (3.0, 4.2, shot_hero),
    (6.8, 3.6, shot_dial),
    (10.0, 3.4, shot_bezel),
    (13.0, 3.2, shot_daydate),
    (15.8, 3.4, shot_bracelet),
    (18.8, 5.2, shot_end),
]
XF = 0.4  # crossfade

ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                       '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', D + '/music.wav',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT],
                      stdin=subprocess.PIPE)
for n in range(N):
    t = n / FPS
    acc, wsum = None, 0
    for st, du, fn in SHOTS:
        if st <= t < st + du:
            wgt = min(1, (t - st) / XF) if st > 0 else 1
            img = fn(t - st)
            acc = img * wgt if acc is None else acc * (1 - wgt) + img * wgt
    # fade out to black in last 0.6 s
    acc = acc * min(1, (DUR - t) / 0.6)
    ff.stdin.write(np.clip(acc, 0, 255).astype(np.uint8).tobytes())
    if n % 60 == 0:
        print(f'{n}/{N}', flush=True)
ff.stdin.close()
ff.wait()
print('done', ff.returncode)
