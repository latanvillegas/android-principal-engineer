"""Aggregate cohort metrics and transparent cancellation-flow review."""
from .common import require, number
from .brand import profile_name
from .research import day, https_url

def count(value):
    require(type(value) is int and 0<=value<=10**12,'Nonnegative integer count required')
    return value

def ratio(n,d):
    return round(n/d,8) if d else None

def metrics(data,profile):
    profile=profile_name(profile)
    start=day(data['start']); end=day(data['end']); require(start<end,'Invalid observation period')
    https_url(data['source'])
    require(data.get('aggregate_only') is True,'Only aggregate nonpersonal records')
    cohort=count(data['starting_customers']); voluntary=count(data['voluntary_lost']); involuntary=count(data['involuntary_lost'])
    require(voluntary+involuntary<=cohort,'Losses must be distinct starting-cohort customers')
    failed=count(data['failed_payment_customers']); recovered=count(data['recovered_customers'])
    require(recovered<=failed,'Recovery must be subset of failed-payment cohort')
    offers=count(data['offers_shown']); accepted=count(data['offers_accepted']); require(accepted<=offers,'Acceptance exceeds offers')
    return {'status':'COMPUTED','profile':profile,'period':{'start':start,'end':end},'source':data['source'],
        'customer_churn':ratio(voluntary+involuntary,cohort),'voluntary_churn':ratio(voluntary,cohort),
        'involuntary_churn':ratio(involuntary,cohort),'payment_recovery':ratio(recovered,failed),
        'offer_acceptance':ratio(accepted,offers),
        'note':'Declared aggregate cohorts, ratios 0-1, null for zero denominator. No benchmark, prediction, personal scoring or verified causal effect.'}

def review(spec,profile):
    profile=profile_name(profile)
    controls=('visible_cancel_action','optional_survey','optional_offer','no_false_urgency',
              'clear_access_end_and_price','provider_supported_cancellation','confirmation',
              'consent_for_followup','no_unapproved_tracking')
    for key in controls: require(type(spec.get(key)) is bool,'Explicit cancellation control required: '+key)
    issues=[key for key in controls if not spec[key]]
    return {'status':'REVIEW' if issues else 'PASS_DECLARED_CONFIG','profile':profile,'issues':issues,
            'note':'Declared cancellation design only; test the real provider flow and current consumer law. No messages, offers, retries, tracking or subscription changes executed.'}
