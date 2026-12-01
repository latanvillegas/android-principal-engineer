"""Offline billing design review and synthetic snapshot replay. No payment API calls."""
from .common import require, identifier, digest, json_text
from .brand import profile_name
from .research import https_url, day

PROVIDERS=('stripe','google-play','other','none')
STATES=('pending','active','grace','on-hold','paused','expired','revoked')
COMMON=('server_verification','idempotency','ownership_check','no_client_secrets',
        'refund_and_revocation','restore_and_reconcile','isolated_test_environment',
        'server_authoritative_entitlements')
STRIPE=('webhook_signature_raw_body','webhook_deduplication','reconcile_out_of_order',
        'restricted_server_keys','no_fulfillment_from_redirect')
PLAY=('verify_purchase_token','acknowledge_when_required','handle_rtdn','reconcile_play_api')

def review(spec,profile):
    profile=profile_name(profile)
    channel=spec['channel']; goods=spec['goods']; provider=spec['provider']
    require(channel in ('google-play','direct-apk','other-store','web'),'Unknown channel')
    require(goods in ('digital','physical','mixed','none'),'Unknown goods class')
    require(provider in PROVIDERS,'Unknown provider')
    issues=[]; required=[]
    if goods=='none':
        require(provider=='none','No payment provider expected for nonpayment app')
    else:
        require(provider!='none','Payment provider required for paid product')
        required.extend(COMMON)
        if provider=='stripe': required.extend(STRIPE)
        if provider=='google-play': required.extend(PLAY)
        if channel=='google-play':
            if goods=='physical' and provider=='google-play':
                issues.append('Google Play Billing is not the route for ordinary physical goods/services')
            if goods in ('digital','mixed') and provider!='google-play':
                exception=spec.get('policy_exception')
                if not isinstance(exception,dict):
                    issues.append('Play digital/mixed payment requires current applicable alternative-billing policy evidence')
                else:
                    https_url(exception['source']); day(exception['checked'])
                    require(isinstance(exception.get('region'),str) and exception['region'].strip(),'Region required')
                    # Evidence is a claim, not verified entitlement to an exception.
                    issues.append('Alternative route needs independent verification of eligibility, enrollment, SKU and region')
        if channel!='google-play' and provider=='google-play':
            issues.append('Verify distribution and provider compatibility')
    checks=spec.get('checks',{}); require(isinstance(checks,dict),'Expected controls mapping')
    for key,value in checks.items(): require(type(value) is bool,'Control declarations must be boolean')
    for key in required:
        if checks.get(key) is not True: issues.append('Unverified control: '+key)
    return {'status':'REVIEW' if issues else 'PASS_DECLARED_CONFIG','profile':profile,'required':required,
            'issues':issues,'note':'Declared design controls only; check current platform policy, country and merchant eligibility, official SDK/API, server implementation and sandbox evidence. Not payment authorization or compliance certification.'}

def simulate(events,profile):
    """Replay synthetic authoritative reconciled snapshots, NOT raw provider events."""
    profile=profile_name(profile)
    require(isinstance(events,list) and 1<=len(events)<=10000,'Expected synthetic snapshots')
    seen={}; subscriptions={}; results=[]
    for event in events:
        require(event.get('synthetic') is True,'Synthetic fixtures only')
        eid=identifier(event['id']); sid=identifier(event['subscription'])
        owner=identifier(event['owner']); provider=event['provider']
        require(provider in ('stripe','google-play','other'),'Unknown provider')
        revision=event['revision']; require(type(revision) is int and 0<=revision<=10**15,'Invalid reconciled revision')
        state=event['state']; require(state in STATES,'Unknown state')
        auto=event['auto_renew']; require(type(auto) is bool,'Explicit auto-renew required')
        key=(provider,sid)
        snapshot={'provider':provider,'subscription':sid,'owner':owner,'revision':revision,'state':state,'auto_renew':auto}
        fingerprint=digest(json_text(snapshot).encode())
        event_key=(provider,eid)
        if event_key in seen:
            require(seen[event_key]==fingerprint,'Conflicting duplicate event')
            results.append({'id':eid,'outcome':'DUPLICATE'}); continue
        seen[event_key]=fingerprint
        old=subscriptions.get(key)
        if old:
            require(old['owner']==owner,'Ownership conflict')
            if revision<old['revision']:
                results.append({'id':eid,'outcome':'STALE'}); continue
            if revision==old['revision']:
                require(snapshot==old,'Conflicting reconciled revision')
                results.append({'id':eid,'outcome':'UNCHANGED'}); continue
        subscriptions[key]=snapshot
        results.append({'id':eid,'outcome':'APPLIED'})
    return {'status':'SIMULATION_ONLY','profile':profile,'events':results,'snapshots':list(subscriptions.values()),
            'note':'Synthetic reconciled server revisions only, not raw webhook ordering or entitlement decisions. Cancellation intent (auto_renew=false) is separate from expiry. Production must authenticate events, fetch authoritative provider state, transact and enforce access server-side.'}
