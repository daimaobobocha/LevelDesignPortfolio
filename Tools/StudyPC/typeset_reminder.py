"""Typeset a handwritten laundry reminder for the lower CRT bezel."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from random import Random

out = Path(__file__).resolve().parents[2]/'ArtSource'/'StudyPC'/'LaundryNote.png'
out.parent.mkdir(parents=True, exist_ok=True)
rng = Random(42)
im = Image.new('RGB', (2048, 1024))
d = ImageDraw.Draw(im)
for y in range(1024):
    t = y/1024
    d.line((0,y,2048,y),fill=(255-int(12*t),234-int(15*t),119-int(22*t)) if y>85 else (246,213,91))
ink = (23,38,66)
red = (186,24,19)

def write(line, x, y, size, slope, color, stroke):
    # Vary the pen angle and baseline without moving the words on each rebuild.
    for ch in line:
        font = ImageFont.truetype('C:/Windows/Fonts/segoeprb.ttf',size+rng.randint(-6,6))
        advance = font.getlength(ch)
        if ch != ' ':
            glyph = Image.new('RGBA',(420,420))
            ImageDraw.Draw(glyph).text((210,210),ch,font=font,anchor='mm',
                                      fill=red if ch=='!' else color,stroke_width=stroke)
            glyph = glyph.rotate(rng.uniform(-7,7),resample=Image.Resampling.BICUBIC)
            glyph = glyph.resize((420,560),Image.Resampling.BICUBIC)
            im.paste(glyph,(round(x+advance/2)-210,round(y+slope*x)+rng.randint(-13,13)-280),glyph)
        x += advance+rng.randint(-3,4)

write('Remember to', 280, 217, 164, -.023, ink, 3)
write('empty your pocket', 106, 456, 186, .012, red, 5)
write('before doing laundry!!', 101, 791, 159, -.021, ink, 3)
d.polygon([(1900,1024),(2048,825),(2048,1024)],fill=(210,168,65))
d.polygon([(1900,1024),(1910,831),(2048,825)],fill=(255,246,163))
im.save(out)
