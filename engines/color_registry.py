"""Reviewed local capability metadata. Never infer future API or build availability."""
import datetime
import json
import re
from pathlib import Path
from .common import require, digest

REGISTRY_PATH = Path(__file__).with_name('color_capabilities.json')
CHANNELS = ('stable', 'beta', 'canary', 'unknown')
POLICIES = {
    'stable': 'production-candidate',
    'beta': 'experimental-testing-only',
    'canary': 'research-only',
    'unknown': 'conservative-detection-only',
}
IMPLEMENTATIONS = {'bounded-static-parser', 'explicit-decoding', 'lexical-detection',
                   'offline-image-analysis', 'static-inventory'}


def _api(value):
    require(type(value) is int and value >= 1, 'Expected a positive Android API level')
    return value


def parse_api(value):
    """Parse CLI major or major.minor without floating-point version arithmetic."""
    require(isinstance(value, str) and len(value) <= 32
            and re.fullmatch(r'[1-9][0-9]*(?:\.[0-9]+)?', value),
            'Expected Android API major or major.minor')
    parts = value.split('.')
    if len(parts) == 1:
        return _api(int(parts[0]))
    major, minor = map(int, parts)
    return (_api(major), _minor(minor))


def _minor(value):
    require(type(value) is int and 0 <= value < 100000, 'Invalid Android minor API level')
    return value


def _source(value):
    require(isinstance(value, str) and len(value) <= 512 and value.startswith('https://'),
            'Expected HTTPS evidence reference')


def _unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, 'Duplicate registry key')
        obj[key] = value
    return obj


class Registry:
    """Strict, versioned declarative data; no code, network or plugin execution."""
    def __init__(self, raw):
        require(isinstance(raw, bytes) and 0 < len(raw) <= 256 * 1024, 'Registry byte budget exceeded')
        data = json.loads(raw, object_pairs_hook=_unique_pairs)
        fields = {'schema_version', 'revision', 'reviewed_on', 'releases', 'spaces', 'capabilities'}
        require(isinstance(data, dict) and type(data.get('schema_version')) is int
                and data['schema_version'] in (1, 2), 'Unsupported registry schema version')
        version = data['schema_version']
        require(set(data) == fields | ({'minor_releases'} if version == 2 else set()), 'Invalid registry schema')
        require(isinstance(data['revision'], str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}\.[1-9][0-9]*', data['revision']), 'Invalid registry revision')
        require(isinstance(data['reviewed_on'], str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', data['reviewed_on']), 'Invalid review date')
        datetime.date.fromisoformat(data['reviewed_on'])
        require(data['revision'].split('.')[0] == data['reviewed_on'], 'Registry revision/date mismatch')
        releases = data['releases']
        require(isinstance(releases, list) and 0 < len(releases) <= 256, 'Invalid release inventory')
        previous = 0
        for row in releases:
            require(isinstance(row, dict) and set(row) == {'min_api', 'max_api', 'channel', 'source'}, 'Invalid release record')
            lo, hi = _api(row['min_api']), _api(row['max_api'])
            require(previous < lo <= hi and row['channel'] in CHANNELS, 'Overlapping, unsorted or invalid release range')
            _source(row['source'])
            previous = hi
        stable = [r['max_api'] for r in releases if r['channel'] == 'stable']
        require(stable, 'No reviewed stable release')
        self.default_api = max(stable)
        self.releases = releases
        self.minor_releases = {}
        minors = data.get('minor_releases', [])
        require(isinstance(minors, list) and len(minors) <= 256, 'Invalid minor release inventory')
        for row in minors:
            require(isinstance(row, dict) and set(row) == {'api','minor','channel','source'}, 'Invalid minor release record')
            major, minor = _api(row['api']), _minor(row['minor'])
            parent = self._release(major)
            require(major >= 36 and minor > 0 and (major, minor) not in self.minor_releases
                    and parent is not None and row['channel'] in CHANNELS
                    and CHANNELS.index(row['channel']) >= CHANNELS.index(parent['channel']),
                    'Invalid, duplicate or promoted minor release')
            _source(row['source'])
            self.minor_releases[(major, minor)] = row
        self.spaces = {}
        names = set()
        require(isinstance(data['spaces'], list) and 0 < len(data['spaces']) <= 64, 'Invalid color-space inventory')
        for row in data['spaces']:
            require(isinstance(row, dict) and set(row) == {'id','name','min_api','transfer','model','source'}, 'Invalid color-space record')
            i, name = row['id'], row['name']
            require(type(i) is int and 0 <= i < 64 and i not in self.spaces, 'Duplicate or invalid packed color-space ID')
            require(isinstance(name, str) and re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', name) and name not in names, 'Duplicate or invalid space name')
            require(row['model'] in ('RGB', 'XYZ', 'Lab') and isinstance(row['transfer'], str) and re.fullmatch(r'[a-z0-9.-]{1,40}', row['transfer']), 'Invalid space metadata')
            _api(row['min_api']); _source(row['source'])
            require(self._release(row['min_api']) is not None, 'Space API is not registered')
            self.spaces[i] = row
            names.add(name)
        self.capabilities = {}
        require(isinstance(data['capabilities'], list) and 0 < len(data['capabilities']) <= 256, 'Invalid capabilities inventory')
        for row in data['capabilities']:
            required = {'id','min_api','implementation','source'}
            require(isinstance(row, dict) and (set(row) == required
                    or (version == 2 and set(row) == required | {'min_minor'})), 'Invalid capability record')
            key = row['id']
            require(isinstance(key, str) and re.fullmatch(r'[a-z][a-z0-9-]{0,79}', key) and key not in self.capabilities, 'Duplicate or invalid capability ID')
            require(isinstance(row['implementation'], str) and row['implementation'] in IMPLEMENTATIONS, 'Unknown implementation classification')
            if row['min_api'] is not None:
                _api(row['min_api'])
                require(self._release(row['min_api']) is not None, 'Capability API is not registered')
            if 'min_minor' in row:
                minor = _minor(row['min_minor'])
                require(minor > 0 and (row['min_api'], minor) in self.minor_releases,
                        'Capability minor API is not registered')
            _source(row['source'])
            self.capabilities[key] = row
        self.metadata = {'schema_version': version, 'revision': data['revision'], 'reviewed_on': data['reviewed_on'], 'sha256': digest(raw)}

    def _release(self, api):
        return next((r for r in self.releases if r['min_api'] <= api <= r['max_api']), None)

    def context(self, api=None, channel=None):
        api_basis = 'latest-reviewed-stable-default' if api is None else 'caller-selected-target'
        minor = None
        if isinstance(api, tuple):
            require(len(api) == 2, 'Expected major/minor pair')
            api, minor = _api(api[0]), _minor(api[1])
        else:
            api = self.default_api if api is None else _api(api)
        require(minor is None or minor == 0 or api >= 36, 'Minor SDK levels require API 36+')
        require(channel is None or channel in CHANNELS, 'Invalid release channel')
        row = self.minor_releases.get((api, minor)) if minor else self._release(api)
        recorded = row['channel'] if row else 'unknown'
        # A build's channel is not determined by its API number. Overrides can
        # only make the reviewed policy more restrictive; never promote it.
        order = {c: i for i, c in enumerate(CHANNELS)}
        effective = recorded if channel is None else max((recorded, channel), key=order.__getitem__)
        return {'api': api, 'api_minor': minor, 'api_version': str(api) if minor is None else f'{api}.{minor}',
                'api_basis': api_basis, 'registered_channel': recorded, 'requested_channel': channel,
                'effective_channel': effective, 'policy': POLICIES[effective],
                'production_candidate': effective == 'stable', 'runtime_availability': 'not_verified',
                'channel_basis': 'reviewed-api-baseline; actual build channel not verified',
                'release_source': row['source'] if row else None, 'registry': dict(self.metadata)}

    def availability(self, min_api, context, min_minor=0):
        if min_api is None:
            return 'not-api-scoped'
        target_api, target_minor = context['api'], context.get('api_minor')
        if target_api < min_api:
            return 'requires-newer-api'
        if target_api == min_api and min_minor:
            if target_minor is None:
                return 'requires-minor-api-verification'
            if target_minor < min_minor:
                return 'requires-newer-api'
        if context['effective_channel'] == 'unknown':
            return 'known-baseline-unverified-on-target'
        if context['effective_channel'] in ('beta', 'canary'):
            return 'preview-unverified-on-target'
        # A future registry can contain preview-only additions. Do not call
        # those stable merely because a later API number was registered.
        introduction = self.minor_releases.get((min_api, min_minor)) if min_minor else self._release(min_api)
        if introduction is None or introduction['channel'] != 'stable':
            return 'preview-unverified-on-target'
        return 'named-api-available'

    def report(self, api=None, channel=None):
        ctx = self.context(api, channel)
        return {'status': 'INVENTORY_ONLY', **ctx, 'capabilities': [
            {**row, 'platform_status': self.availability(row['min_api'], ctx, row.get('min_minor', 0))}
            for row in self.capabilities.values()],
            'note': 'Reviewed metadata and offline implementation scope only; no build, device, release or production approval.'}


def load():
    # No caller-controlled paths, remote refresh or executable metadata.
    with REGISTRY_PATH.open('rb') as handle:
        return Registry(handle.read(256 * 1024 + 1))
