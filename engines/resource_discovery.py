"""Intent-aware technical resource discovery beyond skills. Planning is not execution."""
from . import universal_discovery as u
from . import resource_paths as paths
from .brand import profile_name
from .common import require

# Official and specialist web routes supplement the existing 18 for general tasks.
# These are scoped search destinations, not new HTTP/API implementations.
ADDITIONAL = {
    'android-docs': ('Android Developers','documentation','developer.android.com','https://developer.android.com/'),
    'kotlin-docs': ('Kotlin','documentation','kotlinlang.org','https://kotlinlang.org/docs/'),
    'gradle-docs': ('Gradle','documentation','docs.gradle.org','https://docs.gradle.org/'),
    'maven-central': ('Maven Central','package','central.sonatype.com','https://central.sonatype.com/'),
    'google-maven': ('Google Maven','package','maven.google.com','https://maven.google.com/'),
    'npm': ('npm','package','npmjs.com','https://www.npmjs.com/'),
    'pypi': ('PyPI','package','pypi.org','https://pypi.org/'),
    'flutter-docs': ('Flutter','documentation','docs.flutter.dev','https://docs.flutter.dev/'),
    'pub-dev': ('Dart packages','package','pub.dev','https://pub.dev/'),
    'react-native': ('React Native','documentation','reactnative.dev','https://reactnative.dev/'),
    'fdroid': ('F-Droid','application','f-droid.org','https://f-droid.org/'),
    'stackoverflow': ('Stack Overflow','community','stackoverflow.com','https://stackoverflow.com/'),
    'mdn': ('MDN Web Docs','documentation','developer.mozilla.org','https://developer.mozilla.org/'),
    'w3c': ('W3C','standard','w3.org','https://www.w3.org/'),
    'android-issues': ('Android Issue Tracker','community','issuetracker.google.com','https://issuetracker.google.com/'),
}
def sources():
    return {'status':'SOURCE_REGISTRY','sources':u.registry()['sources']+[
        {'id':key,'name':v[0],'category':v[1],'route':'web','scope':v[2],'site':v[3],'status':'POTENTIAL_SOURCE'}
        for key,v in ADDITIONAL.items()],
        'note':'General research routes. Existing web/connector access required for web sources; no new HTTP adapters or credentials.'}

def plan(spec,profile):
    profile=profile_name(profile)
    require(isinstance(spec,dict),'Expected research task')
    requested=spec.get('kinds',['any'])
    require(isinstance(requested,list) and 1<=len(requested)<=8,'Expected one to eight resource kinds')
    kinds=list(dict.fromkeys(paths.kind(k) for k in requested))
    # These categories express task intent, not an additional user selector.
    goal=spec.get('purpose','general')
    require(goal in ('general','skill','recreation','legacy','documentation','enterprise','repair','implementation','comparison','migration'),'Invalid task purpose')
    base_spec=dict(spec,purpose={'general':'recreation','repair':'recreation','implementation':'recreation','comparison':'recreation','migration':'recreation'}.get(goal,goal))
    base=u.plan(base_spec,profile)
    if base['action']=='REUSE_EXISTING':
        return dict(base,kinds=kinds,purpose=goal)
    q=base['keywords']; lower=q.casefold()
    choices={r['id']:r for r in base['sources']}
    for key,v in ADDITIONAL.items():
        choices[key]={'id':key,'name':v[0],'category':v[1],'route':'web','scope':v[2],'site':v[3]}
    only_skill=kinds==['skill'] or goal=='skill' and kinds==['any']
    if only_skill:
        preferred=['skills-sh','gitverse','github','gitlab']
    elif goal=='legacy' or 'legacy-project' in kinds:
        preferred=['sourceforge','github','gitlab','fdroid','codeberg']
    elif goal=='enterprise':
        preferred=list(spec.get('authorized_enterprise_sources',[]))+['gitlab-docs','github','gitlab']
    elif goal=='repair' or any(k in kinds for k in ('issue','fix')):
        preferred=['android-docs','android-issues','github','gitlab','stackoverflow']
    elif goal=='documentation' or any(k in kinds for k in ('documentation','api','standard','specification','tutorial')):
        preferred=['android-docs','kotlin-docs','gradle-docs','github','gitlab']
    elif any(k in kinds for k in ('library','dependency','sdk','plugin')):
        preferred=['maven-central','google-maven','android-docs','github','gitlab']
    elif goal=='recreation' or 'application' in kinds:
        preferred=['github','fdroid','gitlab','codeberg','sourceforge']
    else:
        preferred=['github','gitlab','android-docs','codeberg']
    # Match explicit ecosystem signals, not user identity or project secrets.
    if not only_skill:
        stack=[]
        for words,ids in [
            (('flutter','dart'),['flutter-docs','pub-dev']),
            (('react native','react-native'),['react-native','npm']),
            (('python','pypi'),['pypi']),
            (('javascript','typescript','nodejs','node.js','web'),['mdn','npm']),
            (('gradle',),['gradle-docs']),
            (('kotlin',),['kotlin-docs']),
        ]:
            if any(w in lower for w in words): stack+=ids
        if stack: preferred=stack+preferred
    if not only_skill and any('\u4e00'<=c<='\u9fff' for c in q):
        preferred=['gitee','gitcode','atomgit']+preferred
    if not only_skill and any('\u0400'<=c<='\u04ff' for c in q):
        preferred=['gitverse','sourcecraft','gitflic']+preferred
    order=list(dict.fromkeys(preferred+list(choices)))
    routes=[]
    for key in order:
        if key not in choices: continue
        row=dict(choices[key])
        if row['route']=='web':
            row['web_query']='site:'+row['scope']+' '+q+(' SKILL.md' if only_skill and row['category']!='catalog' else '')
        if row['route']=='api':
            row['topic']='skills' if only_skill and key=='github' else None
        routes.append(row)
    return dict(base,purpose=goal,kinds=kinds,sources=routes,
                note='Choose useful resource types from the actual user request, not only skills. Search bounded routes as needed; review source, rights, compatibility and evidence. No tools executed.')

def search(provider,query,limit=10,kind='any',fetch=None):
    paths.kind(kind)
    if provider in ADDITIONAL:
        require(type(limit) is int and 1<=limit<=30,'Invalid result limit')
        name,category,host,site=ADDITIONAL[provider]
        return {'status':'ROUTE_REQUIRED','provider':provider,'route':'web','site':site,'web_query':'site:'+host+' '+u.keywords(query),
                'note':'Use existing authorized web search; this is not a live result.'}
    return u.search(provider,query,limit,'skills' if kind=='skill' else None,fetch)


def canonical_url(provider,value):
    if provider not in ADDITIONAL:
        return u.canonical_url(provider,value)
    from urllib.parse import urlsplit, urlunsplit
    require(isinstance(value,str) and 1<=len(value)<=2048 and not any(c.isspace() or ord(c)<32 for c in value) and '\\' not in value,'Invalid result URL')
    parsed=urlsplit(value); host=parsed.hostname
    scope=ADDITIONAL[provider][2]
    require(parsed.scheme=='https' and host and (host==scope or host.endswith('.'+scope))
            and not parsed.username and not parsed.password and parsed.port in (None,443)
            and not parsed.query and not parsed.fragment and parsed.path not in ('','/')
            and '..' not in parsed.path.split('/'),'Expected canonical public source URL within selected provider')
    return urlunsplit(('https',host,parsed.path.rstrip('/'),'',''))

def rank(records,query,profile,preferred_kind=None):
    return u.normalize(records,query,profile,preferred_kind,url_resolver=canonical_url)
