import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts import security_engine as sec
from scripts.audit import inventory
from engines.common import digest


class SecurityV6(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project'
        self.root.mkdir()

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def rules(self):
        return {x['rule'] for x in sec.scan(self.root)['candidates']}

    def test_manifest(self):
        self.put('AndroidManifest.xml', '<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:debuggable="true" android:usesCleartextTraffic="true"><activity android:exported="true"/></application></manifest>')
        self.assertEqual(self.rules(), {'DEBUGGABLE', 'CLEARTEXT', 'EXPORTED_COMPONENT'})

    def test_manifest_invalid(self):
        self.put('AndroidManifest.xml', '<!DOCTYPE manifest [<!ENTITY a "x">]><manifest/>')
        self.assertIn('AndroidManifest.xml', sec.scan(self.root)['unread'])

    def test_manifest_false(self):
        self.put('AndroidManifest.xml', '<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:debuggable="false"/></manifest>')
        self.assertEqual(sec.scan(self.root)['status'], 'NO_CANDIDATES')

    def test_source_no_raw(self):
        self.put('Main.kt', 'web.addJavascriptInterface(x, "private_value")\nLog.d("tag", "secret_value")\ndb.rawQuery(q, args)')
        report = sec.scan(self.root)
        self.assertEqual(self.rules(), {'WEBVIEW_BRIDGE', 'LOG_REVIEW', 'SQL_RAW'})
        self.assertNotIn('secret_value', json.dumps(report))
        self.assertTrue(all(x['status'] == 'NEEDS_VALIDATION' for x in report['candidates']))

    def test_workflow(self):
        self.put('.github/workflows/test.yml', 'on:\n  pull_request_target:\npermissions: write-all\nsteps:\n  - uses: actions/checkout@v4\n  - uses: actions/checkout@' + 'a'*40 + '\n  - run: echo ${{ github.event.issue.title }}\n')
        result = sec.scan(self.root)['candidates']
        self.assertEqual({x['rule'] for x in result}, {'PR_TARGET', 'WRITE_ALL', 'UNPINNED_ACTION', 'EXPRESSION_REVIEW'})
        self.assertEqual(sum(x['rule'] == 'UNPINNED_ACTION' for x in result), 1)

    def test_regression(self):
        self.put('Main.kt', 'Log.d(x,y)')
        before = sec.scan(self.root)
        self.put('Main.kt', 'db.rawQuery(x,y)')
        out = sec.regression(before, sec.scan(self.root))
        self.assertEqual(out['increased'][0]['rule'], 'SQL_RAW')
        self.assertEqual(out['decreased'][0]['rule'], 'LOG_REVIEW')

    def test_evidence(self):
        path = self.put('log.txt', 'keystore secret=example_private\n')
        result = sec.evidence_summary(path)
        self.assertEqual(result['log_sha256'], digest(path.read_bytes()))
        self.assertNotIn('example_private', json.dumps(result))

    def test_symlink_log(self):
        target = self.put('log.txt', 'hello')
        link = self.root / 'link'; link.symlink_to(target)
        with self.assertRaises(ValueError): sec.evidence_summary(link)

    def test_gate_incomplete_and_stale(self):
        self.put('Main.kt', 'hello')
        ledger = inventory(self.root)
        self.assertEqual(sec.gate(ledger, [], self.root)['status'], 'BLOCK')
        self.put('Main.kt', 'changed')
        with self.assertRaises(ValueError): sec.gate(ledger, [], self.root)

    def test_gate_never_passes(self):
        ledger = inventory(self.root)
        for unit in ledger['units'].values(): unit.update(status='not_applicable', rationale='empty fixture')
        self.assertEqual(sec.gate(ledger, [], self.root)['status'], 'REVIEW')

    def test_bug_record(self):
        evidence = {}
        for key in ('baseline', 'cause', 'change', 'regression'):
            p = self.put(key, key)
            evidence[key] = {'path': key, 'sha256': digest(p.read_bytes())}
        record = {'id': 'BUG-1', 'state': 'verified', 'summary': 'Fixture', 'evidence': evidence}
        self.assertEqual(len(sec.bug_record(record, self.root)['evidence_digests']), 4)
        self.put('regression', 'altered')
        with self.assertRaises(ValueError): sec.bug_record(record, self.root)

    def test_bug_path(self):
        record = {'id': 'BUG-1', 'state': 'reproduced', 'summary': 'Fixture', 'evidence': {'baseline': {'path': '../outside', 'sha256': 'a'*64}}}
        with self.assertRaises(ValueError): sec.bug_record(record, self.root)

    def test_cli_output_inside_target(self):
        script = Path(sec.__file__)
        report = self.root / 'report.json'
        result = subprocess.run([sys.executable, str(script), 'scan', str(self.root), '--output', str(report)], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(report.exists())

    def test_tools(self):
        self.assertTrue(all(type(x) is bool for x in sec.tools()['tools'].values()))
