"""Small AM/PM chip indicators; optional local PNGs, original fallback art."""
from pathlib import Path
from PIL import Image, ImageDraw

LETTERS={
    'S':['111','100','111','001','111'], 'M':['101','111','111','101','101'],
    'A':['010','101','111','101','101'], 'L':['100','100','100','100','111'],
    'B':['110','101','110','101','110'], 'I':['111','010','010','010','111'],
    'N':['101','111','111','111','101'], 'D':['110','101','101','101','110'],
    'G':['111','100','101','101','111']
}

def blind_badge(period,source=None):
    if source is not None and Path(source).is_file():
        with Image.open(source) as image:
            return image.convert('RGBA').resize((44,44),Image.Resampling.NEAREST)
    out=Image.new('RGBA',(44,44));d=ImageDraw.Draw(out)
    fill,edge,ink=('#4263a3','#273e70','#fff6df') if period=='am' else ('#d4ad50','#896b2c','#263a39')
    d.ellipse((1,2,43,43),fill=edge)
    d.ellipse((0,0,42,42),fill=fill,outline=edge,width=2)
    for label,y in [('SMALL' if period=='am' else 'BIG',10),('BLIND',23)]:
        x=(44-(len(label)*8-2))//2
        for letter in label:
            for row,bits in enumerate(LETTERS[letter]):
                for col,on in enumerate(bits):
                    if on=='1':d.rectangle((x+col*2,y+row*2,x+col*2+1,y+row*2+1),fill=ink)
            x+=8
    return out
