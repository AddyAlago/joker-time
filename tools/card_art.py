"""Original placeholder artwork and optional local PNGs; no asset downloads."""
from pathlib import Path
import os
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
ART_DIR=Path(os.environ.get('JOKER_TIME_ART_DIR',str(ROOT/'assets/local'))).expanduser().resolve()
SIZE=(71,95)
RANKS=['Ace',*map(str,range(2,11)),'Jack','Queen']
SUITS=['Spades','Hearts','Diamonds']
JOKERS=[f'joker_{i:02}' for i in range(1,10)]

def local_image(relative):
    path=ART_DIR/relative
    if not path.is_file():return None
    with Image.open(path) as source:
        return source.convert('RGBA').resize(SIZE,Image.Resampling.NEAREST)

def blank():
    out=Image.new('RGBA',SIZE)
    d=ImageDraw.Draw(out)
    d.rounded_rectangle((0,0,70,94),radius=4,fill='#fffbe8',outline='#a9ad9b',width=1)
    return out

def mark(d,suit,x,y,scale=1,color=None):
    color=color or ('#263c34' if suit=='Spades' else '#bd5047' if suit=='Hearts' else '#ab7424')
    if suit=='Diamonds':points=[(0,-4),(3,0),(0,4),(-3,0)]
    elif suit=='Hearts':points=[(-4,-2),(-2,-4),(0,-2),(2,-4),(4,-2),(4,0),(0,4),(-4,0)]
    else:points=[(0,-5),(-4,0),(-4,2),(-2,3),(0,2),(-1,5),(1,5),(0,2),(2,3),(4,2),(4,0)]
    d.polygon([(x+px*scale,y+py*scale) for px,py in points],fill=color)

def label(canvas,text,x,y,scale=1,color='#263c34'):
    from make_assets import PIXELS
    extra={'A':['010','101','111','101','101'],'J':['111','001','001','101','111'],
           'Q':['111','101','101','111','001']}
    d=ImageDraw.Draw(canvas)
    for char in text:
        for row,bits in enumerate(PIXELS.get(char,extra.get(char,[]))):
            for col,on in enumerate(bits):
                if on=='1':d.rectangle((x+col*scale,y+row*scale,x+(col+1)*scale-1,y+(row+1)*scale-1),fill=color)
        x+=4*scale

def rank_card(value,suit):
    custom=local_image(f'cards/{suit.lower()}/{value}.png')
    if custom is not None:return custom
    out=blank();d=ImageDraw.Draw(out)
    color='#263c34' if suit=='Spades' else '#bd5047' if suit=='Hearts' else '#ab7424'
    rank=str(value) if value not in (1,11,12) else {1:'A',11:'J',12:'Q'}[value]
    label(out,rank,5,6,color=color);mark(d,suit,8,17,color=color)
    corner=Image.new('RGBA',SIZE);label(corner,rank,5,6,color=color)
    mark(ImageDraw.Draw(corner),suit,8,17,color=color)
    out.alpha_composite(corner.rotate(180))
    layouts={
        1:[(35,47)],2:[(35,31),(35,65)],3:[(35,29),(35,47),(35,65)],
        4:[(23,30),(47,30),(23,65),(47,65)],
        5:[(23,30),(47,30),(35,47),(23,65),(47,65)],
        6:[(23,29),(47,29),(23,47),(47,47),(23,65),(47,65)],
        7:[(23,29),(47,29),(35,38),(23,47),(47,47),(23,65),(47,65)],
        8:[(23,26),(47,26),(35,36),(23,46),(47,46),(35,56),(23,66),(47,66)],
        9:[(23,25),(47,25),(23,39),(47,39),(35,47),(23,55),(47,55),(23,69),(47,69)],
        10:[(23,25),(47,25),(35,32),(23,39),(47,39),(23,55),(47,55),(35,62),(23,69),(47,69)]}
    if value<=10:
        for x,y in layouts[value]:mark(d,suit,x,y,scale=2 if value==1 else 1,color=color)
    else:
        d.rounded_rectangle((17,25,54,70),radius=3,outline=color,width=2)
        label(out,rank,27,37,scale=5,color=color)
    return out

def zero_card(name):
    custom=local_image(f'zeros/{name}.png')
    if custom is not None:return custom
    out=blank();d=ImageDraw.Draw(out)
    if name=='back':
        d.rounded_rectangle((4,4,66,90),radius=2,fill='#285b65')
        for y in range(12,90,12):
            for x in range(11,66,12):
                d.rectangle((x,y,x+2,y+2),fill='#bbd7bb')
        d.rectangle((9,9,61,85),outline='#bbd7bb',width=1)
    else:
        # Original geometric emblems for any configured zero-card slot.
        suffix=name.rsplit('_',1)[-1]
        number=int(suffix) if suffix.isdigit() else sum(name.encode('utf8'))
        color=['#b75753','#417b87','#8271a1','#a87f32','#4e856c','#92715c','#647ba2','#966d8d','#7e8655'][(number-1)%9]
        d.rounded_rectangle((5,5,65,89),radius=2,fill=color)
        sides=3+(number-1)%9
        d.regular_polygon((35,44,22),sides,rotation=number*15,outline='#fffbe8',width=2)
        d.ellipse((26,35,44,53),fill='#fffbe8')
        caption=str(number);scale=2 if len(caption)==1 else 1
        label(out,caption,35-(len(caption)*4*scale-scale)//2,39,scale=scale,color=color)
        label(out,'0',31,75,scale=2,color='#fffbe8')
    return out

def background(kind):
    custom=local_image(f'backgrounds/{kind}.png')
    if custom is not None:return custom
    out=blank();d=ImageDraw.Draw(out)
    if kind=='bonus':
        for y in range(24,80,10):d.rectangle((3,y,5,y+3),fill='#589ca6');d.rectangle((65,y,67,y+3),fill='#589ca6')
    elif kind=='mult':
        for y in [32,46,60]:d.polygon([(3,y),(67,y-8),(67,y-4),(3,y+4)],fill='#c66d5c')
    elif kind=='wild':
        for i,c in enumerate(['#cf656a','#ceaa59','#6c9c89','#758eb0']):
            d.rectangle((4+i*3,24,6+i*3,27),fill=c);d.rectangle((55+i*3,68,57+i*3,71),fill=c)
    elif kind in ('glass','steel','gold'):
        color={'glass':'#9ab6b5','steel':'#c9d4de','gold':'#dfbd62'}[kind]
        d.rounded_rectangle((1,1,69,93),radius=3,fill=color,outline='#8e9a9a')
        for x in range(-100,100,25):d.polygon([(x,94),(x+5,94),(x+100,0),(x+95,0)],fill='#ffffff80' if kind=='glass' else '#e9e9d5')
    elif kind=='lucky':
        for y in range(20,90,11):d.line((4,y,66,y-8),fill='#e6dcc0',width=2)
    return out

def seal(color):
    custom=local_image(f'seals/{color}.png')
    if custom is not None:return custom
    out=Image.new('RGBA',SIZE);d=ImageDraw.Draw(out)
    fill={'gold':'#c39930','red':'#bc554f','blue':'#4c83b9','purple':'#8a65b1'}[color]
    d.ellipse((19,26,36,43),fill=fill,outline='#fff0c2',width=1)
    d.ellipse((23,30,32,39),outline='#fff0c2',width=1)
    return out

def original(name):
    """Compatibility for the composition helpers; only reads local art."""
    if '_of_' in name:
        rank,suit=name.split('_of_');return rank_card(RANKS.index(rank)+1,suit)
    if name.endswith('_Seal_Full'):return seal(name.split('_')[0].lower())
    if name=='card_back':return zero_card('back')
    if name in JOKERS:return zero_card(name)
    raise ValueError(f'Unknown local art identifier: {name}')
