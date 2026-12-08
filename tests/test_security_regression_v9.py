"""Offline regression fixtures for security review findings (no external requests)."""
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

from engines import copy_review, design_extract, skill_lifecycle
from engines.safe_xml import parse_xml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'templates/native-kotlin/.github/release-tools'))
import release_apk
from scripts import security_engine


class SecurityRegressionV9(unittest.TestCase):
    def test_xml_encoding_and_namespace(self):
        valid = '<resources xmlns:x="urn:test"><string name="a">a &amp; <x:b>b</x:b> c</string></resources>'
        blocked = '<!DOCTYPE resources [<!ENTITY demo "fixture">]><resources><string name="a">&demo;</string></resources>'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'strings.xml'
            for encoding in ('utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be'):
                with self.subTest(encoding=encoding):
                    path.write_bytes(valid.encode(encoding))
                    self.assertIn(('string','a'), copy_review.resources(path))
                    self.assertEqual(parse_xml(path.read_bytes())[0][0].tag, '{urn:test}b')
                    path.write_bytes(blocked.encode(encoding))
                    with self.assertRaisesRegex(ValueError, 'DTD/entity'):
                        copy_review.resources(path)

    def test_xml_budgets_and_external_declaration(self):
        for raw, limits in ((b'<a><b><c/></b></a>', {'max_depth':2}),
                            (b'<a><b/><c/></a>', {'max_elements':2}),
                            (b'<a/>', {'max_bytes':3}),
                            (b'<!DOCTYPE a SYSTEM "file:///not-a-real-file"><a/>', {}),
                            (b'<a>', {})):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_xml(raw, **limits)

    def test_manifest_parser_and_shared_template(self):
        self.assertEqual((ROOT/'engines/safe_xml.py').read_bytes(),
                         (ROOT/'templates/native-kotlin/.github/release-tools/safe_xml.py').read_bytes())
        raw = '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.example.app" android:versionCode="1" android:versionName="1.0"><application/></manifest>'
        self.assertEqual(release_apk.verify_manifest(raw, 'com.example.app'), ('1','1.0'))
        with self.assertRaises(ValueError):
            release_apk.verify_manifest('<!DOCTYPE manifest>'+raw, 'com.example.app')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'AndroidManifest.xml'
            path.write_text('<!DOCTYPE manifest>'+raw)
            self.assertIn('AndroidManifest.xml', security_engine.scan(tmp)['unread'])

    def test_design_inventory_rejects_dtd(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'res/values'; folder.mkdir(parents=True)
            (folder/'bad.xml').write_text('<!DOCTYPE resources><resources/>')
            (folder/'good.xml').write_text('<resources><color name="primary">#123456</color></resources>')
            result = design_extract.inventory(tmp,'PRODUCTION')
            self.assertEqual(len(result['records']),1)
            self.assertEqual(len(result['skipped']),1)

    def test_redirect_blocked_before_following(self):
        def opener(handler):
            class FakeOpener:
                def open(self, request, timeout):
                    self_request = request
                    assert self_request.full_url == 'https://api.github.com/repos/example/test'
                    return handler.redirect_request(request, io.BytesIO(), 302, 'redirect', {}, 'https://example.invalid/')
            return FakeOpener()
        with patch.object(skill_lifecycle.urllib.request,'build_opener',side_effect=opener), \
             patch.object(skill_lifecycle.urllib.request,'urlopen') as direct:
            with self.assertRaisesRegex(ValueError,'Redirect blocked'):
                skill_lifecycle.github_json('repos/example/test')
            direct.assert_not_called()
        with self.assertRaises(ValueError):
            skill_lifecycle.github_json('https://example.invalid/')

    def test_yaml_safe_loader_rejects_object_tag(self):
        with self.assertRaises(ValueError):
            skill_lifecycle.metadata('---\nname: test\ndescription: !!python/object:example.Fixture {}\n---\n')
        self.assertEqual(skill_lifecycle.metadata('---\nname: test\ndescription: valid\n---\n')['name'],'test')
