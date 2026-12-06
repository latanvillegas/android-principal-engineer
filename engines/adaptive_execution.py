"""Advisory checkpoints, resource budgets and recovery atop the existing DAG planner."""
from . import planning
from .common import require, identifier, digest, json_text, number
from .brand import profile_name
import re

STATES = {"PENDING", "PASS", "FAIL", "BLOCKED", "UNCERTAIN"}
DIMENSIONS = ("tokens", "seconds", "cost", "attempts")
CATEGORIES = {"read_only", "local_reversible", "external_write", "build", "publish"}

def scope_identity(scope):
    require(isinstance(scope, dict), "Expected scope")
    profile_name(scope["profile"])
    require(isinstance(scope.get("project"), str) and scope["project"].strip(), "Project identity required")
    require(isinstance(scope.get("revision"), str) and scope["revision"].strip(), "Revision required")
    require(scope.get("environment") in (None,"LOCAL","GITHUB ACTIONS","OTHER CI/CLOUD"), "Invalid environment")
    if scope.get("environment") == "OTHER CI/CLOUD":
        require(isinstance(scope.get("runner"), str) and scope["runner"].strip(), "Named runner required")
    require(isinstance(scope.get("permissions"), list) and all(isinstance(p,str) and p.strip() for p in scope["permissions"]), "Explicit permission inventory required")
    require(isinstance(scope.get("constraints"), list) and all(isinstance(p,str) and p.strip() for p in scope["constraints"]), "Explicit constraints required")
    require(isinstance(scope.get("acceptance"),str) and scope["acceptance"].strip(), "Acceptance required")
    return digest(json_text(scope).encode())

def capabilities(rows):
    require(isinstance(rows,list) and len(rows)<=200, "Invalid capability inventory")
    index={}
    for row in rows:
        key=identifier(row["id"])
        require(key not in index, "Duplicate capability")
        status=row["status"]
        require(status in ("OBSERVED","UNAVAILABLE","UNKNOWN"), "Invalid capability status")
        require(type(row["authorized"]) is bool, "Authorization must be explicit")
        if status=="OBSERVED":
            require(isinstance(row.get("evidence"),str) and row["evidence"].strip(), "Observed capability needs evidence locator")
        index[key]={"status":status,"authorized":row["authorized"],"usable":status=="OBSERVED" and row["authorized"]}
    return index

def checkpoint(data):
    scope=data["scope"]
    identity=scope_identity(scope)
    require(data.get("prior_scope_sha256",identity)==identity, "Scope changed; review authorization before new checkpoint")
    tasks=data["tasks"]
    limit=data.get("max_parallel",3)
    base=planning.schedule(tasks,limit)
    caps=capabilities(data.get("capabilities",[]))
    budget=data["budget"]
    require(isinstance(budget,dict) and set(budget)==set(DIMENSIONS), "All budget dimensions required")
    remaining={}
    for dim in DIMENSIONS:
        entry=budget[dim]
        cap=number(entry["limit"]); used=number(entry["used"])
        if dim in ("tokens","attempts"):
            require(type(entry["limit"]) is int and type(entry["used"]) is int,"Integer count required")
        remaining[dim]=max(0,cap-used)
    index={t["id"]:t for t in tasks}
    records=data.get("records",[])
    require(isinstance(records,list),"Record list required")
    states={}
    for row in records:
        key=identifier(row["id"]); state=row["state"]
        require(key in index and key not in states and state in STATES,"Invalid or duplicate checkpoint record")
        if state!="PENDING":
            require(isinstance(row.get("evidence_sha256"),str) and re.fullmatch("[a-f0-9]{64}",row["evidence_sha256"]), "Evidence digest required")
        states[key]=row
    actions={}
    runnable=[]
    for wave in base["waves"]:
        for key in wave:
            task=index[key]; row=states.get(key,{"state":"PENDING"}); state=row["state"]
            kind=task.get("operation")
            require(kind in CATEGORIES,"Explicit operation category required")
            needs=task.get("capabilities",[])
            require(isinstance(needs,list) and all(isinstance(x,str) for x in needs),"Invalid capability list")
            permission=task.get("permission")
            require(permission is None or isinstance(permission,str),"Invalid task permission")
            estimate=task.get("estimate")
            require(isinstance(estimate,dict) and set(estimate)==set(DIMENSIONS),"Task resource estimates required")
            for dim in DIMENSIONS:
                number(estimate[dim])
                if dim in ("tokens","attempts"):
                    require(type(estimate[dim]) is int,"Integer estimate required")
            if state=="PASS":
                action="RECORDED_PASS"
            elif state=="UNCERTAIN":
                action="RECONCILE_ONLY"
            elif state=="BLOCKED":
                action="REVIEW_BLOCKER"
            elif any(states.get(dep,{}).get("state")!="PASS" for dep in task["depends_on"]):
                action="WAIT_DEPENDENCIES"
            elif (kind in ("external_write","build","publish") and not permission) or (permission and permission not in scope["permissions"]):
                action="AUTHORIZATION_REQUIRED"
            elif any(not caps.get(c,{}).get("usable") for c in needs):
                action="CAPABILITY_REQUIRED"
            elif state=="FAIL" and (kind not in ("read_only","local_reversible") or row.get("retry_safe") is not True or not row.get("root_cause")):
                action="REVIEW_FAILURE"
            elif any(estimate[d]>remaining[d] or budget[d]["used"]>budget[d]["limit"] for d in DIMENSIONS):
                action="BUDGET_EXHAUSTED"
            else:
                action="RETRY_CANDIDATE" if state=="FAIL" else "READY_CANDIDATE"
                for dim in DIMENSIONS: remaining[dim]-=estimate[dim]
                runnable.append(key)
            actions[key]=action
    waves=[[k for k in w if k in runnable] for w in base["waves"]]
    return {"status":"ADVISORY_ONLY","scope_sha256":identity,"actions":actions,"candidate_waves":[w for w in waves if w],
            "remaining_after_estimates":remaining,"capabilities":caps,
            "note":"Declared checkpoints and estimates only. Verify actual evidence and permissions before execution; reconcile uncertain side effects, never auto-dispatch."}

def context_plan(items, budget):
    """Select reference locators, not text; required context is never silently truncated."""
    require(type(budget) is int and 0<=budget<=10_000_000,"Invalid token budget")
    require(isinstance(items,list) and len(items)<=1000,"Invalid context inventory")
    seen=set()
    for x in items:
        key=identifier(x["id"])
        require(key not in seen,"Duplicate context ID"); seen.add(key)
        require(type(x["required"]) is bool and type(x["tokens"]) is int and x["tokens"]>=0,"Invalid context estimate")
        require(type(x["priority"]) is int and 0<=x["priority"]<=100,"Invalid priority")
        require(isinstance(x["locator"],str) and x["locator"].strip(),"Locator required")
    required=[x for x in items if x["required"]]
    used=sum(x["tokens"] for x in required)
    if used>budget:
        return {"status":"REQUIRED_CONTEXT_EXCEEDS_BUDGET","selected":required,"deferred":[x for x in items if not x["required"]],"estimated_tokens":used}
    selected=list(required); deferred=[]
    for x in sorted((x for x in items if not x["required"]),key=lambda x:(-x["priority"],x["id"])):
        if used+x["tokens"]<=budget:
            selected.append(x); used+=x["tokens"]
        else: deferred.append(x)
    return {"status":"PLAN_ONLY","selected":selected,"deferred":deferred,"estimated_tokens":used,
            "note":"Caller-supplied estimates, not measured tokenizer counts; preserve all mandatory constraints."}
