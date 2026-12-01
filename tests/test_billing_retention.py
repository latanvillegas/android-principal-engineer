import unittest
from engines import billing, retention

class BillingRetentionTests(unittest.TestCase):
    def test_play_policy_and_all_profiles(self):
        spec={'channel':'google-play','goods':'digital','provider':'stripe','checks':{k:True for k in billing.COMMON+billing.STRIPE}}
        for profile in ('FAST','STANDARD','PRODUCTION','ENTERPRISE'):
            self.assertEqual(billing.review(spec,profile)['status'],'REVIEW')
        spec.update(provider='google-play',checks={k:True for k in billing.COMMON+billing.PLAY})
        self.assertEqual(billing.review(spec,'FAST')['status'],'PASS_DECLARED_CONFIG')
        spec['checks']['no_client_secrets']=False
        self.assertEqual(billing.review(spec,'FAST')['status'],'REVIEW')
    def test_synthetic_snapshots(self):
        x={'synthetic':True,'id':'EventA','subscription':'Sub','owner':'Owner','provider':'stripe','revision':1,'state':'active','auto_renew':True}
        newer=dict(x,id='EventB',revision=3,auto_renew=False)
        older=dict(x,id='EventC',revision=2,state='paused')
        r=billing.simulate([x,newer,older,newer],'STANDARD')
        self.assertEqual([e['outcome'] for e in r['events']],['APPLIED','APPLIED','STALE','DUPLICATE'])
        self.assertEqual(r['snapshots'][0]['state'],'active')
        self.assertFalse(r['snapshots'][0]['auto_renew'])
        with self.assertRaises(ValueError): billing.simulate([x,dict(x,state='revoked')],'FAST')
        with self.assertRaises(ValueError): billing.simulate([x,dict(newer,owner='Other')],'FAST')
        with self.assertRaises(ValueError): billing.simulate([dict(x,synthetic=False)],'FAST')
    def test_metrics_unknown_and_counts(self):
        spec={'start':'2026-11-01','end':'2026-12-01','source':'https://example.org/cohort',
              'aggregate_only':True,'starting_customers':100,'voluntary_lost':3,'involuntary_lost':2,
              'failed_payment_customers':0,'recovered_customers':0,'offers_shown':10,'offers_accepted':2}
        r=retention.metrics(spec,'FAST')
        self.assertEqual(r['customer_churn'],0.05)
        self.assertIsNone(r['payment_recovery'])
        with self.assertRaises(ValueError): retention.metrics(dict(spec,voluntary_lost=101),'STANDARD')
    def test_cancellation_review(self):
        keys=('visible_cancel_action','optional_survey','optional_offer','no_false_urgency',
              'clear_access_end_and_price','provider_supported_cancellation','confirmation',
              'consent_for_followup','no_unapproved_tracking')
        spec={k:True for k in keys}
        self.assertEqual(retention.review(spec,'FAST')['status'],'PASS_DECLARED_CONFIG')
        spec['visible_cancel_action']=False
        self.assertEqual(retention.review(spec,'ENTERPRISE')['status'],'REVIEW')
