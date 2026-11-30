"""Shared, testable card selection model, mirrored by WFF expressions and JS.

Use integer modular arithmetic rather than rand(): re-rendering or waking must
not re-roll a card. These are deterministic pseudo-random cosmetic choices.
"""
from datetime import datetime
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
DESIGN = json.loads((ROOT/'assets/design.json').read_text())
P = DESIGN['prime']

def random_word(event_minute, salt, channel):
    value = (event_minute + salt * 104729 + channel * 15485863) % P
    value = (value * 48271 + 12820163) % P
    return (value * 48271 + 12820163) % P

def event_minute(date, slot):
    minute = int(date.timestamp() // 60)
    if slot == 'hour': return minute-date.minute
    if slot == 'tens': return minute-date.minute % 10
    return minute

def select(date, index, chance=35, frequencies=None):
    slot=DESIGN['slots'][index]
    values=[date.hour % 12 or 12,date.minute//10,date.minute%10]
    value=values[index]
    event=event_minute(date,slot['id'])
    salt=slot['salt']
    if value==0:
        choice=random_word(event,salt,2) % len(DESIGN['zeroPool'])
        return {'value':0,'treatment':'standard','resource':'zero_'+DESIGN['zeroPool'][choice]}
    treatment='standard'
    candidate=DESIGN['treatments'][1+random_word(event,salt,1) % (len(DESIGN['treatments'])-1)]
    limit={'off':0,'rare':10,'normal':35,'frequent':70,'maximum':100}.get((frequencies or {}).get(candidate),chance)
    if random_word(event,salt,0) % 100 < limit:
        treatment=candidate
    return {'value':value,'treatment':treatment,'resource':f"card_{slot['suit']}_{value}_{treatment}"}

def hash_expression(event,salt,channel):
    value=f'(({event} + {salt*104729} + {channel*15485863}) % {P})'
    for _ in range(2):value=f'(({value} * 48271 + 12820163) % {P})'
    return value
