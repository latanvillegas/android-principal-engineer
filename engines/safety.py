"""Conservative argv policy advisory; never executes the command being assessed."""
import re
from pathlib import PurePath
from .common import require

def assess(argv, ci=False, artifact='release', enterprise=False):
    require(artifact in ('release','debug','aab'),'Unsupported artifact selection')
    require(isinstance(argv,list) and argv and all(isinstance(x,str) and x and len(x)<=4096 and '\x00' not in x for x in argv),'Pass a nonempty argv array')
    name=argv[0].replace('\\','/').rsplit('/',1)[-1].lower().removesuffix('.exe').removesuffix('.bat')
    tokens=[x.lower() for x in argv[1:]]
    def result(status, reason): return {'status':status,'reason':reason,'note':'Advisory for exact argv only, not a shell sandbox, hook or authorization grant.'}
    if name in ('gradle','gradlew'):
        debug = any(re.search(r'debug|androidtest',t,re.I) for t in tokens)
        bundle = any(re.search(r'bundle|\.aab(?:$|\b)',t,re.I) for t in tokens)
        alternate = any(re.search(r'apks|xapk',t,re.I) for t in tokens)
        if enterprise and (not ci or artifact != 'release'):
            return result('BLOCK','ENTERPRISE requires authorized CI and release APK')
        if alternate or (debug and artifact != 'debug') or (bundle and artifact != 'aab'):
            return result('BLOCK','Artifact format not explicitly selected')
        if debug and bundle:
            return result('BLOCK','Multiple Android artifact families requested')
        if artifact != 'release' and any(re.search(r'(?:^|:)(?:assemble|package)[a-z0-9]*release,'rmdir','del','erase','format','diskpart','dd','mkfs','shred','wipefs','truncate','mv','chmod','chown','sudo','su','doas'):
        return result('REVIEW','Potential destructive or privileged command; explicit scope and authorization required')
    if name in ('git',):
        if not tokens or tokens[0].startswith('-'): return result('REVIEW','Git global options require review')
        sub=tokens[0]
        if sub in ('reset','clean','push','checkout','switch','restore','rebase','merge','branch','tag','remote','config','commit','add','apply','am','cherry-pick','revert','stash','worktree','submodule'):
            return result('REVIEW','Git mutation requires verified scope and authorization')
        if sub in ('status','rev-parse','ls-files','ls-tree') and not any(x in ('--output','--exec','--config-env') or x.startswith('--output=') for x in tokens):
            return result('ALLOW_READ_ONLY','Known inspection command; use trusted Git and repository')
    if name in ('gh','curl','wget','ssh','scp','rsync','adb','python','python3','node','bash','sh','zsh','powershell','pwsh','cmd','npm','pnpm','yarn','docker','kubectl','java','keytool','apksigner'):
        return result('REVIEW','External execution, network, device or interpreter operation needs review')
    return result('REVIEW','Unrecognized operation; no implicit permission')
,t) for t in tokens):
            return result('BLOCK','Release APK task conflicts with selected alternate format')
        return result('REVIEW','Use a trusted checkout and independently verify selected task graph and applicable authorization')
    if name in ('rm','rmdir','del','erase','format','diskpart','dd','mkfs','shred','wipefs','truncate','mv','chmod','chown','sudo','su','doas'):
        return result('REVIEW','Potential destructive or privileged command; explicit scope and authorization required')
    if name in ('git',):
        if not tokens or tokens[0].startswith('-'): return result('REVIEW','Git global options require review')
        sub=tokens[0]
        if sub in ('reset','clean','push','checkout','switch','restore','rebase','merge','branch','tag','remote','config','commit','add','apply','am','cherry-pick','revert','stash','worktree','submodule'):
            return result('REVIEW','Git mutation requires verified scope and authorization')
        if sub in ('status','rev-parse','ls-files','ls-tree') and not any(x in ('--output','--exec','--config-env') or x.startswith('--output=') for x in tokens):
            return result('ALLOW_READ_ONLY','Known inspection command; use trusted Git and repository')
    if name in ('gh','curl','wget','ssh','scp','rsync','adb','python','python3','node','bash','sh','zsh','powershell','pwsh','cmd','npm','pnpm','yarn','docker','kubectl','java','keytool','apksigner'):
        return result('REVIEW','External execution, network, device or interpreter operation needs review')
    return result('REVIEW','Unrecognized operation; no implicit permission')
