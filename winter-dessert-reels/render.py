"""겨울 시즌 디저트 3종 소개 15초 세로 영상(1080x1920, 30fps) 렌더러.

사용법:  python3 render.py [출력.mp4]
  - public/ 의 사진 3장과 menu.json 의 메뉴명을 읽는다.
  - 타임라인: 사진1 0.0–4.6s / 사진2 4.2–8.8s / 사진3 8.4–15.0s (교차 0.4s)
              메뉴명: 각 사진 등장 0.35s 후 아래→위로 0.7s 상승 + 페이드인
              CTA   : 13.0–15.0s (마지막 2초) "지금 프로필 링크에서 예약하세요"
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, 'winter_desserts_15s.mp4')
W, H, FPS, DUR = 1080, 1920, 30, 15.0
N = int(DUR * FPS)
CTA_START = DUR - 2.0
XF = 0.4                                          # 사진 간 교차 시간(s)
WIN = [(0.0, 4.6), (4.2, 8.8), (8.4, DUR)]        # 사진 노출 구간

cfg = json.load(open(os.path.join(D, 'menu.json'), encoding='utf-8'))
items = cfg['items']
assert len(items) == 3, 'menu.json 에 메뉴 3개가 필요합니다'

def F(name, size):
    return ImageFont.truetype(os.path.join(D, 'fonts', name), size)

def ease_out(t):  return 1 - (1 - t) ** 3
def ease_io(t):   return t * t * (3 - 2 * t)
def clamp(x):     return max(0.0, min(1.0, x))

# ---------- 사진: 9:16 cover-fit, 켄 번스용 여유 10% ----------
ZOOM = 1.10
def load_photo(path):
    im = Image.open(path).convert('RGB')
    s = max(W * ZOOM / im.width, H * ZOOM / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - W * ZOOM) / 2, (im.height - H * ZOOM) / 2
    im = im.crop((round(l), round(t), round(l + W * ZOOM), round(t + H * ZOOM)))
    return ImageEnhance.Color(im).enhance(1.06)

photos = [load_photo(os.path.join(D, 'public', it['image'])) for it in items]

def ken_burns(img, p, idx):
    """p∈[0,1] 동안 1.0→1.10 확대(홀수 컷은 반대로 축소)하며 화면 크기로 잘라냄."""
    z = 1.0 + 0.10 * (p if idx % 2 == 0 else 1 - p)
    w, h = W * ZOOM / z, H * ZOOM / z
    cx, cy = W * ZOOM / 2, H * ZOOM / 2
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return img.resize((W, H), Image.BICUBIC, box=box)

# ---------- 고정 오버레이 ----------
yy = np.linspace(0, 1, H)[:, None]
shade = np.clip((yy - 0.52) / 0.40, 0, 1) ** 1.3 * 0.78          # 하단 그라데이션
shade = np.maximum(shade, np.clip((0.10 - yy) / 0.10, 0, 1) * 0.35)  # 상단 살짝
SHADE = Image.fromarray(np.repeat((shade * 255).astype(np.uint8), W, 1), 'L')
BLACK = Image.new('RGB', (W, H), (0, 0, 0))

def text_layer(lines):
    """lines: [(text, font, fill, tracking, y_center)] → RGBA 레이어(W x 높이)."""
    hgt = max(y for *_, y in lines) + 120
    lay = Image.new('RGBA', (W, hgt), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for text, font, fill, track, yc in lines:
        widths = [font.getlength(c) for c in text]
        total = sum(widths) + track * (len(text) - 1)
        x = (W - total) / 2
        for c, cw in zip(text, widths):
            d.text((x, yc), c, font=font, fill=fill, anchor='lm')
            x += cw + track
    return lay

def fit_font(name, size, text, max_w, track=0):
    f = F(name, size)
    while sum(f.getlength(c) for c in text) + track * (len(text) - 1) > max_w:
        size -= 2
        f = F(name, size)
    return f

# 메뉴명 레이어(사진별)
name_layers = []
for i, it in enumerate(items):
    f_name = fit_font('NanumMyeongjoBold.ttf', 104, it['name'], 940)
    lay = text_layer([
        (f'{cfg["season_label"]}  0{i + 1} / 03', F('NanumSquareB.ttf', 30), (255, 226, 190, 255), 6, 40),
        (it['name'], f_name, (255, 255, 255, 255), 2, 150),
        (it.get('sub', ''), F('NanumSquareR.ttf', 36), (235, 235, 235, 230), 3, 250),
    ])
    d = ImageDraw.Draw(lay)
    d.line((W / 2 - 36, 85, W / 2 + 36, 85), fill=(255, 226, 190, 220), width=3)
    sh = lay.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda a: a * 0.55)
    shadow = Image.new('RGBA', lay.size, (0, 0, 0, 0)); shadow.putalpha(sh)
    name_layers.append(Image.alpha_composite(shadow, lay))
NAME_Y = 1440                                   # 레이어 상단 최종 위치
RISE = 160                                       # 상승 거리(px)

# CTA 레이어
cta = cfg['cta']
f_cta = fit_font('NanumSquareB.ttf', 76, cta, 960, 1)
CTA_LAYER = text_layer([
    (cfg['season_label'], F('NanumSquareB.ttf', 32), (255, 226, 190, 255), 10, 40),
    (cta, f_cta, (255, 255, 255, 255), 1, 150),
])
cta_w = sum(f_cta.getlength(c) for c in cta) + (len(cta) - 1)

# CTA 배경: 마지막 사진의 13초 시점 프레임을 흐리고 어둡게
p3_at = (CTA_START - WIN[2][0]) / (WIN[2][1] - WIN[2][0])
cta_bg_src = ken_burns(photos[2], p3_at, 2)
CTA_BG = ImageEnhance.Brightness(cta_bg_src.filter(ImageFilter.GaussianBlur(28))).enhance(0.45)

def paste_alpha(base, layer, xy, alpha):
    if alpha <= 0: return
    if alpha < 1:
        a = layer.split()[3].point(lambda v: v * alpha)
        layer = layer.copy(); layer.putalpha(a)
    base.alpha_composite(layer, (0, int(round(xy))))

# ---------- 프레임 합성 ----------
def frame(n):
    t = n / FPS
    # 1) 사진 + 교차 디졸브
    base = None
    for i, (s, e) in enumerate(WIN):
        if s <= t < e or (i == 2 and t >= s):
            img = ken_burns(photos[i], (t - s) / (WIN[i][1] - s), i)
            a = clamp((t - s) / XF) if i > 0 else 1.0
            base = img if base is None or a >= 1 else Image.blend(base, img, ease_io(a))
    base = Image.composite(BLACK, base, SHADE).convert('RGBA')

    # 2) 메뉴명: 아래에서 위로 상승
    for i, (s, e) in enumerate(WIN):
        end = min(e, CTA_START) - XF                # 다음 컷/CTA 직전 퇴장
        tin = clamp((t - (s + 0.35)) / 0.7)
        tout = clamp((t - (end - 0.35)) / 0.35)
        if tin <= 0 or tout >= 1: continue
        k = ease_out(tin)
        y = NAME_Y + RISE * (1 - k) - 30 * ease_io(tout)
        paste_alpha(base, name_layers[i], y, clamp(tin * 1.6) * (1 - tout))

    # 3) CTA (마지막 2초)
    if t >= CTA_START:
        c = clamp((t - CTA_START) / 0.4)
        base = Image.blend(base, CTA_BG.convert('RGBA'), ease_io(c))
        k = ease_out(clamp((t - CTA_START - 0.1) / 0.7))
        y = 820 + 120 * (1 - k)
        paste_alpha(base, CTA_LAYER, y, clamp((t - CTA_START - 0.1) / 0.45))
        u = ease_out(clamp((t - CTA_START - 0.5) / 0.6))           # 밑줄 전개
        if u > 0:
            d = ImageDraw.Draw(base)
            half = cta_w / 2 * u
            d.rectangle((W / 2 - half, y + 215, W / 2 + half, y + 221), fill=(255, 226, 190, 255))
    return base.convert('RGB')

if __name__ == '__main__':
    if '--still' in sys.argv:                    # 확인용 정지 프레임
        for sec in (1.5, 6.0, 10.5, 14.5):
            frame(int(sec * FPS)).save(os.path.join(D, f'_still_{sec}.png'))
        sys.exit()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
           '-map', '0:v', '-map', '1:a', '-t', str(DUR),
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-profile:v', 'high', '-movflags', '+faststart',
           '-c:a', 'aac', '-b:a', '128k', OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(N):
        p.stdin.write(frame(n).tobytes())
        if n % 90 == 0: print(f'frame {n}/{N}', flush=True)
    p.stdin.close(); p.wait()
    print('done:', OUT)
