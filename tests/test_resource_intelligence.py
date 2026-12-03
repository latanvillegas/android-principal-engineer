import datetime as dt
import unittest
from unittest.mock import patch
from engines import resource_intelligence as I

class IntelligenceTests(unittest.TestCase):
    def row(self,name,desc,**extra):
        return dict(full_name=name,html_url='https://github.com/'+name,description=desc,
                    visibility='public',private=False,**extra)

    def test_library_prioritizes_sdk_and_excludes_apps(self):
        rows=[self.row('demo/CoffeeApp','Android coffee ordering app',stargazers_count=10000),
              self.row('demo/compose-sdk','Android Compose SDK for Android apps',stargazers_count=3,
                       license={'spdx_id':'Apache-2.0'},pushed_at='2026-12-01T00:00:00Z'),
              self.row('demo/unknown','Android Compose',stargazers_count=99999)]
        calls=[]
        def fetch(p,route):
            calls.append(route)
            return {'items':rows,'total_count':3}
        r=I.ranked_search('github','android compose',2,'library',fetch,
                          now=dt.datetime(2026,12,3,tzinfo=dt.timezone.utc))
        self.assertEqual(len(calls),3)
        self.assertEqual(r['evaluated_count'],3)
        self.assertTrue(all('sort=stars' in route for route in calls))
        self.assertIn('per_page=6',calls[0])
        self.assertEqual(r['excluded_other_kind_count'],1)
        self.assertEqual([x['repository'] for x in r['candidates']],['demo/compose-sdk','demo/unknown'])
        c=r['candidates'][0]
        self.assertEqual(c['indicators']['license_status'],'METADATA_ONLY')
        self.assertEqual(c['indicators']['activity_hint'],'RECENT_90D')
        self.assertEqual(c['indicators']['maintenance_status'],'UNVERIFIED')
        self.assertEqual(r['candidates'][1]['kind_fit'],'UNKNOWN')

    def test_route_only_and_invalid(self):
        self.assertEqual(I.ranked_search('google-maven','android compose',kind='library')['status'],'ROUTE_REQUIRED')
        with self.assertRaises(ValueError):
            I.ranked_search('github','secret:foo')
        with self.assertRaises(ValueError):
            I.ranked_search('github','android',limit=31)

    def test_license_hash_evidence_not_approval(self):
        record={'status':'SOURCE_ONLY','content':'Permission is hereby granted, free of charge. THE SOFTWARE IS PROVIDED "AS IS"',
                'commit':'a'*40,'path':'LICENSE','blob_sha':'b'*40,'sha256':'c'*64}
        with patch.object(I.u,'inspect',return_value=record):
            r=I.license_evidence('github','demo/library','a'*40,'LICENSE','b'*40)
        self.assertEqual(r['text_fingerprints'],['MIT'])
        self.assertEqual(r['license_status'],'REVIEW_REQUIRED')
        with patch.object(I.u,'inspect') as inspect:
            with self.assertRaises(ValueError):
                I.license_evidence('github','demo/library','a'*40,'README.md','b'*40)
            inspect.assert_not_called()

    def test_metadata_missing_or_future_never_certifies_maintenance(self):
        now=dt.datetime(2026,12,3,tzinfo=dt.timezone.utc)
        info=I.indicators({'last_update':'2030-01-01T00:00:00Z','stars':True},{},now)
        self.assertIsNone(info['last_activity_days'])
        self.assertIsNone(info['stars'])
        self.assertEqual(info['license_status'],'UNKNOWN')
        self.assertEqual(info['maintenance_status'],'UNVERIFIED')

    def test_targeted_pool_recovers_relevant_sdk_and_deduplicates(self):
        from urllib.parse import parse_qs, urlsplit
        generic = self.row('example/noisy-app','Android media3 app',stargazers_count=9000)
        unrelated = self.row('example/compose-lib','Android Compose library',stargazers_count=99999)
        target = self.row('example/media3','Android Media3 playback SDK',topics=['media3'],stargazers_count=8)
        calls=[]
        def fetch(p,route):
            q=parse_qs(urlsplit(route).query)['q'][0]
            calls.append(q)
            rows=[generic,unrelated] if ' sdk ' not in q else [target,generic,unrelated]
            return {'items':rows,'total_count':len(rows)}
        r=I.ranked_search('github','android media3',5,'library',fetch)
        self.assertEqual(r['searched_queries'],['android media3','android media3 library','android media3 sdk'])
        self.assertEqual(len(calls),3)
        self.assertEqual([c['repository'] for c in r['candidates']],['example/media3'])
        self.assertEqual(r['evaluated_count'],3)
        self.assertEqual(r['excluded_irrelevant_count'],1)
        self.assertEqual(r['excluded_other_kind_count'],1)
        self.assertEqual(r['recommended_sources'][0]['provider'],'google-maven')

    def test_query_refinements_bounded(self):
        self.assertEqual(I.search_queries('android library','library'),['android library','android library sdk'])
        self.assertEqual(I.search_queries('x'*120,'sdk'),['x'*120])
        self.assertEqual(I.search_queries('android','any'),['android'])
