"""Review declared motion specifications; runtime jank needs real device evidence."""
from .common import require,number,identifier

def audit(items):
    require(isinstance(items,list) and items,'Nonempty motion list required')
    results=[]; seen=set()
    for i in items:
        name=identifier(i['id']); require(name not in seen,'Duplicate animation'); seen.add(name)
        duration=number(i['duration_ms'],0,10000); curve=i['curve']; require(isinstance(curve,list) and len(curve)==4,'Cubic Bezier control points required')
        for n in curve: number(n,-4,4)
        require(0<=curve[0]<=1 and 0<=curve[2]<=1,'Invalid timing curve x coordinates')
        require(i['frequency'] in ('frequent','occasional','intro'),'Unknown frequency')
        require(type(i['respects_system_scale']) is bool and type(i['essential']) is bool,'Explicit motion accessibility flags required')
        flags=[]
        if duration>300 and i['frequency']=='frequent': flags.append('Review slow frequent transition')
        if duration>0 and not i['respects_system_scale']: flags.append('System animation scale not respected')
        if i['frequency']=='frequent' and (curve[1]<0 or curve[3]>1): flags.append('Review overshoot in frequent interaction')
        results.append({'id':name,'flags':flags})
    return {'status':'REVIEW' if any(x['flags'] for x in results) else 'PASS_DECLARED_CONFIG','animations':results,'note':'Heuristic declared-config review, not frame timing or source inspection.'}
