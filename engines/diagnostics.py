"""Classify common failures without echoing potentially sensitive log lines."""
import re
from .common import require,digest
RULES=[('SIGNING',r'keystore|signingconfig|apksigner|certificate mismatch','Verify production signer, protected environment and secret availability; never print secrets.'),('DEPENDENCY',r'could not resolve|could not find .*:|dependency verification|checksum mismatch','Inspect pinned coordinates, repository availability and verified dependency metadata.'),('SDK',r'sdk location not found|failed to find target|android sdk.*not found|ndk.*not installed','Verify installed SDK/NDK versions against project requirements.'),('JAVA_GRADLE',r'unsupported class file major version|requires java|minimum supported gradle','Check documented JDK, Gradle and AGP compatibility.'),('KOTLIN',r'compilation error|unresolved reference|type mismatch','Reproduce against the public contract; inspect exact source diagnostic in trusted logs.'),('R8',r'\br8\b.*(?:error|missing)|missing classes detected','Review missing dependencies and precise keep rules; do not disable R8.'),('TEST',r'there were failing tests|test.*failed|assertionerror','Identify failing behavior and correct root cause; retain regression test.'),('OOM',r'outofmemoryerror|java heap space|daemon disappeared','Inspect real runner memory and process evidence; adjust resources only if justified.'),('NETWORK',r'connection timed out|temporary failure in name resolution|http (?:429|503)|connection reset','Check service status and retry only after evidence of transient failure.'),('POLICY',r'forbidden task|debug.*(?:blocked|prohibited)|stale dispatch','Correct policy violation or reviewed commit; no alternate debug/local build.')]

def classify(text):
    require(isinstance(text,str) and 0<len(text)<=4*1024*1024,'Bounded nonempty log required')
    findings=[]
    for code,pattern,action in RULES:
        count=len(re.findall(pattern,text,re.I));
        if count: findings.append({'category':code,'matches':count,'next_check':action})
    return {'status':'HYPOTHESES_ONLY' if findings else 'UNKNOWN','log_sha256':digest(text.encode()),'hypotheses':findings,'note':'No raw log lines emitted. Diagnose with original authorized logs; no retry or fix is executed.'}
