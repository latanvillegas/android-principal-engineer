#!/usr/bin/env python3
"""Offline defensive review. Heuristics produce candidates, never confirmed vulnerabilities."""
import argparse
from collections import Counter
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.common import digest, json_text, read_json, require, write_new
from engines.diagnostics import classify
from scripts.audit import inventory, read_regular, validate

ANDROID = '{http://schemas.android.com/apk/res/android}'
RULES = (
    ('WEBVIEW_BRIDGE', r'\baddJavascriptInterface\s*\(', 'Review origin restrictions and exposed methods.'),
    ('WEBVIEW_JS', r'\bsetJavaScriptEnabled\s*\(\s*true\s*\)', 'Review trusted content and navigation.'),
    ('TLS_REVIEW', r'\bonReceivedSslError\b|\bHostnameVerifier\b|\bX509TrustManager\b', 'Review certificate and hostname verification.'),
    ('SQL_RAW', r'\b(?:rawQuery|execSQL)\s*\(', 'Review parameter binding and untrusted inputs.'),
    ('LOG_REVIEW', r'\bLog\.[vdiew]\s*\(', 'Review sensitive data in logs.'),
    ('CRYPTO_REVIEW', r'\b(?:MD5|SHA-1|AES/ECB)\b', 'Review cryptographic purpose and configuration.'),
)
WORKFLOW_RULES = (
    ('PR_TARGET', r'^\s*pull_request_target\s*:', 'Review untrusted checkout and secret access.'),
    ('WRITE_ALL', r'^\s*permissions\s*:\s*write-all\b', 'Prefer narrowly scoped job permissions.'),
    ('UNPINNED_ACTION', r'^\s*(?:-\s*)?uses\s*:\s*[\'"]?(?!\./|docker://)[\w./-]+@(?![a-fA-F0-9]{40}(?:\s|[\'"]|$))[^\s#\'"]+', 'Verify immutable action revision.'),
    ('EXPRESSION_REVIEW', r'\$\{\{\s*github\.event\.(?:issue|pull_request|comment|head_commit)\.', 'Review context: untrusted expressions must not enter shell code.'),
    ('REMOTE_SCRIPT', r'\b(?:curl|wget)\b[^\n]*\|\s*(?:ba)?sh\b', 'Review downloaded script integrity.'),
)
TOOLS = ('jadx', 'apktool', 'semgrep', 'gitleaks', 'osv-scanner', 'trivy', 'syft', 'actionlint', 'zizmor', 'shellcheck', 'apksigner')


def scan(root):
    root = Path(root).resolve(strict=True)
    ledger = inventory(root)
    findings, unread = [], dict(ledger['skipped'])
    def add(rule, path, line, advice):
        findings.append({'rule': rule, 'path': path, 'line': line, 'status': 'NEEDS_VALIDATION', 'review': advice})
    for path, meta in ledger['files'].items():
        p = Path(path)
        workflow = path.startswith('.github/workflows/') and p.suffix in ('.yaml', '.yml')
        manifest = p.name == 'AndroidManifest.xml'
        if not (workflow or manifest or p.suffix in ('.kt', '.java')):
            continue
        try:
            raw = read_regular(root / path)
            require(digest(raw) == meta['sha256'], 'Source changed')
            text = raw.decode('utf-8')
            require(len(raw) <= 2 * 1024 * 1024, 'Review size limit')
        except (ValueError, OSError, UnicodeError):
            unread[path] = 'unavailable or changed during review'
            continue
        if manifest:
            try:
                require(not re.search(r'<!\s*(?:DOCTYPE|ENTITY)', text, re.I), 'XML declarations prohibited')
                xml = ET.fromstring(text)
                for node in xml.iter():
                    if node.tag == 'application':
                        for attr, rule in (('debuggable', 'DEBUGGABLE'), ('testOnly', 'TEST_ONLY'), ('usesCleartextTraffic', 'CLEARTEXT'), ('allowBackup', 'BACKUP_REVIEW')):
                            if node.get(ANDROID + attr) == 'true':
                                add(rule, path, None, 'Review final merged manifest and production policy.')
                    if node.tag in ('activity', 'activity-alias', 'service', 'receiver', 'provider') and node.get(ANDROID + 'exported') == 'true':
                        add('EXPORTED_COMPONENT', path, None, 'Review caller authorization and effective permissions.')
            except (ET.ParseError, ValueError):
                unread[path] = 'manifest not parsed'
        else:
            for i, line in enumerate(text.splitlines(), 1):
                for rule, pattern, advice in WORKFLOW_RULES if workflow else RULES:
                    if re.search(pattern, line):
                        add(rule, path, i, advice)
    return {'status': 'REVIEW' if findings or unread else 'NO_CANDIDATES', 'snapshot': digest(json_text(ledger['files']).encode()), 'candidates': findings, 'unread': unread, 'scope': 'Manifest XML, Kotlin/Java and workflow text only; not a parser-based source or full security audit.'}


def regression(before, after):
    def counts(report):
        require(isinstance(report['candidates'], list), 'Invalid candidate report')
        return Counter((r['rule'], r['path']) for r in report['candidates'])
    old, new = counts(before), counts(after)
    def rows(values):
        return [{'rule': r, 'path': p, 'count': n} for (r, p), n in sorted(values.items())]
    return {'status': 'REVIEW', 'increased': rows(new - old), 'decreased': rows(old - new), 'unchanged_counts': rows(old & new), 'coverage_changed': before.get('unread') != after.get('unread'), 'note': 'Candidate count differences are not proof of new vulnerabilities or fixes.'}


def evidence_summary(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 4 * 1024 * 1024, 'Bounded regular log required')
    raw = read_regular(path)
    result = classify(raw.decode('utf-8', errors='replace') or 'empty')
    result['log_sha256'] = digest(raw)
    result['bytes'] = len(raw)
    result['note'] = 'Only allowlisted categories and counts are emitted. Original evidence remains private.'
    return result


def gate(ledger, findings, root):
    result = validate(ledger, findings, inventory(root))
    blockers = sum(r['verdict'] == 'needs_validation' or (r['verdict'] == 'confirmed' and r['severity'] in ('critical', 'high')) for r in findings)
    return {'status': 'BLOCK' if blockers or not result['coverage']['complete'] else 'REVIEW', 'blocking_records': blockers, 'records': result, 'note': 'Advisory only. Review all residual risks and independently authenticate evidence; existing release controller remains authoritative.'}


def bug_record(record, evidence_root):
    """Validate a manually maintained remediation record, not its factual claims."""
    root = Path(evidence_root).resolve(strict=True)
    stages = ('reported', 'reproduced', 'diagnosed', 'fixed', 'verified')
    state = record['state']
    require(state in stages, 'Unknown bug state')
    require(isinstance(record['id'], str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', record['id']), 'Invalid case ID')
    require(isinstance(record['summary'], str) and record['summary'].strip(), 'Summary required')
    required = ('baseline', 'cause', 'change', 'regression')[:stages.index(state)]
    verified = {}
    for kind in required:
        item = record['evidence'][kind]
        rel = Path(item['path'])
        require(not rel.is_absolute() and '..' not in rel.parts, 'Unsafe evidence path')
        file = root / rel
        require(file.resolve(strict=True).is_relative_to(root) and not any(p.is_symlink() for p in (file, *file.parents) if p != root and p.is_relative_to(root)), 'Unsafe evidence file')
        actual = digest(read_regular(file))
        require(actual == item['sha256'] and actual not in verified.values(), 'Evidence mismatch or duplication')
        verified[kind] = actual
    return {'status': 'REVIEW', 'case_id': record['id'], 'declared_state': state, 'evidence_digests': verified, 'note': 'Record consistency only. Inspect real baseline, root cause, change and regression results before accepting remediation.'}


def tools():
    return {'status': 'INVENTORY_ONLY', 'tools': {name: bool(shutil.which(name)) for name in TOOLS}, 'note': 'Presence is not trust or version verification. Nothing installed or executed.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest='command', required=True)
    a = s.add_parser('scan'); a.add_argument('root', type=Path); a.add_argument('--output', type=Path)
    a = s.add_parser('regression'); a.add_argument('before', type=Path); a.add_argument('after', type=Path)
    a = s.add_parser('evidence'); a.add_argument('log', type=Path)
    a = s.add_parser('gate'); a.add_argument('ledger', type=Path); a.add_argument('findings', type=Path); a.add_argument('root', type=Path)
    a = s.add_parser('bug'); a.add_argument('record', type=Path); a.add_argument('evidence_root', type=Path)
    s.add_parser('tools')
    a = p.parse_args()
    try:
        if a.command == 'scan':
            out = scan(a.root)
            if a.output:
                require(not a.output.resolve().is_relative_to(a.root.resolve()), 'Report must be outside target')
                write_new(a.output, json_text(out))
        elif a.command == 'regression': out = regression(read_json(a.before), read_json(a.after))
        elif a.command == 'evidence': out = evidence_summary(a.log)
        elif a.command == 'gate': out = gate(read_json(a.ledger), read_json(a.findings), a.root)
        elif a.command == 'bug': out = bug_record(read_json(a.record), a.evidence_root)
        else: out = tools()
        print(json_text(out), end='')
        return int(out['status'] in ('BLOCK', 'REVIEW'))
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        print('Security tool blocked: review scope, input and documented limits.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
