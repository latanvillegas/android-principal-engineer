import base64
import hashlib
import unittest
from engines import skill_discovery as d

RAW=b'---\nname: android-test\ndescription: fixture\n---\n# Fixture\n'
BLOB=hashlib.sha1(b'blob '+str(len(RAW)).encode()+b'\0'+RAW, usedforsecurity=False).hexdigest()
COMMIT='a'*40
TREE='b'*40
PATH='skills/android-test/SKILL.md'
class DynamicDiscoveryTests(unittest.TestCase):
    def github(self,provider,path):
        self.assertEqual(provider,'github')
        if path.startswith('search/repositories?'):
            self.assertIn('topic%3Askills',path)
            return {'items':[{'full_name':'demo/skills','visibility':'public','private':False,'description':'Android tools','stargazers_count':5},{'full_name':'demo/private','visibility':'private','private':True}],'total_count':2}
        if '/commits/' in path: return {'sha':COMMIT,'commit':{'tree':{'sha':TREE}}}
        if '/git/trees/' in path: return {'tree':[{'type':'blob','mode':'100644','path':PATH,'sha':BLOB},{'type':'blob','mode':'120000','path':'bad/SKILL.md','sha':BLOB}],'truncated':False}
        if '/contents/' in path:
            self.assertIn('ref='+COMMIT,path)
            return {'type':'file','path':PATH,'sha':BLOB,'encoding':'base64','size':len(RAW),'content':base64.b64encode(RAW).decode()}
        return {'full_name':'demo/skills','visibility':'public','private':False,'default_branch':'main','license':{'spdx_id':'MIT'}}
    def gitlab(self,provider,path):
        self.assertEqual(provider,'gitlab')
        if path.startswith('projects?'):
            return [{'path_with_namespace':'demo/team/skills','visibility':'public','star_count':3}]
        if '/repository/commits/' in path: return {'id':COMMIT}
        if '/repository/tree?' in path:
            self.assertIn('ref='+COMMIT,path)
            return [{'type':'blob','mode':'100644','path':PATH,'id':BLOB}]
        if '/repository/files/' in path:
            return {'file_path':PATH,'commit_id':COMMIT,'blob_id':BLOB,'encoding':'base64','size':len(RAW),'content':base64.b64encode(RAW).decode(),'content_sha256':hashlib.sha256(RAW).hexdigest()}
        return {'id':123,'path_with_namespace':'demo/team/skills','visibility':'public','default_branch':'main'}
    def test_github_dynamic_discovery(self):
        r=d.search('github','android',fetch=self.github)
        self.assertEqual(len(r['candidates']),1)
        r=d.scan('github','demo/skills','android',self.github)
        self.assertEqual(r['matches'][0]['commit'],COMMIT)
        self.assertEqual(len(r['matches']),1)
        self.assertEqual(d.inspect('github','demo/skills',COMMIT,PATH,BLOB,self.github)['content'],RAW.decode())
    def test_gitlab_public_discovery(self):
        self.assertEqual(d.search('gitlab','skills',fetch=self.gitlab)['candidates'][0]['repository'],'demo/team/skills')
        self.assertFalse(d.scan('gitlab','demo/team/skills','android',self.gitlab)['partial'])
        self.assertEqual(d.inspect('gitlab','demo/team/skills',COMMIT,PATH,BLOB,self.gitlab)['status'],'SOURCE_ONLY')
    def test_fail_closed(self):
        for query in ('repo:private/x','https://x','abc\nsecret'):
            with self.assertRaises(ValueError): d.search('github',query,fetch=self.github)
        with self.assertRaises(ValueError): d.scan('github','../secret','android',self.github)
        with self.assertRaises(ValueError): d.inspect('github','demo/skills',COMMIT,'../SKILL.md',BLOB,self.github)
        with self.assertRaises(ValueError): d.inspect('github','demo/skills',COMMIT,PATH,'f'*40,self.github)
        with self.assertRaises(ValueError): d.scan('gitlab','demo/team/skills','android',lambda p,q:{'visibility':'private'})
    def test_profile_planning(self):
        for p in ('FAST','STANDARD','PRODUCTION','ENTERPRISE'):
            self.assertEqual(d.plan({'gap':'covered'},p)['action'],'REUSE_EXISTING')
            self.assertEqual(d.plan({'gap':'missing','keywords':'android room'},p)['status'],'PLAN_ONLY')
        self.assertEqual(d.plan({'gap':'covered','explicit_search':True,'keywords':'compose'},'FAST')['action'],'SEARCH_RELEVANT_PUBLIC_SOURCES')
    def test_gitlab_bounded_scan(self):
        def fake(provider,path):
            if '/repository/tree?' in path:
                return [{'type':'tree','path':str(i)} for i in range(100)]
            return self.gitlab(provider,path)
        result=d.scan('gitlab','demo/team/skills','android',fake)
        self.assertTrue(result['partial'])
        self.assertEqual(result['matches'],[])
