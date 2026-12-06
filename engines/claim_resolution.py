"""Conservative conflict triage for caller-supplied scoped evidence; no truth attestation."""
from .common import require, identifier
from .knowledge_awareness import source_metadata

def resolve(rows, now, days=7):
    require(isinstance(rows,list) and 1<=len(rows)<=200,"Expected 1..200 evidence rows")
    groups={}; seen=set()
    for row in rows:
        key=identifier(row["id"])
        require(key not in seen,"Duplicate evidence ID"); seen.add(key)
        for field in ("subject","scope","value","origin_group"):
            require(isinstance(row.get(field),str) and row[field].strip() and len(row[field])<=1000,"Explicit "+field+" required")
        require(row.get("authority") in ("PRIMARY","SECONDARY","UNKNOWN"),"Invalid authority")
        checked=source_metadata(row,now,days)
        entry={"id":key,"value":row["value"],"authority":row["authority"],"origin_group":row["origin_group"],
               "url":row["url"],"freshness":checked["freshness"],"revalidate":checked["revalidate"]}
        groups.setdefault((row["subject"],row["scope"]),[]).append(entry)
    output=[]
    for (subject,scope), evidence in groups.items():
        fresh=[x for x in evidence if x["freshness"]=="RECENT" and not x["revalidate"]]
        values={x["value"] for x in fresh}
        primary=[x for x in fresh if x["authority"]=="PRIMARY"]
        if not fresh:
            status="REVALIDATE"
        elif len(values)>1:
            status="CONFLICT_REVIEW"
        elif len({x["origin_group"] for x in fresh})<2:
            status="SINGLE_ORIGIN"
        elif not primary:
            status="PRIMARY_SOURCE_REQUIRED"
        else:
            status="CORROBORATED_METADATA"
        output.append({"subject":subject,"scope":scope,"status":status,"evidence":evidence,
                       "candidate_value":next(iter(values)) if len(values)==1 else None,
                       "independent_origin_groups_declared":len({x["origin_group"] for x in fresh})})
    return {"status":"METADATA_ONLY","groups":output,
            "note":"No truth, source authority or independence established by metadata; inspect source content, exact versions and actual behavior. Never resolve current contradictions by confidence alone."}
