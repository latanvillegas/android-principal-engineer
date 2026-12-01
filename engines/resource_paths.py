"""Bounded text-resource path classification; no binary download or execution."""
import re
from pathlib import PurePosixPath
from .common import require

KINDS=('any','skill','repository','application','library','component','example','template','documentation','api','sdk','tool','issue','fix','test','pipeline','design','asset','dataset','legacy-project','license','source','dependency','standard','specification','tutorial','plugin','integration')
TEXT_EXT=set('.md .mdx .rst .txt .adoc .kt .kts .java .xml .gradle .toml .json .yaml .yml .properties .py .js .jsx .ts .tsx .css .scss .html .sql .dart .go .rs .c .h .cpp .hpp .cs .swift .sh .ps1 .bat .cmd .svg .csv .tsv .proto .graphql .gql .rb .php .m .mm .vue .svelte .dockerfile'.split())
TEXT_NAMES={'readme','license','licence','copying','notice','authors','changelog','dockerfile','makefile','gradlew','gemfile','rakefile','cargo.lock','package-lock.json','pnpm-lock.yaml','yarn.lock','pubspec.lock','go.mod','go.sum','jenkinsfile','cmakelists.txt','gradle.properties'}
BLOCK_DIRS={'.git','.gradle','.idea','.venv','node_modules','build','dist','vendor','secrets','credentials','__pycache__'}

def kind(value):
    require(value in KINDS,'Unsupported resource kind')
    return value

def path_value(value):
    require(isinstance(value,str) and 0<len(value)<=500 and '\\' not in value,'Invalid resource path')
    p=PurePosixPath(value)
    require(not p.is_absolute() and str(p)==value and all(re.fullmatch(r'[A-Za-z0-9_.+@ -]{1,120}',part) and part not in ('.','..') and part.casefold() not in BLOCK_DIRS for part in p.parts),'Unsafe resource path')
    name=p.name.casefold()
    require(not name.startswith('.env') and not re.search(r'(^|[._-])(secret|credentials|password|keystore|private[-_]?key)([._-]|$)',name),'Sensitive filename excluded')
    require(p.suffix.casefold() in TEXT_EXT or name in TEXT_NAMES or name.startswith(('license.','licence.','copying.','notice.','dockerfile.','makefile.')),'Only bounded text resources are supported')
    return value

def classify(value):
    p=PurePosixPath(value); name=p.name.casefold(); parts=[x.casefold() for x in p.parts]; ext=p.suffix.casefold()
    if name=='skill.md': return 'skill'
    if name.startswith(('license','licence','copying','notice')): return 'license'
    if any(x in parts for x in ('.github','workflows','.gitlab','pipelines')) or name in ('.gitlab-ci.yml','azure-pipelines.yml','bitbucket-pipelines.yml','jenkinsfile'): return 'pipeline'
    if any(x in parts for x in ('test','tests','androidtest','testfixtures')) or re.search(r'(test|spec)\.(kt|java|py|js|ts)$',name): return 'test'
    if any(x in parts for x in ('examples','example','samples','sample','demo','demos')): return 'example'
    if any(x in parts for x in ('templates','template','starters')): return 'template'
    if name in ('build.gradle','build.gradle.kts','settings.gradle','settings.gradle.kts','libs.versions.toml','pom.xml','package.json','pyproject.toml','requirements.txt','pubspec.yaml','cargo.toml','go.mod'): return 'dependency'
    if name in ('design.md','brand-tokens.json') or any(x in parts for x in ('design','design-system','tokens')): return 'design'
    if ext=='.svg': return 'asset'
    if ext in ('.csv','.tsv'): return 'dataset'
    if ext in ('.md','.mdx','.rst','.adoc','.txt') or name in ('readme','changelog'): return 'documentation'
    if ext in ('.proto','.graphql','.gql') or name.startswith(('openapi.','swagger.')): return 'api'
    return 'source'

def match(path,requested):
    kind(requested)
    try: path_value(path)
    except ValueError: return False
    observed=classify(path)
    if requested=='any': return True
    groups={
        'repository':KINDS,'application':('source','dependency','documentation','design','example'),
        'library':('source','dependency','documentation','api','example'),'component':('source','design','asset','example'),
        'sdk':('source','dependency','documentation','api','example'),'tool':('source','dependency','documentation','pipeline'),
        'fix':('source','test','documentation'),'legacy-project':KINDS,'standard':('documentation','api','license'),
        'specification':('documentation','api'),'tutorial':('documentation','example'),
        'plugin':('source','dependency','documentation','example'),'integration':('source','api','documentation','example','pipeline'),
    }
    return observed in groups.get(requested,(requested,))
