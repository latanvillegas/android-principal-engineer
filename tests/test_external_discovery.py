import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engines import external_discovery as E
from engines import resource_discovery as R
from engines import universal_discovery as U


class ExternalDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.path = 'search/repositories?' + urlencode({
            'q': 'android room is:public archived:false', 'per_page': 10,
            'sort': 'updated', 'order': 'desc'})

    def test_github_read_only_public_filter(self):
        data = {'items': [{'visibility': 'public', 'private': False},
                          {'visibility': 'private', 'private': True},
                          {'visibility': 'public', 'private': True},
                          {'private': False}]}
        with patch.object(E.shutil, 'which', return_value='/trusted/gh'), patch.object(
                E.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps(data).encode(), b'')) as run:
            result = E.github_search_json('github', self.path)
        self.assertEqual(result['items'], [data['items'][0]])
        self.assertEqual(run.call_args.args[0], ['/trusted/gh', 'api', '--hostname', 'github.com',
                                                 '--method', 'GET', self.path])
        self.assertEqual(run.call_args.kwargs['timeout'], 30)
        self.assertEqual(run.call_args.kwargs['env']['GH_PROMPT_DISABLED'], '1')

    def test_reject_unscoped_or_private_search(self):
        for path in ('repos/private/repo', 'https://example.com/search/repositories',
                     self.path.replace('is%3Apublic', 'is%3Aprivate'),
                     self.path + '&page=2'):
            with self.subTest(path=path), patch.object(E.subprocess, 'run') as run:
                with self.assertRaises(ValueError):
                    E.github_search_json('github', path)
                run.assert_not_called()

    def test_no_install_or_fallback_when_missing_or_failed(self):
        with patch.object(E.shutil, 'which', return_value=None), patch.object(E.subprocess, 'run') as run:
            with self.assertRaises(ValueError):
                E.catalog_find('android testing')
            run.assert_not_called()
        with patch.object(E.shutil, 'which', return_value='/trusted/gh'), patch.object(
                E.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, b'', b'secret')) as run:
            with self.assertRaisesRegex(ValueError, 'External search failed'):
                E.github_search_json('github', self.path)
            self.assertEqual(run.call_count, 1)

    def test_catalog_find_no_credentials_forwarded(self):
        with patch.dict(os.environ, {'GH_TOKEN':'secret', 'NPM_TOKEN':'secret'}), patch.object(
                E.shutil, 'which', return_value='/trusted/skills'), patch.object(
                E.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, b'example skill', b'')) as run:
            result = E.catalog_find('android testing')
        self.assertEqual(result['status'], 'CATALOG_OUTPUT_ONLY')
        self.assertEqual(run.call_args.args[0], ['/trusted/skills', 'find', 'android testing'])
        self.assertNotIn('GH_TOKEN', run.call_args.kwargs['env'])
        self.assertNotIn('NPM_TOKEN', run.call_args.kwargs['env'])
        self.assertEqual(run.call_args.kwargs['env']['DISABLE_TELEMETRY'], '1')
        self.assertEqual(result['output'], 'example skill')

    def test_catalog_rejects_unsafe_query(self):
        with patch.object(E.subprocess, 'run') as run:
            for query in ('--help', 'https://example.com', 'android; echo secret'):
                with self.subTest(query=query), self.assertRaises(ValueError):
                    E.catalog_find(query)
            run.assert_not_called()

    def test_reuse_search_and_metadata_cache(self):
        data = {'items': [{'visibility': 'public', 'private': False, 'full_name': 'example/android',
                          'html_url': 'https://github.com/example/android', 'description': 'Room library'}]}
        with patch.object(E.shutil, 'which', return_value='/trusted/gh'), patch.object(
                E.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps(data).encode(), b'')):
            result = R.search('github', 'android room', 10, 'library', fetch=E.github_search_json)
        self.assertEqual(result['status'], 'DISCOVERY_ONLY')
        self.assertEqual(result['candidates'][0]['repository'], 'example/android')
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'cache.json'
            U.cache_write(path, result)
            cached = U.cache_read(path, 'github', 'android room')
            self.assertEqual(cached['status'], 'CACHED_METADATA')
            self.assertEqual(cached['candidates'][0]['status'], 'UNREVIEWED_REPOSITORY')


if __name__ == '__main__':
    unittest.main()

class RankedTransportTests(unittest.TestCase):
    def test_stars_sort_is_bounded_public_search_only(self):
        path='search/repositories?'+urlencode({'q':'android media3 sdk is:public archived:false','per_page':30,'sort':'stars','order':'desc'})
        with patch.object(E.shutil,'which',return_value='/trusted/gh'), patch.object(E.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'{"items":[]}',b'')) as run:
            self.assertEqual(E.github_search_json('github',path)['items'],[])
            self.assertEqual(run.call_count,1)
            with self.assertRaises(ValueError):
                E.github_search_json('github',path.replace('sort=stars','sort=forks'))
            self.assertEqual(run.call_count,1)
