# 겨울 시즌 디저트 3종 — 15초 세로 영상 (1080×1920)

## 타임라인 (30fps, 450프레임)
| 구간 | 내용 |
|---|---|
| 0.0–4.6s | 사진 1 (켄 번스 확대) · 0.35s 후 메뉴명 아래→위 상승(0.7s) |
| 4.2–8.8s | 사진 2 (0.4s 교차 디졸브, 켄 번스 축소) · 메뉴명 상승 |
| 8.4–13.0s | 사진 3 · 메뉴명 상승 |
| 13.0–15.0s | 마지막 2초: 배경 블러·감광 + "지금 프로필 링크에서 예약하세요" 상승, 밑줄 전개 |

## 사진·메뉴명 교체
1. `public/dessert1.jpg` ~ `dessert3.jpg` 를 실제 사진으로 덮어쓴다(현재는 `make_placeholders.py` 가 만든 임시 이미지). 비율은 자유이며 9:16로 자동 cover-crop 된다.
2. `menu.json` 의 `name`(한글 메뉴명)·`sub`(영문 부제)·`cta` 를 수정한다.
3. `python3 render.py` → `winter_desserts_15s.mp4`

요구사항: Python 3, Pillow, NumPy, ffmpeg. 폰트는 `fonts/`(나눔 글꼴, SIL OFL)를 사용한다.
출력: H.264 High / yuv420p / CRF 18 / faststart, 무음 AAC 트랙 포함(릴스·쇼츠 업로드 호환).
