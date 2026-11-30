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
        event=events[index];salt=slot['salt']
        roll=f'({hash_expression(event,salt,0)} % 100)'
        treatment=f'({hash_expression(event,salt,1)} % {len(DESIGN["treatments"])-1})'
        zero=f'({hash_expression(event,salt,2)} % {len(DESIGN["zeroPool"])})'
        def rank_content(p,value,slot=slot,roll=roll,treatment=treatment,zero=zero):
            if value==0:
                options=[]
                for i,item in enumerate(DESIGN['zeroPool']):
                    options.append((f'{zero} == {i}',lambda b,item=item:image(b,'zero_'+item)))
                condition(p,options,lambda b:image(b,'zero_back'))
                return
            resource=f"card_{slot['suit']}_{value}_"
            options=[]
            for i,kind in enumerate(DESIGN['treatments'][1:]):
                options.append((f'[CONFIGURATION.modifiers] == "TRUE" && {roll} < 35 && {treatment} == {i}',
                                lambda b,kind=kind:image(b,resource+kind)))
            condition(p,options,lambda b:image(b,resource+'standard'))
        possible=range(1,13) if index==0 else range(0,6) if index==1 else range(0,10)
        branches=[(f'{values[index]} == {v}',lambda b,v=v:rank_content(b,v)) for v in possible]
        condition(group,branches,lambda b:image(b,'zero_back'))

def complication(scene,config):
    s=config['size']
    # Slot coordinates are absolute in Scene; child drawing is relative to slot.
    c=node(scene,'ComplicationSlot',slotId=config['id'],name=config['name'],displayName=f"@string/complication_{config['id']}",
           x=config['x'],y=config['y'],width=s,height=s,supportedTypes='SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE EMPTY',isCustomizable='TRUE')
    hidden_in_ambient(c)
    node(c,'DefaultProviderPolicy',defaultSystemProvider=config['provider'],defaultSystemProviderType='SHORT_TEXT')
    node(c,'BoundingOval',x=0,y=0,width=s,height=s)
    for kind in ['SHORT_TEXT','RANGED_VALUE','MONOCHROMATIC_IMAGE','EMPTY']:
        body=node(c,'Complication',type=kind)
        image(body,'complication_ring',width=s,height=s)
        if kind=='EMPTY':
            text(body,5,24,62,25,"'+'",24,bitmap=True)
        elif kind=='MONOCHROMATIC_IMAGE':
            image(body,'[COMPLICATION.MONOCHROMATIC_IMAGE]',x=19,y=19,width=34,height=34,tintColor='#fff4e5cf')
        else:
            image(body,'[COMPLICATION.MONOCHROMATIC_IMAGE]',x=25,y=10,width=22,height=22,tintColor='#fff4e5cf')
            text(body,4,35,64,26,'[COMPLICATION.TEXT]',20)

def main():
    root=E.Element('WatchFace',width='450',height='450',clipShape='CIRCLE')
    metadata=node(root,'Metadata',key='CLOCK_TYPE',value='DIGITAL')
    config=node(root,'UserConfigurations')
    node(config,'BooleanConfiguration',id='modifiers',displayName='@string/modifiers',defaultValue='TRUE')
    fonts=node(root,'BitmapFonts');font=node(fonts,'BitmapFont',name='pixel')
    from make_assets import PIXELS
    for char,rows in PIXELS.items():
        node(font,'Character',name=char,resource=f'glyph_{ord(char)}',width=(len(rows[0])+1)*6,height=30)
    scene=node(root,'Scene',backgroundColor='#ff000000')
    active=node(scene,'Group',name='Active',x=0,y=0,width=450,height=450)
    hidden_in_ambient(active)
    image(active,'felt_crt',width=450,height=450)
    cards(active)
    for name,x,y,w,angle,fmt in [('score_blue',99,70,122,0,'h:mm'),('score_red',249,70,77,0,'ss')]:
        g=node(active,'Group',name=name,x=x,y=y,width=w,height=49,angle=angle)
        image(g,name,width=w,height=49)
        digital(g,8,11,w-13,32,fmt,30,color='#ff304c88' if name=='score_blue' else '#ff783e29')
        digital(g,5,8,w-13,32,fmt,30)
    image(active,'score_times',x=227,y=81,width=15,height=21)
    blind=node(active,'Group',name='BlindPeriod',x=336,y=70,width=44,height=44)
    condition(blind,[('[HOUR_0_23] < 12',lambda p:image(p,'blind_am',width=44,height=44))],
              lambda p:image(p,'blind_pm',width=44,height=44))
    tick=node(active,'PartAnimatedImage',x=270,y=8,width=50,height=65)
    node(tick,'AnimationController',play='ON_NEXT_SECOND',repeat='FALSE',loopCount=1,beforePlaying='HIDE',afterPlaying='HIDE')
    sequence=node(tick,'SequenceImages',frameRate=15,loopCount=1)
    for frame in range(10):node(sequence,'Image',resource=f'tick_{frame}')
    for config in DESIGN['complications']:complication(scene,config)
    ambient=node(scene,'Group',name='AlwaysOn',x=0,y=0,width=450,height=450,alpha=0)
    node(ambient,'Variant',mode='AMBIENT',target='alpha',value=255)
    digital(ambient,90,179,270,65,'h:mm',60)
    raw=RES/'raw';raw.mkdir(parents=True,exist_ok=True)
    target=raw/'watchface.xml'
    target.write_bytes(E.tostring(root,pretty_print=True,xml_declaration=True,encoding='UTF-8'))
    print(f'Generated {target.relative_to(ROOT)} ({target.stat().st_size//1024} KiB)')

if __name__=='__main__':main()
