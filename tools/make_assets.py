"""Compile small deterministic pixel assets for both WFF and the local preview."""
from pathlib import Path
from functools import lru_cache
import colorsys
import json
import math
from PIL import Image, ImageDraw, ImageChops
from card_art import ROOT, ART_DIR, original, background, local_image, zero_card, RANKS, SUITS
from blind_badges import blind_badge

OUT = ROOT / 'watchface/src/main/res/drawable-nodpi'
DESIGN = json.loads((ROOT / 'assets/design.json').read_text())
SIZE = (71, 95)
INK = (65, 82, 85, 255)
PIXELS = {
 '0':['111','101','101','101','111'], '1':['010','110','010','010','111'],
 '2':['111','001','111','100','111'], '3':['111','001','111','001','111'],
 '4':['101','101','111','001','001'], '5':['111','100','111','001','111'],
 '6':['111','100','111','101','111'], '7':['111','001','010','010','010'],
 '8':['111','101','111','101','111'], '9':['111','101','111','001','111'],
 ':':['0','1','0','1','0'], '+':['000','010','111','010','000'],
 '%':['101','001','010','100','101'], '-':['000','000','111','000','000'],
 ' ':['0','0','0','0','0']
}

def save(im, name):
    im.save(OUT / f'{name}.png', optimize=True)

def glyph(ch, scale=1, color='white'):
    rows = PIXELS[ch]
    out = Image.new('RGBA', (len(rows[0])*scale, 5*scale))
    d = ImageDraw.Draw(out)
    for y,row in enumerate(rows):
        for x,p in enumerate(row):
            if p == '1': d.rectangle((x*scale,y*scale,(x+1)*scale-1,(y+1)*scale-1),fill=color)
    return out

def pixel_text(text, scale=1, color='white'):
    images = [glyph(ch,scale,color) for ch in text]
    out = Image.new('RGBA', (sum(i.width for i in images)+max(0,len(images)-1)*scale,5*scale))
    x=0
    for im in images:
        out.alpha_composite(im,(x,0)); x+=im.width+scale
    return out

def card_foreground(base):
    out = Image.new('RGBA', SIZE)
    for y in range(3,92):
        for x in range(3,68):
            p=base.getpixel((x,y))
            if p[3] and min(p[:3]) < 170: out.putpixel((x,y),p)
    return out

def enhancement_background(kind):
    return background(kind)

@lru_cache(maxsize=2)
def edition_texture(kind):
    """Static edition fields, independent of the card's pips and indices."""
    texture=Image.new('RGB',SIZE)
    if kind=='foil':
        # Pale lavender/silver, fine elliptical rings and sparse diagonal
        # specular glints, matching the supplied blank Foil reference.
        scale=4
        texture=Image.new('RGB',(SIZE[0]*scale,SIZE[1]*scale))
        for py in range(texture.height):
            for px in range(texture.width):
                x,y=(px+.5)/scale,(py+.5)/scale
                radius=math.hypot(x-35.5,(y-47.5)*0.86)
                phase=radius%3.4
                ring=max(0,1-abs(phase-0.5)/0.45)
                glint=max(0,1-abs((x+y-84)/2.2))
                glint*=max(0,1-abs(phase-0.5)/0.85)
                shine=min(1,0.39*ring+0.60*glint)
                color=tuple(round(a+(b-a)*shine) for a,b in zip((211,213,254),(255,255,255)))
                texture.putpixel((px,py),color)
        texture=texture.resize(SIZE,Image.Resampling.LANCZOS)
    else:
        # Equilateral triangular prism lattice, with consistent vertices;
        # no alternating square/checker cells or crosshatched white lines.
        scale=4
        texture=Image.new('RGB',(SIZE[0]*scale,SIZE[1]*scale),'#ddd9f0')
        d=ImageDraw.Draw(texture)
        palette=['#ddd3f2','#e8dcec','#d7e8ef','#ece6d7','#d9e7e6','#e6d9ee']
        side=22;step=19
        triangles=[]
        for col in range(-1,5):
            x=col*step
            for row in range(-2,6):
                y=row*side+(col%2)*side//2
                for down,points in enumerate([
                    [(x,y),(x,y+side),(x+step,y+side//2)],
                    [(x,y+side),(x+step,y+side*1.5),(x+step,y+side//2)]
                ]):
                    pick=(row*3+col*2+down)%len(palette)
                    points=[(round(px*scale),round(py*scale)) for px,py in points]
                    d.polygon(points,fill=palette[pick]);triangles.append(points)
        for points in triangles:
            edge=points+[points[0]]
            d.line([(x+2,y) for x,y in edge],fill='#b8edf0',width=5)
            d.line([(x-2,y) for x,y in edge],fill='#f7c1ed',width=5)
            d.line(edge,fill='#fff4e7',width=2)
        texture=texture.resize(SIZE,Image.Resampling.LANCZOS)
    return texture

def edition(base, kind):
    out=base.copy()
    texture=edition_texture(kind) if kind in ('foil','holographic') else None
    for y in range(2,93):
        for x in range(2,69):
            p=out.getpixel((x,y))
            if not p[3]:continue
            if kind=='polychrome':
                rgb=colorsys.hsv_to_rgb(((x+y)*0.011+0.02)%1,0.60,1)
                weight=0.78 if min(p[:3])>175 else 0.16
            else:
                rgb=tuple(c/255 for c in texture.getpixel((x,y)))
                weight=1.0 if min(p[:3])>175 else 0.08
            out.putpixel((x,y),tuple(round(p[c]*(1-weight)+rgb[c]*255*weight) for c in range(3))+(p[3],))
    return out

def finish(base, name, backgrounds):
    if name=='standard':return base.copy()
    if name in backgrounds:
        out=backgrounds[name].copy()
        out.alpha_composite(card_foreground(base))
        return out
    if name.endswith('_seal'):
        out=base.copy()
        seal=original(name.split('_')[0].title()+'_Seal_Full')
        out.alpha_composite(seal)
        return out
    return edition(base,name)

def panel(w,h,color):
    out=Image.new('RGBA',(w,h));d=ImageDraw.Draw(out)
    points=[(5,0),(w-8,0),(w-3,5),(w-3,h-9),
            (w-8,h-4),(5,h-4),(0,h-9),(0,5)]
    shadow='#294375' if color=='#668cf0' else '#713b2a'
    d.polygon([(x+2,y+3) for x,y in points],fill=shadow)
    d.polygon(points,fill=color)
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    backgrounds={k:enhancement_background(k) for k in ['bonus','mult','wild','glass','steel','gold','lucky']}
    for suit in SUITS:
        for value,rank in enumerate(RANKS,1):
            base=original(f'{rank}_of_{suit}')
            for treatment in DESIGN['treatments']:
                im=finish(base,treatment,backgrounds)
                override=local_image(f'overrides/card_{suit.lower()}_{value}_{treatment}.png')
                if override is not None:im=override
                save(im,f'card_{suit.lower()}_{value}_{treatment}')
    for name in DESIGN['zeroPool']:
        save(zero_card(name),'zero_'+name)
    for ch in PIXELS:
        name=str(ord(ch))
        ink=glyph(ch,6)
        spaced=Image.new('RGBA',(ink.width+6,30))
        spaced.alpha_composite(ink)
        save(spaced,'glyph_'+name)
    bg=Image.new('RGBA',(450,450),'#063c29');d=ImageDraw.Draw(bg)
    for y in range(0,450,3):
        d.line((0,y,450,y),fill='#043323')
        d.line((0,y+1,450,y+1),fill='#073e2b')
    save(bg,'felt_crt')
    for key,color in [('blue','#668cf0'),('red','#c96b4b')]:
        box=DESIGN['scoreDisplay'][key]
        save(panel(box['width'],box['height'],color),'score_'+key)
    times=Image.new('RGBA',(15,21));d=ImageDraw.Draw(times)
    cross=['10001','10001','01010','00100','01010','10001','10001']
    for y,row in enumerate(cross):
        for x,on in enumerate(row):
            if on=='1':d.rectangle((x*3,y*3,x*3+2,y*3+2),fill='#c96b4b')
    save(times,'score_times')
    save(blind_badge('am',ART_DIR/'blinds/am.png'),'blind_am')
    save(blind_badge('pm',ART_DIR/'blinds/pm.png'),'blind_pm')
    # Small +1: seconds-colored diamond, upright white letters and hard shadow.
    badge=Image.new('RGBA',(43,43));d=ImageDraw.Draw(badge)
    d.polygon([(22,3),(42,23),(22,42),(3,23)],fill='#713b2a')
    d.polygon([(21,0),(41,20),(21,40),(1,20)],fill='#c96b4b')
    text=pixel_text('+1',4)
    shadow=pixel_text('+1',4,'#783e29')
    badge.alpha_composite(shadow,(10,12));badge.alpha_composite(text,(7,9))
    save(badge,'plus_one')
    for frame in range(10):
        canvas=Image.new('RGBA',(50,65))
        opacity=1 if frame<4 else max(0,(9-frame)/5)
        im=badge.copy(); im.putalpha(im.getchannel('A').point(lambda a:round(a*opacity)))
        canvas.alpha_composite(im,(2,round(20-frame*1.9)))
        save(canvas,f'tick_{frame}')
    ring=Image.new('RGBA',(72,72));d=ImageDraw.Draw(ring)
    d.ellipse((2,4,70,71),fill='#001f18')
    d.ellipse((1,1,69,69),fill='#04271e',outline='#eee6c8',width=2)
    save(ring,'complication_ring')
    row=DESIGN['complicationRow']
    backing=Image.new('RGBA',(row['width'],row['height']))
    ImageDraw.Draw(backing).rounded_rectangle((0,0,row['width']-1,row['height']-1),radius=8,fill=(0,18,12,148))
    save(backing,'complication_backing')
    steps=Image.new('RGBA',(18,18));d=ImageDraw.Draw(steps)
    d.ellipse((3,3,7,11),fill='#eee5cc');d.ellipse((10,5,14,13),fill='#eee5cc')
    save(steps,'complication_steps')
    heart=Image.new('RGBA',(18,18));d=ImageDraw.Draw(heart)
    d.polygon([(9,15),(1,8),(3,4),(6,4),(9,7),(12,4),(15,4),(17,8)],fill='#ee4935')
    save(heart,'complication_heart')
    manifest={'design':DESIGN,'cardSize':SIZE,'glyphs':PIXELS}
    (ROOT/'preview/assets.json').write_text(json.dumps(manifest,indent=2)+'\n')
    files=list(OUT.glob('*.png'))
    print(f'Built {len(files)} PNGs, {sum(p.stat().st_size for p in files)/1024:.0f} KiB compressed.')

if __name__=='__main__':main()
