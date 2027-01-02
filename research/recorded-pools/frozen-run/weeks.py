"""Which weeks may be used, and where files are. A test week needs OPENED.json, written only after the author's decision.
It names the checksum of FREEZE_SHA256SUMS, and every file in that list must be unchanged."""
import os,json,hashlib
EST=['2025-05-05','2025-07-14','2025-09-08','2025-12-08','2026-03-09','2026-06-08']
MAIN=['2025-06-16','2025-10-13','2026-01-12','2026-02-09','2026-04-20']; EXTRA=['2026-05-11','2026-05-25']
HERE=os.path.dirname(os.path.abspath(__file__))
def weeks(s):
    if s=='est': return EST
    assert s=='test',s
    p=os.path.join(HERE,'OPENED.json'); assert os.path.exists(p),'test weeks are closed: OPENED.json is missing'
    o=json.load(open(p)); assert o['approved_by_author'] is True and o['date']
    h=lambda f:hashlib.sha256(open(os.path.join(HERE,f),'rb').read()).hexdigest(); assert h('FREEZE_SHA256SUMS')==o['freeze_sha256'],'not the frozen list'
    for l in open(os.path.join(HERE,'FREEZE_SHA256SUMS')): a,f=l.split(); assert h(f)==a,f+' differs from the frozen version'
    return MAIN+EXTRA
