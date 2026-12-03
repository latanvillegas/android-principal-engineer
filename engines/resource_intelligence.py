"""Bounded repository classification and evidence-aware ranking (not a security verdict)."""
import datetime as dt
import math
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from . import resource_discovery as resources, universal_discovery as u
from . import resource_paths
from .common import require

KINDS = ('application', 'library', 'sdk', 'skill', 'tool', 'plugin', 'template', 'example', 'documentation')
PATTERNS = {
    'application': r'\b(?:app|application|player|client)\b',
    'library': r'\b(?:library|libraries|lib|component|components|framework|aar)\b',
    'sdk': r'\b(?:sdk|software development kit)\b',
    'skill': r'\b(?:skills?|skill\.md|agent skills)\b',
    'tool': r'\b(?:cli|tool|toolkit|utility)\b',
    'plugin': r'\b(?:plugin|extension)\b',
    'template': r'\b(?:template|starter|boilerplate)\b',
    'example': r'\b(?:sample|example|demo|tutorial)\b',
    'documentation': r'\b(?:docs|documentation|guide)\b',
}

def words(text):
    return set(re.findall(r'[^\W_]+', text.casefold(), re.UNICODE))

def bounded_text(value, n=500):
    return value[:n] if isinstance(value, str) else ''

def count(value):
    return value if type(value) is int and value >= 0 else None

def date(value):
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        return parsed.astimezone(dt.timezone.utc) if parsed.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None

def classify(candidate, metadata):
    """Metadata hints only; names, topics and descriptions cannot verify an artifact."""
    name = candidate['repository'].rsplit('/', 1)[-1]
    name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name).casefold().replace('-', ' ').replace('_', ' ')
    topics = metadata.get('topics', metadata.get('tag_list', []))
    topics = ' '.join(bounded_text(t, 80).replace('-', ' ').replace('_', ' ')
                      for t in topics[:30] if isinstance(t, str)) if isinstance(topics, list) else ''
    description = bounded_text(candidate.get('description')).casefold()
    scores = {}
    for kind, pattern in PATTERNS.items():
        score = (4 if re.search(pattern, name) else 0) + (3 if re.search(pattern, topics.casefold()) else 0)
        if re.search(pattern, description):
            score += 2
        scores[kind] = score
    # Descriptions such as "SDK for Android apps" must not become application matches.
    if scores['sdk'] or scores['library']:
        if scores['application'] <= 2 and re.search(r'\b(?:sdk|library|libraries|framework)\b', description):
            scores['application'] = 0
    best = max(scores.values())
    guesses = sorted(k for k, v in scores.items() if v >= 2 and v >= best - 1)
    return {'kinds': guesses, 'confidence': 'METADATA_HINT' if guesses else 'UNKNOWN',
            'signals': {k: scores[k] for k in guesses}}

def indicators(candidate, meta, now):
    updated = date(candidate.get('last_update'))
    created = date(meta.get('created_at'))
    age = (now - updated).days if updated and updated <= now else None
    lifetime = (now - created).days if created and created <= now else None
    activity = ('UNKNOWN' if age is None else 'RECENT_90D' if age <= 90 else
                'WITHIN_YEAR' if age <= 365 else 'OLDER_THAN_YEAR')
    license_meta = meta.get('license')
    hint = license_meta.get('spdx_id') if isinstance(license_meta, dict) else candidate.get('license_hint')
    hint = hint if isinstance(hint, str) and re.fullmatch(r'[A-Za-z0-9.+-]{1,80}', hint) and hint not in ('NOASSERTION','NONE','OTHER') else None
    stars = count(candidate.get('stars'))
    forks = count(meta.get('forks_count', meta.get('forks')))
    return {'last_activity_days': age, 'repository_age_days': lifetime,
            'activity_hint': activity, 'stars': stars, 'forks': forks,
            'license_hint': hint, 'license_status': 'METADATA_ONLY' if hint else 'UNKNOWN',
            'release_history': 'NOT_CHECKED', 'vulnerabilities': 'NOT_CHECKED',
            'maintenance_status': 'UNVERIFIED'}

# Typed refinements are fixed generic keywords, never user-supplied API operators.
REFINEMENTS = {
    'library': ('library', 'sdk'), 'sdk': ('sdk', 'library'),
    'application': ('app',), 'tool': ('cli',), 'plugin': ('plugin',),
    'template': ('template',), 'example': ('sample',),
    'documentation': ('documentation',), 'skill': ('agent skills',),
}
BROAD = {'android', 'jetpack', 'kotlin', 'java', 'library', 'libraries', 'sdk', 'app', 'application'}

def search_queries(query, kind):
    terms = words(query)
    result = [query]
    for suffix in REFINEMENTS.get(kind, ()):
        if not words(suffix) <= terms and len(query) + len(suffix) + 1 <= 120:
            result.append(u.keywords(query + ' ' + suffix))
    return list(dict.fromkeys(result))[:3]

def topic_words(meta):
    topics = meta.get('topics', meta.get('tag_list', []))
    return words(' '.join(bounded_text(t, 80) for t in topics[:30])) if isinstance(topics, list) else set()

def ranked_search(provider, query, limit=10, kind='any', fetch=None, *, now=None):
    require(type(limit) is int and 1 <= limit <= 30, 'Invalid result limit')
    resource_paths.kind(kind)
    query = u.keywords(query)
    now = now or dt.datetime.now(dt.timezone.utc)
    raw = {}
    transport = fetch or u.fetch_json
    def collect(p, route):
        data = transport(p, route)
        rows = data.get('items', data.get('data', [])) if isinstance(data, dict) else data
        if isinstance(rows, list):
            for row in rows[:30]:
                if isinstance(row, dict):
                    name = row.get('full_name', row.get('path_with_namespace'))
                    if isinstance(name, str):
                        raw[name.casefold()] = row
        return data
    # Broaden the candidate pool before ranking. GitHub's most-recent ordering
    # alone overrepresents fresh personal applications. Stars are retrieval
    # diversity, not an acceptance threshold. Other providers retain their
    # established search transport. One request per distinct query, at most 3.
    def fetch_ranked(p, route):
        if p == 'github':
            parsed = urlsplit(route)
            if parsed.path == 'search/repositories':
                fields = parse_qs(parsed.query, strict_parsing=True)
                fields['sort'] = ['stars']
                route = parsed.path + '?' + urlencode(fields, doseq=True)
        return collect(p, route)

    queries = search_queries(query, kind)
    budget = min(30, max(limit, limit * 3))
    result = resources.search(provider, queries[0], budget, kind, fetch_ranked)
    if result['status'] != 'DISCOVERY_ONLY':
        return result
    combined = {c['repository'].casefold(): c for c in result['candidates']}
    partial = result.get('partial', False)
    for term in queries[1:]:
        # Do not silently change credentials, retry a failing API or claim
        # incomplete searches succeeded. Existing CLI handles transport errors.
        extra = resources.search(provider, term, budget, kind, fetch_ranked)
        require(extra['status'] == 'DISCOVERY_ONLY', 'Unexpected ranked search route')
        partial = partial or extra.get('partial', False)
        for c in extra['candidates']:
            combined.setdefault(c['repository'].casefold(), c)
    terms = words(query)
    specific = terms - BROAD or terms
    compatible = {'library': {'library', 'sdk'}, 'sdk': {'sdk', 'library'}}
    match_kinds = compatible.get(kind, {kind})
    ranked = []
    excluded = 0
    irrelevant = 0
    for candidate in combined.values():
        meta = raw.get(candidate['repository'].casefold(), {})
        guess = classify(candidate, meta)
        observed = set(guess['kinds'])
        fit = ('NOT_REQUESTED' if kind not in KINDS else 'MATCH_HINT' if observed & match_kinds
               else 'OTHER_KIND_HINT' if observed else 'UNKNOWN')
        if fit == 'OTHER_KIND_HINT':
            excluded += 1
            continue
        evidence = indicators(candidate, meta, now)
        title = words(candidate['repository'])
        topics = topic_words(meta)
        description = words(bounded_text(candidate.get('description')))
        observed_terms = title | topics | description
        if not specific & observed_terms:
            irrelevant += 1
            continue
        overlap = len(terms & observed_terms)
        relevance = round(overlap / max(1, len(terms)), 4)
        specific_fit = len(specific & observed_terms) / len(specific)
        title_topic_fit = len(specific & (title | topics)) / len(specific)
        # Match and lexical relevance dominate; popularity is bounded and a tie-breaker only.
        popularity = min(5, math.log10(1 + (evidence['stars'] or 0)))
        rank = (specific_fit, fit == 'MATCH_HINT', relevance, title_topic_fit,
                evidence['activity_hint'] == 'RECENT_90D', popularity)
        ranked.append((rank, dict(candidate, classification=guess, kind_fit=fit,
                                  indicators=evidence, relevance=relevance)))
    ranked.sort(key=lambda pair: tuple(-float(x) for x in pair[0]) + (pair[1]['repository'].casefold(),))
    result.update(candidates=[c for _, c in ranked[:limit]], requested_kind=kind,
                  ranking='METADATA_HEURISTIC', evaluated_count=len(combined),
                  searched_queries=queries, request_budget=len(queries),
                  excluded_other_kind_count=excluded, excluded_irrelevant_count=irrelevant,
                  partial=bool(partial or len(ranked)>limit),
                  recommended_sources=([{'provider':'google-maven','query':query},{'provider':'android-docs','query':query}] if kind in ('library','sdk','dependency') and 'android' in terms else []),
                  note='Bounded metadata-only classification and ranking. Unknown types remain candidates; inferred mismatches are excluded. No security, maintenance, license or compatibility approval. Inspect pinned source and license before reuse.')
    return result

def license_evidence(provider, repo, commit, path, blob_sha, fetch=None):
    require(resource_paths.classify(resource_paths.path_value(path)) == 'license',
            'Choose an actual license or notice path from a pinned scan')
    found = u.inspect(provider, repo, commit, path, blob_sha, fetch, resource=True)
    require(found.get('status') == 'SOURCE_ONLY' and isinstance(found.get('content'), str),
            'No verified license text returned')
    text = ' '.join(found['content'].casefold().split())
    fingerprints = [
        ('Apache-2.0', ('apache license', 'version 2.0', 'limitations under the license')),
        ('MIT', ('permission is hereby granted, free of charge', 'the software is provided "as is"')),
        ('GPL-family', ('gnu general public license', 'free software foundation')),
        ('BSD-family', ('redistribution and use in source and binary forms', 'this software is provided')),
        ('MPL-2.0', ('mozilla public license', '2.0')),
    ]
    hints = [name for name, phrases in fingerprints if all(p in text for p in phrases)]
    return {'status': 'PINNED_LICENSE_TEXT', 'provider': provider, 'repository': repo,
            'commit': found['commit'], 'path': found['path'], 'blob_sha': found['blob_sha'],
            'sha256': found['sha256'], 'text_fingerprints': hints,
            'license_status': 'REVIEW_REQUIRED',
            'note': 'Text fingerprints are not SPDX validation or a legal grant. Read full license, exceptions, notices and dependencies. Missing fingerprint does not prove missing license.'}
