"""Render UE orthographic depth captures into the existing map projection.
Usage: python render_relief.py <external capture directory>
Requires numpy and Pillow. Run after the exploration layout masks are generated.
"""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageFilter

capture = Path(sys.argv[1])
output = Path(__file__).parent / 'Generated'
rooms = json.loads((output / 'Exploration/exploration_layout.json').read_text())['rooms']


def render(floor, height):
    # UE exports the red depth channel as uncompressed Radiance RGBE.
    with (capture / f'depth{floor}.hdr').open('rb') as stream:
        while stream.readline().strip():
            pass
        assert stream.readline().strip() == b'-Y 1800 +X 2160'
        data = np.frombuffer(stream.read(), np.uint8).reshape(1800, 2160, 4)
    depth = data[:, :, 0] * np.exp2(data[:, :, 3].astype(np.float32) - 136)
    walls = np.zeros(depth.shape, bool)
    for line in (capture / 'boxes.txt').read_text().splitlines():
        name, *values = line.split()
        kind, x, y, z, a, b, c = map(int, values)
        # Ignore the subtractive opening in the secret wall between 106 and 107.
        if name.startswith('Linear') or name == 'Box_Brush107' or not z-c <= height < z+c:
            continue
        walls[round((2530-x-a)*.6):round((2530-x+a)*.6),
              round((1600+y-b)*.6):round((1600+y+b)*.6)] = kind == 1
    depth[walls] = 0
    if floor == 2:
        stairs = depth[810:1134, 780:960]
        stairs[stairs < 490] = np.minimum(182, stairs[stairs < 490]*.38)
    color = np.full((*depth.shape, 3), [222, 221, 212], dtype=np.float32)
    color[depth > 212] = [145, 159, 160] if floor == 1 else [77, 90, 100]
    furniture = depth < 185
    color[furniture] = [165, 149, 128] + (1-depth[furniture, None]/195)*62
    color[(depth > 50000) | walls] = [30, 42, 54]
    for radius, strength in [(3,.38), (13,.33), (35,.18)]:
        shadow = Image.fromarray(np.uint8(np.clip(depth,0,400)*.6)).filter(ImageFilter.GaussianBlur(radius))
        color *= 1-strength*np.clip((depth.clip(0,400)-np.asarray(shadow)/.6)/80,0,1)[:, :, None]
    plan = Image.fromarray(np.uint8(color.clip(0,255)))
    plan.save(capture / f'Plan{floor}.png')
    # +X left, +Y up. Map bounds are [-650,2250] x [-1450,1800].
    plan = plan.transpose(Image.Transpose.ROTATE_90).crop((168,120,1908,2070))
    plan = plan.resize((1160,1300),Image.Resampling.LANCZOS)
    alpha = Image.new('L',plan.size)
    for room in rooms:
        if room['floor'] != floor:
            continue
        path = output / 'Exploration' / ('Room%d.png' % room['id'])
        mask = Image.open(path).getchannel('A')
        left, top = (round(v/.6) for v in room['offset'])
        tile = plan.crop((left,top,left+mask.width,top+mask.height))
        tile.putalpha(mask)
        tile.save(path)
        if room['id'] != 109:
            alpha.paste(255,(left,top,left+mask.width,top+mask.height),mask)
    plan.putalpha(alpha)
    plan.save(output / f'Floor{floor}.png')


for index in (1, 2):
    render(index, 95+index*300)
