"""Conservative argv policy advisory; never executes the command being assessed."""
import re
from pathlib import PurePath
from .common import require

def assess(argv, ci=False):
    require(isinstance(argv,list) and argv and all(isinstance(x,str) and x and len(x)<=4096 and '\x00' not in x for x in argv),'Pass a nonempty argv array')
    name=argv[0].replace('\\','/').rsplit('/',1)[-1].lower().removesuffix('.exe').removesuffix('.bat')
    tokens=[x.lower() for x in argv[1:]]
    def result(status, reason): return {'status':status,'reason':reason,'note':'Advisory for exact argv only, not a shell sandbox, hook or authorization grant.'}
    if name in ('gradle','gradlew'):
        if any(re.search(r'debug|bundle|apks|xapk',t,re.I) for t in tokens): return result('BLOCK','Forbidden Android build variant or package format')
        if not ci: return result('BLOCK','Gradle execution outside GitHub Actions is not permitted by this guard')
        return result('REVIEW','CI Gradle graph and authorization must be independently verified')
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
