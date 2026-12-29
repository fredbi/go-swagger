#!/usr/bin/env python3
"""Extract `<!-- example: ID -->` + following ```yaml fence from markdown files into examples/ID.yaml."""
import os, re, sys
pat = re.compile(r'<!-- example: (\S+) -->\s*\n```yaml\n(.*?)```', re.S)
root = sys.argv[1]
for dp, _, fs in os.walk(root):
    for f in fs:
        if not f.endswith('.md'):
            continue
        for eid, body in pat.findall(open(os.path.join(dp, f)).read()):
            out = os.path.join('examples', eid.replace('/', '_') + '.yaml')
            os.makedirs('examples', exist_ok=True)
            open(out, 'w').write(body)
            print(out)
