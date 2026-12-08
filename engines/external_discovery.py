"""Optional read-only external CLI transports; reuse existing public search and cache engines."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import universal_discovery as u
from . import skill_discovery as original
from .common import require
from .bounded_capture import capture_bytes


def _run(name, args, env, runner=None):
    executable = shutil.which(name)
    require(executable is not None and Path(executable).is_absolute(),
            'Reviewed CLI is not installed in a trusted PATH')
    # Explicit runner injection is for a trusted caller/test; production is bounded.
    with tempfile.TemporaryDirectory(prefix='ape-discovery-') as cwd:
        if runner is None:
            raw = capture_bytes([executable, *args], cwd=cwd, env=env,
                                max_bytes=original.MAX_BYTES, timeout=30)
        else:
            result = runner([executable, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=30, check=False)
            require(result.returncode == 0, 'External search failed; no automatic retry or credential fallback')
            raw = result.stdout
        require(isinstance(raw, bytes) and len(raw) <= original.MAX_BYTES,
                'External search response exceeds byte budget')
    return raw.decode('utf-8')


def github_search_json(provider, path, runner=None):
    """Only the existing engine's bounded public repository-search endpoint is allowed."""
    require(provider == 'github' and isinstance(path, str) and len(path) <= 2048,
            'Only public GitHub repository search is supported')
    parsed = urlsplit(path)
    require(not parsed.scheme and not parsed.netloc and not parsed.fragment
            and parsed.path == 'search/repositories', 'Unsupported GitHub CLI endpoint')
    fields = parse_qs(parsed.query, strict_parsing=True)
    require(set(fields) == {'q', 'per_page', 'sort', 'order'}
            and all(len(v) == 1 for v in fields.values()), 'Unexpected search parameters')
    q = fields['q'][0]
    suffix = ' is:public archived:false'
    require(q.endswith(suffix), 'Public non-archived search is required')
    term = q[:-len(suffix)]
    if ' topic:' in term:
        term, topic = term.rsplit(' topic:', 1)
        require(topic in original.TOPICS, 'Unsupported skill topic')
    require(u.keywords(term) == term and fields['sort'] in (['updated'], ['stars'])
            and fields['order'] == ['desc'], 'Invalid search terms or ordering')
    limit = fields['per_page'][0]
    require(limit.isascii() and limit.isdecimal() and 1 <= int(limit) <= 30,
            'Invalid search limit')
    env = dict(os.environ, GH_PROMPT_DISABLED='1', GH_PAGER='cat', NO_COLOR='1')
    env.pop('GH_DEBUG', None)
    raw = _run('gh', ['api', '--hostname', 'github.com', '--method', 'GET', path], env, runner)
    data = json.loads(raw)
    require(isinstance(data, dict) and isinstance(data.get('items'), list)
            and len(data['items']) <= int(limit), 'Invalid GitHub search response')
    # Positive visibility evidence is necessary even when using authenticated gh.
    data['items'] = [row for row in data['items'] if isinstance(row, dict)
                     and row.get('visibility') == 'public' and row.get('private') is False]
    return data


def catalog_find(query, runner=None):
    """Run only an already installed reviewed Skills CLI's find subcommand."""
    query = u.keywords(query)
    # Avoid forwarding the caller's GitHub/npm tokens or unrelated environment values.
    env = {key: os.environ[key] for key in ('PATH', 'HOME', 'TMPDIR', 'PREFIX', 'SystemRoot')
           if key in os.environ}
    env.update(CI='1', NO_COLOR='1', TERM='dumb', DISABLE_TELEMETRY='1', DO_NOT_TRACK='1')
    raw = _run('skills', ['find', query], env, runner)
    # Plain untrusted catalog output, not parsed recommendations or source review.
    clean = ''.join(c for c in raw if c in '\n\t' or (ord(c) >= 32 and not 127 <= ord(c) <= 159))
    require(len(clean) <= 65536, 'Catalog output exceeds display budget')
    return {'status': 'CATALOG_OUTPUT_ONLY', 'provider': 'skills-sh', 'query': query,
            'checked_at': original.checked(), 'output': clean,
            'note': 'Unreviewed catalog output. Verify pinned source, license, permissions and compatibility. No installation performed.'}
