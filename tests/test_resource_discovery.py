import base64
import hashlib
import unittest
from engines import resource_discovery as r, resource_paths as p, universal_discovery as u

class ResourceTests(unittest.TestCase):
    def test_intent_routing(self):
        cases=[('general',['any'],'github'),('recreation',['application'],'github'),('repair',['fix'],'android-docs'),('implementation',['library'],'maven-central'),('skill',['skill'],'skills-sh'),('legacy',['legacy-project'],'sourceforge')]
        for profile in u.BUDGETS:
            for purpose,kinds,first in cases:
                plan=r.plan({'gap':'missing','keywords':'android audio','purpose':purpose,'kinds':kinds},profile)
                self.assertEqual(plan['sources'][0]['id'],first)
                self.assertEqual(plan['status'],'PLAN_ONLY')
                if purpose!='skill': self.assertFalse(any('SKILL.md' in x.get('web_query','') for x in plan['sources']))
            self.assertEqual(r.plan({'gap':'covered'},profile)['action'],'REUSE_EXISTING')
        self.assertEqual(r.plan({'gap':'missing','keywords':'flutter player','kinds':['library']},'FAST')['sources'][0]['id'],'flutter-docs')
        self.assertEqual(len(r.sources()['sources']),32)
    def test_general_search_no_skill_topic(self):
        def fake(provider,route):
            self.assertNotIn('topic%3A',route)
            return {'items':[],'total_count':0}
        self.assertEqual(r.search('github','android player',fetch=fake)['status'],'DISCOVERY_ONLY')
        def skill(provider,route):
            self.assertIn('topic%3Askills',route)
            return {'items':[],'total_count':0}
        self.assertEqual(r.search('github','android',kind='skill',fetch=skill)['status'],'DISCOVERY_ONLY')
        self.assertEqual(r.search('maven-central','media3')['status'],'ROUTE_REQUIRED')
    def test_resource_paths(self):
        for path,kind in [('app/src/Main.kt','source'),('README.md','documentation'),('LICENSE','license'),('build.gradle.kts','dependency'),('examples/Player.kt','example'),('.github/workflows/android.yml','pipeline'),('skills/x/SKILL.md','skill'),('tests/Test.kt','test')]:
            self.assertEqual(p.classify(p.path_value(path)),kind)
            self.assertTrue(p.match(path,'any'))
        for path in ('../Main.kt','/Main.kt','app/release.apk','secrets/data.json','.env.local','app/private-key.txt','app/build/Main.kt'):
            self.assertFalse(p.match(path,'any'))
        self.assertFalse(p.match('README.md','skill'))
    def test_general_pinned_source(self):
        raw=b'class Player {}'
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()
        commit,tree='a'*40,'b'*40
        path='app/Player.kt'
        for provider in ('github','gitlab','forgejo'):
            def fake(prov,route):
                if '/commits/' in route: return {'id':commit,'sha':commit,'commit':{'tree':{'sha':tree}}}
                if '/git/trees/' in route or '/repository/tree?' in route:
                    items=[{'type':'blob','mode':'100644','path':path,'sha':blob,'id':blob},
                           {'type':'blob','mode':'120000','path':'link.kt','sha':blob,'id':blob}]
                    return items if prov=='gitlab' else {'sha':tree,'truncated':False,'tree':items}
                if '/contents/' in route or '/repository/files/' in route:
                    return {'type':'file','mode':'100644','path':path,'file_path':path,'sha':blob,'blob_id':blob,'commit_id':commit,'encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}
                return {'id':42,'full_name':'demo/player','path_with_namespace':'demo/player','private':False,'visibility':'public','default_branch':'main'}
            result=u.scan(provider,'demo/player','player',fake,resource_kind='any')
            self.assertEqual(len(result['matches']),1)
            self.assertEqual(result['matches'][0]['kind'],'source')
            self.assertEqual(u.inspect(provider,'demo/player',commit,path,blob,fake,resource=True)['content'],raw.decode())
            with self.assertRaises(ValueError): u.inspect(provider,'demo/player',commit,path,'f'*40,fake,resource=True)
            with self.assertRaises(ValueError): u.inspect(provider,'demo/player',commit,path,blob,fake)
    def test_resource_ranking(self):
        rows=[{'provider':'github','url':'https://github.com/a/b','title':'Android Player','kind':'application'},{'provider':'github','url':'https://github.com/a/c','title':'Android Player','kind':'skill'}]
        self.assertEqual(u.normalize(rows,'Android Player','FAST','application')['candidates'][0]['kind'],'application')

    def test_official_resources_in_ranker(self):
        rows=[{'provider':'android-docs','url':'https://developer.android.com/media/media3','title':'Android Media3','kind':'documentation'},
              {'provider':'maven-central','url':'https://central.sonatype.com/artifact/androidx.media3/media3-exoplayer','title':'Media3','kind':'library'}]
        result=r.rank(rows,'Media3','STANDARD','documentation')
        self.assertEqual(result['distinct_count'],2)
        self.assertEqual(result['candidates'][0]['kind'],'documentation')
        with self.assertRaises(ValueError):
            r.canonical_url('android-docs','https://developer.android.com.evil.example/path')
