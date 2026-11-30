"""Render the actual production resources, not an AI concept image."""
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from model import ROOT, DESIGN, select
from make_assets import OUT, pixel_text

def place(canvas,name,box,angle=0):
    x,y,w,h=box
    im=Image.open(OUT/f'{name}.png').convert('RGBA').resize((w,h),Image.Resampling.NEAREST)
    if angle:
        im=im.rotate(-angle,Image.Resampling.NEAREST,expand=True)
        x-=round((im.width-w)/2);y-=round((im.height-h)/2)
    canvas.alpha_composite(im,(x,y))

def face(date,ambient=False,forced=None):
    im=Image.new('RGBA',(450,450),'black')
    time=f'{date.hour%12 or 12}:{date.minute:02}'
    if ambient:
        txt=pixel_text(time,10,'#c4c5bc');im.alpha_composite(txt,((450-txt.width)//2,192))
    else:
        place(im,'felt_crt',(0,0,450,450))
        for i,slot in enumerate(DESIGN['slots']):
            card=select(date,i)
            if forced and card['value']:
                card['resource']=f"card_{slot['suit']}_{card['value']}_{forced}"
            place(im,card['resource'],(slot['x'],slot['y'],slot['width'],slot['height']),slot['angle'])
        scores=DESIGN['scoreDisplay']
        for key,txt in [('blue',time),('red',f'{date.second:02}')]:
            box=scores[key];w,h,scale=box['width'],box['height'],box['pixelScale']
            panel=Image.open(OUT/f'score_{key}.png').convert('RGBA')
            letters=pixel_text(txt,scale)
            shadow=pixel_text(txt,scale,'#304c88' if key=='blue' else '#783e29')
            text_x=(w-4-letters.width)//2;text_y=(h-4-letters.height)//2
            panel.alpha_composite(shadow,(text_x+3,text_y+3))
            panel.alpha_composite(letters,(text_x,text_y))
            im.alpha_composite(panel,(box['x'],box['y']))
        for key,name in [('times','score_times'),('blind','blind_am' if date.hour<12 else 'blind_pm')]:
            box=scores[key];place(im,name,(box['x'],box['y'],box['width'],box['height']))
        box=scores['tick'];place(im,'tick_0',(box['x'],box['y'],box['width'],box['height']))
        row=DESIGN['complicationRow']
        place(im,'complication_backing',(row['x'],row['y'],row['width'],row['height']))
        for i,c in enumerate(DESIGN['complications']):
            value=['82%','6240','72'][i];txt=pixel_text(value,3,'#eee5cc')
            center=c['x']+c['size']/2;start=round(center-(18+7+txt.width)/2)
            cx=start+9;cy=row['y']+17
            d=ImageDraw.Draw(im)
            if i==0:
                d.rectangle((cx-8,cy-4,cx+7,cy+4),outline='#eee5cc',width=1)
                d.rectangle((cx-6,cy-2,cx+4,cy+2),fill='#97d572')
                d.rectangle((cx+8,cy-1,cx+9,cy+1),fill='#eee5cc')
            elif i==1:
                d.ellipse((cx-6,cy-5,cx-2,cy+3),fill='#eee5cc');d.ellipse((cx+1,cy-3,cx+5,cy+5),fill='#eee5cc')
            else:
                d.polygon([(cx,cy+6),(cx-8,cy-1),(cx-6,cy-5),(cx-3,cy-5),(cx,cy-2),(cx+3,cy-5),(cx+6,cy-5),(cx+8,cy-1)],fill='#ee4935')
            im.alpha_composite(txt,(start+25,row['y']+9))
    mask=Image.new('L',(450,450));ImageDraw.Draw(mask).ellipse((0,0,449,449),fill=255);im.putalpha(mask)
    return im

def main():
    date=datetime(2026,11,30,10,5,27).astimezone()
    active=face(date);active.save(OUT/'preview.png')
    active.save(ROOT/'artifacts/watchface-preview.png')
    face(date,ambient=True).save(ROOT/'artifacts/always-on-preview.png')
    board=Image.new('RGB',(1470,550),'#101814');d=ImageDraw.Draw(board)
    cases=[('10:05 — JOKER ZERO',date),('11:00 — TWO ZERO CARDS',date.replace(hour=11,minute=0)),('12:59 — QUEEN HOUR',date.replace(hour=12,minute=59))]
    for i,(label,t) in enumerate(cases):
        f=face(t);board.paste(f,(i*490+20,50),f);d.text((i*490+30,515),label,fill='#eee8d3')
    board.save(ROOT/'artifacts/time-examples.png')
    # Full review sheet of every treatment on the actual five-of-hearts assets.
    board=Image.new('RGB',(1100,410),'#101814');d=ImageDraw.Draw(board)
    for i,treatment in enumerate(DESIGN['treatments']):
        x=(i%8)*137+15;y=(i//8)*200+10
        card=Image.open(OUT/f'card_hearts_5_{treatment}.png').resize((106,142),Image.Resampling.NEAREST)
        board.paste(card,(x,y),card);d.text((x,y+151),treatment.replace('_',' '),fill='#eee8d3')
    board.save(ROOT/'artifacts/treatments.png')
    board=Image.new('RGB',(1080,285),'#101814');d=ImageDraw.Draw(board)
    label_font=ImageFont.load_default(size=16)
    for i,treatment in enumerate(['mult','foil','holographic']):
        d.text((i*360+25,15),treatment.upper(),font=label_font,fill='#eee8d3')
        for j,rank in enumerate([1,5]):
            card=Image.open(OUT/f'card_spades_{rank}_{treatment}.png').resize((142,190),Image.Resampling.NEAREST)
            x=i*360+j*160+25
            board.paste(card,(x,50),card)
            d.text((x,252),'ACE' if rank==1 else 'FIVE',font=label_font,fill='#9fae9f')
    board.save(ROOT/'artifacts/corrected-layers.png')
    print('Rendered production artwork previews.')

if __name__=='__main__':main()
