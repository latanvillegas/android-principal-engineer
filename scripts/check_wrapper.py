#!/usr/bin/env python3
"""Check a reviewed Gradle wrapper JAR and its distribution properties without execution."""
import argparse, hashlib, re
from pathlib import Path
JAR='81a82aaea5abcc8ff68b3dfcb58b3c3c429378efd98e7433460610fecd7ae45f'
DIST='20f1b1176237254a6fc204d8434196fa11a4cfb387567519c61556e8710aed78'
# Keep existing legacy wrapper support, and verify the new starter against official hashes.
PINS = {
    '8.13': (JAR, DIST),
    '9.7.0': ('7a9ce74cff467ca1bf60a4fcd9f05185acceda4d0f382434d393e17864262c5d', '84fbba45c7f4c64abc77460e1c00f541e9f960e3c7ed2538f1ede19eacd873ae'),
    '9.8.1': ('3b8a25775a69158b5ad2b1d17a80a88dc7b40a352a73eb27d06c612a7ce68e98', 'dce76f55f8e251a3a1f130eb120f30b3d271de2b76c9b0729d316b5a1b6dc01f'),
    '9.9.3': ('621008afc4f5d59357fcf06ffa644dd5aade5e091bdc363742710445f73cdaf8', '4f2135b741f272acc88c168a52202a0a63fceee0cd61ee753da79694cd2b1e4b'),
}
def verify(root):
    folder=Path(root)/'gradle/wrapper'; jar=folder/'gradle-wrapper.jar'; prop=folder/'gradle-wrapper.properties'
    if jar.is_symlink() or prop.is_symlink() or not jar.is_file() or not prop.is_file(): raise ValueError('Missing or unsafe wrapper files')
    s=prop.read_text(); pairs={}
    for line in s.splitlines():
        if not line.strip() or line.lstrip().startswith(('#','!')): continue
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9]*=[^\r\n]*',line) or line.endswith('\\'): raise ValueError('Unsupported wrapper property syntax')
        k,v=line.split('=',1)
        if k in pairs: raise ValueError('Duplicate wrapper property')
        pairs[k]=v
    allowed={'distributionBase','distributionPath','distributionUrl','distributionSha256Sum','networkTimeout','validateDistributionUrl','zipStoreBase','zipStorePath'}
    if set(pairs)-allowed: raise ValueError('Unexpected wrapper properties')
    for k in ('distributionBase','zipStoreBase'):
        if pairs.get(k,'GRADLE_USER_HOME')!='GRADLE_USER_HOME': raise ValueError('Unexpected wrapper base')
    for k in ('distributionPath','zipStorePath'):
        if pairs.get(k,'wrapper/dists')!='wrapper/dists': raise ValueError('Unexpected wrapper path')
    if pairs.get('validateDistributionUrl','true')!='true': raise ValueError('Distribution URL validation must remain enabled')
    if not re.fullmatch(r'[0-9]{1,6}',pairs.get('networkTimeout','10000')): raise ValueError('Invalid network timeout')
    for version, (jar_digest, dist_digest) in PINS.items():
        expected_url = r'https\://services.gradle.org/distributions/gradle-' + version + '-bin.zip'
        if pairs.get('distributionUrl') == expected_url and pairs.get('distributionSha256Sum') == dist_digest:
            if hashlib.sha256(jar.read_bytes()).hexdigest() != jar_digest:
                raise ValueError('Wrapper JAR digest mismatch')
            return 'Wrapper JAR and distribution identity match Gradle ' + version + '; separately review launch scripts and other properties.'
    raise ValueError('Distribution identity mismatch; review official stable checksums before use')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); a=p.parse_args()
    try: print(verify(a.root))
    except (OSError,ValueError) as e: p.exit(1,f'{e}\n')
