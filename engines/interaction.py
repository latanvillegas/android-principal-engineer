"""Optional motion review: interruption, feedback and declared seam continuity."""
import math
from .common import require, number
from .motion import audit


def review(items):
    baseline = audit(items)
    for item, result in zip(items, baseline['animations']):
        for key in ('interruptible','immediate_feedback','reduced_motion_alternative'):
            require(type(item.get(key)) is bool, 'Explicit interaction flags required: '+key)
        if not item['interruptible'] and item['frequency']!='intro':
            result['flags'].append('Review interruption and gesture cancellation')
        if not item['immediate_feedback']:
            result['flags'].append('Review delayed input feedback')
        if not item['essential'] and not item['reduced_motion_alternative']:
            result['flags'].append('Provide reduced-motion alternative')
        if 'seam' in item:
            require(item['frequency']=='intro','Cinematic seam review is scoped to introductory/media motion')
            seam = item['seam']
            a,b = seam['exit_velocity'],seam['entry_velocity']
            require(isinstance(a,list) and isinstance(b,list) and len(a)==len(b)==2,'Expected 2D velocity vectors')
            for v in a+b: number(v,-100000,100000)
            na,nb = math.hypot(*a),math.hypot(*b)
            if not na or not nb or sum(x*y for x,y in zip(a,b))/(na*nb)<0.95 or abs(na-nb)/max(na,nb)>0.15:
                result['flags'].append('Review declared seam direction or speed discontinuity')
    baseline['status']='REVIEW' if any(r['flags'] for r in baseline['animations']) else 'PASS_DECLARED_CONFIG'
    baseline['note']='Declared motion heuristics only; no Compose runtime, frame timing or rendered seam verification.'
    return baseline
