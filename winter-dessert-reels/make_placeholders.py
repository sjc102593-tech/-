"""실제 사진이 없을 때 public/ 에 임시 자리표시 이미지 3장을 만든다.
실제 메뉴 사진으로 교체하면 이 스크립트는 필요 없다."""
import os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 2133
PALETTES = [((92, 28, 40), (232, 170, 160), (255, 236, 228)),   # 딸기
            ((40, 62, 36), (170, 190, 120), (240, 232, 205)),   # 말차·밤
            ((48, 26, 18), (150, 88, 60), (238, 210, 180))]     # 쇼콜라

def make(i, pal):
    rnd = random.Random(i)
    top, mid, light = pal
    img = Image.new('RGB', (W, H))
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int(top[k] * (1 - t) + mid[k] * t) for k in range(3))
        for x in range(W):
            px[x, y] = c
    d = ImageDraw.Draw(img, 'RGBA')
    for _ in range(40):                       # 보케
        r = rnd.randint(30, 140)
        x, y = rnd.randint(0, W), rnd.randint(0, H // 2)
        d.ellipse((x - r, y - r, x + r, y + r), fill=light + (rnd.randint(15, 45),))
    img = img.filter(ImageFilter.GaussianBlur(18))
    d = ImageDraw.Draw(img, 'RGBA')
    # 접시와 디저트 실루엣
    d.ellipse((150, 1330, 1050, 1620), fill=(250, 248, 244, 235))
    d.rounded_rectangle((330, 980, 870, 1460), 40, fill=light + (255,))
    d.rounded_rectangle((330, 980, 870, 1080), 40, fill=mid + (255,))
    d.ellipse((520, 860, 680, 1010), fill=top + (255,))
    f = ImageFont.truetype(os.path.join(D, 'fonts', 'NanumSquareB.ttf'), 56)
    d.text((W / 2, 520), f'임시 사진 {i + 1}', font=f, fill=(255, 255, 255, 200), anchor='mm')
    d.text((W / 2, 600), '실제 메뉴 사진으로 교체하세요', font=f.font_variant(size=36),
           fill=(255, 255, 255, 160), anchor='mm')
    img.save(os.path.join(D, 'public', f'dessert{i + 1}.jpg'), quality=92)

if __name__ == '__main__':
    for i, p in enumerate(PALETTES):
        make(i, p)
    print('placeholders written')
