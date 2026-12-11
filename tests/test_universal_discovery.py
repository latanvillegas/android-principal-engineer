import datetime
import base64
import hashlib
from pathlib import Path
import tempfile
import unittest
from engines import universal_discovery as u

class UniversalDiscoveryTests(unittest.TestCase):
    def test_all_sources_and_profiles(self):
        self.assertEqual(len(u.registry()['sources']),17)
        for profile in u.BUDGETS:
            r=u.plan({'gap':'missing','keywords':'android compose'},profile)
            self.assertEqual(r['sources'][0]['id'],'skills-sh')
            self.assertNotIn('azure-devops',[x['id'] for x in r['sources']])
            self.assertEqual(u.plan({'gap':'covered'},profile)['action'],'REUSE_EXISTING')
        self.assertEqual(u.plan({'gap':'missing','keywords':'旧版 Android'},'FAST')['sources'][0]['id'],'gitee')
        self.assertEqual(u.plan({'gap':'missing','keywords':'Android','purpose':'legacy'},'STANDARD')['sources'][0]['id'],'sourceforge')
        self.assertEqual(u.plan({'gap':'missing','keywords':'pipeline','purpose':'enterprise','authorized_enterprise_sources':['bitbucket']},'ENTERPRISE')['sources'][0]['id'],'bitbucket')
    def test_forge_and_gitee_search(self):
        for provider in ('gitea','forgejo','gitee'):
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
    def test_forge_filters_before_pagination_and_defense_in_depth(self):
        from urllib.parse import parse_qs, urlsplit
        for provider in u.FORGE:
            host=u.SOURCES[provider][4]
            def fake(p,path):
                self.assertEqual(p,provider)
                fields=parse_qs(urlsplit(path).query)
                for key,value in {'private':'false','is_private':'false','archived':'false',
                                  'mode':'source','sort':'stars','order':'desc',
                                  'limit':'5','page':'1'}.items():
                    self.assertEqual(fields[key],[value])
                public={'full_name':'demo/original','private':False,
                        'html_url':'https://'+host+'/demo/original','stars_count':27}
                return {'ok':True,'data':[public,dict(public,private=True),
                            dict(public,fork=True),dict(public,archived=True),
                            dict(public,internal=True)]}
            result=u.search(provider,'tea',limit=5,fetch=fake)
            self.assertEqual(len(result['candidates']),1)
            self.assertEqual(result['candidates'][0]['stars'],27)
            self.assertTrue(result['partial'])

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

    def test_forge_pinned_inspection(self):
        raw=b'---\nname: demo\ndescription: Fixture\n---\n'
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()
        commit,tree='a'*40,'b'*40
        path='skills/android/SKILL.md'
        for provider in u.FORGE:
            def fake(p,route):
                self.assertEqual(p,provider)
                if '/git/commits/' in route:
                    return {'sha':commit,'commit':{'tree':{'sha':tree}}}
                if '/git/trees/' in route:
                    return {'sha':tree,'truncated':False,'tree':[
                        {'path':path,'type':'blob','mode':'100644','sha':blob},
                        {'path':'symlink/SKILL.md','type':'blob','mode':'120000','sha':blob}]}
                if '/contents/' in route:
                    self.assertIn('ref='+commit,route)
                    return {'path':path,'type':'file','sha':blob,'encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}
                return {'full_name':'demo/skills','private':False,'default_branch':'main'}
            found=u.scan(provider,'demo/skills','android',fake)
            self.assertEqual(len(found['matches']),1)
            self.assertEqual(found['matches'][0]['commit'],commit)
            self.assertEqual(u.inspect(provider,'demo/skills',commit,path,blob,fake)['content'],raw.decode())
            with self.assertRaises(ValueError):
                u.inspect(provider,'demo/skills',commit,path,'f'*40,fake)
    def test_gitee_named_public_repository(self):
        raw=b'# Example README\n'
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()
        commit,tree='a'*40,'b'*40
        calls=[]
        def fake(provider,route):
            self.assertEqual(provider,'gitee')
            calls.append(route)
            if '/commits/' in route:
                return {'sha':commit}
            if '/git/trees/' in route:
                self.assertIn(commit+'?recursive=1',route)
                return {'sha':tree,'truncated':False,'tree':[
                    {'path':'README.md','type':'blob','mode':'100644','sha':blob},
                    {'path':'unsafe/README.md','type':'blob','mode':'120000','sha':blob}]}
            if '/contents/' in route:
                self.assertIn('ref='+commit,route)
                return {'path':'README.md','type':'file','sha':blob,'encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}
            self.assertEqual(route,'repos/demo/project')
            return {'full_name':'demo/project','private':False,'public':True,'default_branch':'master'}
        found=u.scan('gitee','demo/project','README',fake,resource_kind='documentation')
        self.assertEqual(len(found['matches']),1)
        self.assertEqual(found['commit'],commit)
        self.assertEqual(u.inspect('gitee','demo/project',commit,'README.md',blob,fake,resource=True)['content'],raw.decode())
        self.assertFalse(any('search' in route for route in calls))
        with self.assertRaises(ValueError):
            u.inspect('gitee','demo/project',commit,'README.md','f'*40,fake,resource=True)
        with self.assertRaises(ValueError):
            u.gitee_context('demo/project',lambda *_:{'full_name':'demo/project','private':False})
        with self.assertRaises(ValueError):
            u.gitee_context('demo/project',lambda *_:{'full_name':'demo/project','private':True,'public':True})

    def test_multilingual_and_budget(self):
        def fake(provider,path):
            self.assertIn('%E5%AE%89%E5%8D%93',path)
            return {'items':[],'total_count':0}
        self.assertEqual(u.search('github','安卓',fetch=fake)['candidates'],[])
        self.assertEqual(u.plan({'gap':'missing','keywords':'Android'},'FAST')['provider_budget'],2)
        self.assertEqual(u.plan({'gap':'missing','keywords':'Android'},'ENTERPRISE')['provider_budget'],5)


class ObservedProviderRoutingTests(unittest.TestCase):
    def test_unverified_api_not_automatic(self):
        plan=u.plan({'gap':'missing','keywords':'Android'},'STANDARD')
        by_id={x['id']:x for x in plan['sources']}
        self.assertEqual(by_id['gitee']['route'],'web')
        self.assertNotIn('codeberg',by_id)
        self.assertNotIn('codeberg',u.SOURCES)
        with self.assertRaises(ValueError):
            u.entry('codeberg')
        from unittest.mock import patch
        with patch.object(u,'build_opener') as opener:
            with self.assertRaises(ValueError):
                u.fetch_json('codeberg','repos/example/repository')
            opener.assert_not_called()
        with self.assertRaises(ValueError):
            u.search('codeberg','Android',fetch=lambda *_: self.fail('Removed provider must not be queried'))
        with self.assertRaises(ValueError):
            u.scan('codeberg','demo/project','README',fetch=lambda *_: self.fail('Removed provider must not be queried'))
