"""Generate a resource-only WFF v2 watch face; no executable code on the watch."""
from pathlib import Path
from lxml import etree as E
from model import ROOT, DESIGN, hash_expression

RES=ROOT/'watchface/src/main/res'

def node(parent,tag,**attrs):
    return E.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})

def hidden_in_ambient(parent):
    node(parent,'Variant',mode='AMBIENT',target='alpha',value=0)

def image(parent,name,x=0,y=0,width=110,height=147,**attrs):
    part=node(parent,'PartImage',x=x,y=y,width=width,height=height,**attrs)
    node(part,'Image',resource=name)
    return part

def condition(parent, branches, default=None):
    c=node(parent,'Condition');expressions=node(c,'Expressions')
    for i,(expr,_) in enumerate(branches):
        e=node(expressions,'Expression',name=f'choice_{i}');e.text=E.CDATA(expr)
    for i,(_,callback) in enumerate(branches):callback(node(c,'Compare',expression=f'choice_{i}'))
    if default:default(node(c,'Default'))

def text(parent,x,y,width,height,content,size=22,bitmap=False):
    p=node(parent,'PartText',x=x,y=y,width=width,height=height)
    t=node(p,'Text',align='CENTER',ellipsis='TRUE')
    f=node(t,'BitmapFont' if bitmap else 'Font',family='pixel' if bitmap else 'SYNC_TO_DEVICE',size=size,color='#fff4e5cf')
    template=node(f,'Template');template.text=E.CDATA('%s')
    node(template,'Parameter',expression=content)
    return p

def digital(parent,x,y,width,height,fmt,size,angle=0,color='#fff8f7ee'):
    clock=node(parent,'DigitalClock',x=x,y=y,width=width,height=height,angle=angle)
    t=node(clock,'TimeText',x=0,y=0,width=width,height=height,format=fmt,hourFormat='12',align='CENTER')
    node(t,'BitmapFont',family='pixel',size=size,color=color)
    return clock

def cards(parent):
    absolute='floor([UTC_TIMESTAMP] / 60000)'
    values=['[HOUR_1_12]','floor([MINUTE] / 10)','([MINUTE] % 10)']
    events=[f'({absolute} - [MINUTE])',f'({absolute} - ([MINUTE] % 10))',absolute]
    for index,slot in enumerate(DESIGN['slots']):
        group=node(parent,'Group',name=slot['id'],x=slot['x'],y=slot['y'],width=slot['width'],height=slot['height'],angle=slot['angle'])
        def card_image(parent,resource,slot=slot):
            return image(parent,resource,width=slot['width'],height=slot['height'])
        event=events[index];salt=slot['salt']
        roll=f'({hash_expression(event,salt,0)} % 100)'
        treatment=f'({hash_expression(event,salt,1)} % {len(DESIGN["treatments"])-1})'
        zero=f'({hash_expression(event,salt,2)} % {len(DESIGN["zeroPool"])})'
        def rank_content(p,value,slot=slot,roll=roll,treatment=treatment,zero=zero,card_image=card_image):
            if value==0:
                options=[]
                for i,item in enumerate(DESIGN['zeroPool']):
                    options.append((f'{zero} == {i}',lambda b,item=item:card_image(b,'zero_'+item)))
                condition(p,options,lambda b:card_image(b,'zero_back'))
                return
            resource=f"card_{slot['suit']}_{value}_"
            options=[]
            for i,kind in enumerate(DESIGN['treatments'][1:]):
                frequency=' || '.join(f'([CONFIGURATION.frequency_{kind}] == "{name}" && {roll} < {limit})' for name,limit in [('rare',10),('normal',35),('frequent',70),('maximum',100)])
                options.append((f'[CONFIGURATION.modifiers] == "TRUE" && ({frequency}) && {treatment} == {i}',
                                lambda b,kind=kind:card_image(b,resource+kind)))
            condition(p,options,lambda b:card_image(b,resource+'standard'))
        possible=range(1,13) if index==0 else range(0,6) if index==1 else range(0,10)
        branches=[(f'{values[index]} == {v}',lambda b,v=v:rank_content(b,v)) for v in possible]
        condition(group,branches,lambda b:card_image(b,'zero_back'))

def complication(scene,config):
    s=config['size']
    # Slot coordinates are absolute in Scene; child drawing is relative to slot.
    c=node(scene,'ComplicationSlot',slotId=config['id'],name=config['name'],displayName=f"@string/complication_{config['id']}",
           x=config['x'],y=config['y'],width=s,height=s,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
    hidden_in_ambient(c)
    node(c,'DefaultProviderPolicy',defaultSystemProvider=config['provider'],defaultSystemProviderType='SHORT_TEXT')
    node(c,'BoundingRoundBox',x=0,y=0,width=s,height=s,cornerRadius=12)
    for kind in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
        body=node(c,'Complication',type=kind)
        if kind=='EMPTY':
            node(body,'Group',name=f"EmptySlot{config['id']}",x=0,y=0,width=s,height=s)
        elif kind=='MONOCHROMATIC_IMAGE':
            image(body,'[COMPLICATION.MONOCHROMATIC_IMAGE]',x=36,y=36,width=24,height=24,tintColor='#fff4e5cf')
        else:
            icon_x=config['iconX']
            condition(body,[
                ('[COMPLICATION.TITLE] == "Steps"',lambda p:image(p,'complication_steps',x=icon_x,y=38,width=18,height=18)),
                ('[COMPLICATION.TITLE] == "BPM"',lambda p:image(p,'complication_heart',x=icon_x,y=38,width=18,height=18)),
                ('textLength([COMPLICATION.TITLE]) > 0 && [COMPLICATION.TITLE] != "/EMPTY/"',
                 lambda p:text(p,max(0,icon_x-6),41,30,16,'[COMPLICATION.TITLE]',9))
            ],lambda p:image(p,'[COMPLICATION.MONOCHROMATIC_IMAGE]',x=icon_x,y=38,width=18,height=18,tintColor='#fff4e5cf'))
            text(body,32,34,56,26,'[COMPLICATION.TEXT]',20)

def main():
    root=E.Element('WatchFace',width='450',height='450',clipShape='CIRCLE')
    metadata=node(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    config=node(root,'UserConfigurations')
    node(config,'BooleanConfiguration',id='modifiers',displayName='@string/modifiers',defaultValue='TRUE')
    for kind in DESIGN['treatments'][1:]:
        setting=node(config,'ListConfiguration',id='frequency_'+kind,displayName='@string/frequency_'+kind,defaultValue='normal')
        for option in ['off','rare','normal','frequent','maximum']:
            node(setting,'ListOption',id=option,displayName=f'@string/frequency_{kind}_{option}')
    fonts=node(root,'BitmapFonts');font=node(fonts,'BitmapFont',name='pixel')
    from make_assets import PIXELS
    for char,rows in PIXELS.items():
        node(font,'Character',name=char,resource=f'glyph_{ord(char)}',width=(len(rows[0])+1)*6,height=30)
    scene=node(root,'Scene',backgroundColor='#ff000000')
    active=node(scene,'Group',name='Active',x=0,y=0,width=450,height=450)
    hidden_in_ambient(active)
    image(active,'felt_crt',width=450,height=450)
    cards(active)
    scores=DESIGN['scoreDisplay']
    for key,fmt in [('blue','h:mm'),('red','ss')]:
        box=scores[key];w,h,size=box['width'],box['height'],box['fontSize']
        g=node(active,'Group',name='score_'+key,x=box['x'],y=box['y'],width=w,height=h)
        image(g,'score_'+key,width=w,height=h)
        text_y=(h-4-size)//2
        digital(g,7,text_y+3,w-12,size+4,fmt,size,color='#ff304c88' if key=='blue' else '#ff783e29')
        digital(g,4,text_y,w-12,size+4,fmt,size)
    image(active,'score_times',**scores['times'])
    box=scores['blind']
    blind=node(active,'Group',name='BlindPeriod',**box)
    condition(blind,[('[HOUR_0_23] < 12',lambda p:image(p,'blind_am',width=box['width'],height=box['height']))],
              lambda p:image(p,'blind_pm',width=box['width'],height=box['height']))
    tick=node(active,'PartAnimatedImage',**scores['tick'])
    node(tick,'AnimationController',play='ON_NEXT_SECOND',repeat='FALSE',loopCount=1,beforePlaying='HIDE',afterPlaying='HIDE')
    sequence=node(tick,'SequenceImages',frameRate=15,loopCount=1)
    for frame in range(10):node(sequence,'Image',resource=f'tick_{frame}')
    image(active,'complication_backing',**DESIGN['complicationRow'])
    for config in DESIGN['complications']:complication(scene,config)
    ambient=node(scene,'Group',name='AlwaysOn',x=0,y=0,width=450,height=450,alpha=0)
    node(ambient,'Variant',mode='AMBIENT',target='alpha',value=255)
    digital(ambient,90,179,270,65,'h:mm',60)
    raw=RES/'raw';raw.mkdir(parents=True,exist_ok=True)
    target=raw/'watchface.xml'
    target.write_bytes(E.tostring(root,pretty_print=True,xml_declaration=True,encoding='UTF-8'))
    print(f'Generated {target.relative_to(ROOT)} ({target.stat().st_size//1024} KiB)')

if __name__=='__main__':main()
