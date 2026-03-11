import math
from PIL import ImageFont

_font = ImageFont.load_default()

_TAIL_OFFSETS: dict = {}
for _curl in (0, 10, 20):
    _pts = []
    for _i in range(8):
        _a = math.radians(_i * 20 + _curl)
        _pts.append((int(_i * math.cos(_a) * 1.5), int(_i * math.sin(_a) * 0.8)))
    _TAIL_OFFSETS[_curl] = _pts

def _px(draw, x, y): draw.point((x, y), fill="white")
def _rect(draw, x, y, w, h): draw.rectangle((x, y, x+w-1, y+h-1), outline="white")

def _draw_head(draw, ox, oy, eyes_open=True, yawn=False):
    draw.ellipse((ox, oy, ox+16, oy+14), outline="white")
    draw.polygon([(ox+1,oy+2),(ox+4,oy-4),(ox+7,oy+2)], outline="white")
    draw.polygon([(ox+9,oy+2),(ox+12,oy-4),(ox+15,oy+2)], outline="white")
    _px(draw, ox+4, oy); _px(draw, ox+12, oy)
    if eyes_open:
        draw.ellipse((ox+3,oy+4,ox+6,oy+7), outline="white")
        draw.ellipse((ox+10,oy+4,ox+13,oy+7), outline="white")
        _px(draw, ox+4, oy+5); _px(draw, ox+11, oy+5)
    else:
        draw.arc((ox+3,oy+5,ox+6,oy+8), 180, 0, fill="white")
        draw.arc((ox+10,oy+5,ox+13,oy+8), 180, 0, fill="white")
    _px(draw, ox+8, oy+9)
    if yawn: draw.ellipse((ox+5,oy+9,ox+11,oy+13), outline="white")
    else:
        draw.line((ox+6,oy+10,ox+8,oy+12), fill="white")
        draw.line((ox+8,oy+12,ox+10,oy+10), fill="white")
    draw.line((ox-2,oy+8,ox+3,oy+9), fill="white")
    draw.line((ox-2,oy+10,ox+3,oy+10), fill="white")
    draw.line((ox+13,oy+9,ox+18,oy+8), fill="white")
    draw.line((ox+13,oy+10,ox+18,oy+10), fill="white")

def _draw_body_sit(draw, ox, oy):
    draw.ellipse((ox+2,oy,ox+14,oy+14), outline="white")
    draw.ellipse((ox+1,oy+12,ox+6,oy+17), outline="white")
    draw.ellipse((ox+10,oy+12,ox+15,oy+17), outline="white")

def _draw_tail_precomputed(draw, ox, oy, curl_key):
    for dx, dy in _TAIL_OFFSETS[curl_key]:
        _px(draw, ox+15+dx, oy+10+dy)

def _draw_tail_up(draw, ox, oy):
    for i in range(10): _px(draw, ox+16, oy+10-i)
    _px(draw, ox+17, oy+1); _px(draw, ox+18, oy)

def _draw_zzz(draw, ox, oy):
    draw.text((ox,oy), "z", font=_font, fill="white")
    draw.text((ox+5,oy-4), "Z", font=_font, fill="white")

def _draw_food_bowl(draw, ox, oy):
    draw.arc((ox,oy,ox+10,oy+6), 0, 180, fill="white")
    draw.line((ox,oy+3,ox+10,oy+3), fill="white")
    _px(draw,ox+3,oy+1); _px(draw,ox+5,oy+2); _px(draw,ox+7,oy+1)

def _draw_book(draw, ox, oy):
    _rect(draw,ox,oy,12,9)
    draw.line((ox+6,oy,ox+6,oy+8), fill="white")
    for dy in (3,5):
        draw.line((ox+1,oy+dy,ox+5,oy+dy), fill="white")
        draw.line((ox+7,oy+dy,ox+11,oy+dy), fill="white")

def draw_mascot(draw, frame: int, hour: int):
    if   6  <= hour < 12: _scene_morning(draw, frame)
    elif 12 <= hour < 18: _scene_afternoon(draw, frame)
    elif 18 <= hour < 21: _scene_evening(draw, frame)
    else:                  _scene_night(draw, frame)

def _scene_morning(draw, frame):
    ox, oy = 48, 2
    bob = int(math.sin(frame * 0.5) * 2)
    _draw_head(draw, ox, oy+bob)
    _draw_body_sit(draw, ox, oy+14+bob)
    _draw_tail_up(draw, ox, oy+14+bob)
    for i in range(4):
        a = math.radians(45+i*25)
        draw.line((ox+20,2,ox+20+int(math.cos(a)*5),2+int(math.sin(a)*5)), fill="white")

def _scene_afternoon(draw, frame):
    ox, oy = 48, 2
    _draw_head(draw, ox, oy, eyes_open=(frame%40)>=3)
    _draw_body_sit(draw, ox, oy+14)
    _draw_tail_precomputed(draw, ox, oy+14, 0)
    _draw_book(draw, ox+1, oy+30)

def _scene_evening(draw, frame):
    ox, oy = 48, 4
    dip = 2 if (frame//8)%2==0 else 0
    _draw_head(draw, ox, oy+dip)
    _draw_body_sit(draw, ox, oy+14)
    _draw_tail_precomputed(draw, ox, oy+14, 10)
    _draw_food_bowl(draw, ox-2, oy+30)

def _scene_night(draw, frame):
    ox, oy = 48, 6
    _draw_head(draw, ox, oy, eyes_open=False, yawn=(frame//24)%8==0)
    _draw_body_sit(draw, ox, oy+14)
    _draw_tail_precomputed(draw, ox, oy+14, 20)
    _draw_zzz(draw, ox+16+int(math.sin(frame*0.3)*3), oy-4)

def draw_night_mini(draw, frame):
    ox, oy = 60, 22
    draw.ellipse((ox,oy,ox+14,oy+10), outline="white")
    draw.ellipse((ox+2,oy-7,ox+12,oy+3), outline="white")
    draw.arc((ox+3,oy-5,ox+6,oy-2),  180, 0, fill="white")
    draw.arc((ox+8,oy-5,ox+11,oy-2), 180, 0, fill="white")
    draw.text((ox+15+int((frame//8)%6), oy-8), "z", font=_font, fill="white")
