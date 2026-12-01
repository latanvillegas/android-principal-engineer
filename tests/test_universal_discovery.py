import datetime
from pathlib import Path
import tempfile
import unittest
from engines import universal_discovery as u

class UniversalDiscoveryTests(unittest.TestCase):
    def test_all_sources_and_profiles(self):
        self.assertEqual(len(u.registry()['sources']),18)
        for profile in u.BUDGETS:
            r=u.plan({'gap':'missing','keywords':'android compose'},profile)
            self.assertEqual(r['sources'][0]['id'],'skills-sh')
            self.assertNotIn('azure-devops',[x['id'] for x in r['sources']])
            self.assertEqual(u.plan({'gap':'covered'},profile)['action'],'REUSE_EXISTING')
        self.assertEqual(u.plan({'gap':'missing','keywords':'旧版 Android'},'FAST')['sources'][0]['id'],'gitee')
        self.assertEqual(u.plan({'gap':'missing','keywords':'Android','purpose':'legacy'},'STANDARD')['sources'][0]['id'],'sourceforge')
        self.assertEqual(u.plan({'gap':'missing','keywords':'pipeline','purpose':'enterprise','authorized_enterprise_sources':['bitbucket']},'ENTERPRISE')['sources'][0]['id'],'bitbucket')
    def test_forge_and_gitee_search(self):
        for provider in ('gitea','forgejo','codeberg','gitee'):
            host=u.SOURCES[provider][4]
            def fake(p,path):
                self.assertEqual(p,provider)
                self.assertIn('q=Android',path)
                rows=[{'full_name':'demo/skills','private':False,'html_url':'https://'+host+'/demo/skills'},
                      {'full_name':'demo/private','private':True,'html_url':'https://'+host+'/demo/private'},
                      {'full_name':'demo/unknown','html_url':'https://'+host+'/demo/unknown'}]
                return rows if p=='gitee' else {'ok':True,'data':rows}
            result=u.search(provider,'Android',fetch=fake)
            self.assertEqual(len(result['candidates']),1)
            self.assertEqual(result['status'],'DISCOVERY_ONLY')
    def test_routes_not_fake_api(self):
        for provider in ('skills-sh','gitverse','sourcecraft','gitflic','gitcode','atomgit','sourceforge','gitlab-docs','azure-devops','bitbucket','aliyun-codeup','coding-net'):
            def fail(*args): self.fail('must not call an unimplemented API')
            self.assertEqual(u.search(provider,'android',fetch=fail)['status'],'ROUTE_REQUIRED')
    def test_ranking_dedup_and_scope(self):
        records=[{'provider':'github','url':'https://github.com/a/b/','title':'Android Compose','kind':'skill','blob_sha':'a'*40},
                 {'provider':'github','url':'https://github.com/a/b','title':'Android'},
                 {'provider':'github','url':'https://github.com/a/b','title':'Android Compose','kind':'skill'},
                 {'provider':'gitlab','url':'https://gitlab.com/c/d','title':'Android Compose','kind':'skill','blob_sha':'a'*40}]
        r=u.normalize(records,'Android Compose','STANDARD')
        self.assertEqual(r['distinct_count'],3)
        self.assertEqual(len(r['possible_mirrors']),1)
        with self.assertRaises(ValueError): u.canonical_url('github','https://github.com.evil.example/a/b')
        with self.assertRaises(ValueError): u.canonical_url('github','https://github.com/a/b?token=secret')
        with self.assertRaises(ValueError): u.keywords('repo:private/a')
    def test_cache_freshness(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'cache.json'
            stamp=datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc)
            result={'status':'DISCOVERY_ONLY','provider':'github','query':'android','checked_at':stamp.isoformat(),
                    'candidates':[{'repository':'a/b','url':'https://github.com/a/b','description':'Example','secret':'not retained'}]}
            u.cache_write(path,result)
            self.assertNotIn('secret',path.read_text())
            self.assertEqual(u.cache_read(path,'github','android',now=stamp)['status'],'CACHED_METADATA')
            self.assertEqual(u.cache_read(path,'github','android',now=stamp+datetime.timedelta(hours=2))['status'],'CACHE_EXPIRED')
            with self.assertRaises(ValueError): u.cache_read(path,'github','compose',now=stamp)
            with self.assertRaises(FileExistsError): u.cache_write(path,result)
