"""Emit native TECT v0.1 scenario; execute only with verified canonical core bytes."""
import argparse,base64,hashlib,importlib.util,json
from datetime import datetime,timezone,timedelta
from unified import ROOT,canonical
CORE_SHA256='f00f5c34be6d0e2cc107754b46da2f94fd2a2b43a7cf08a86cae4c114dec520e'
CORE_BLOB='6eeb933cfcd4ebb547a8cb87006a6307ee307499'
OUT=ROOT/'run'
# Frozen assessment timestamp for reproducibility; this is not a refreshed review.
AS_OF='2026-11-30T20:00:00Z'; EXPIRES='2026-12-30T20:00:00Z'
def sha(b):return hashlib.sha256(b).hexdigest()
def scenario():
    audit=json.loads((OUT/'audit.json').read_text());promotion=json.loads((OUT/'promotion.json').read_text());results=json.loads((OUT/'results.json').read_text())
    policy={'actors':{'author':['author'],'validator':['validator'],'adversary':['adversary'],'reproducer':['reproducer'],'reviewer':['reviewer']},'minimum_density':.15,'minimum_groups':1,'epsilon':.1,'required_attacks':['source_poisoning','contradiction_injection','assumption_violation'],'required_validations':['tga-local-audit-v1']}
    ops=[]
    def op(kind,actor,data):ops.append(dict(op=kind,actor=actor,data=data))
    def register(cid,statement,files):
        op('register','author',dict(id=cid,statement=statement,provenance=[f'{f}:sha256:{sha((OUT/f).read_bytes())}' for f in files],confidence=0.5,assurance_scope='Synthetic local software study; no external or deployment authority'))
    def evidence(cid,packet):
        raw=canonical(packet).encode();op('evidence','validator',dict(id=cid+'-audit',claim=cid,claim_version=1,kind='validation',result='PASS',source='Local TGA v1.1 replay audit',method='tga-local-audit-v1',run_id='v11-local-replay',group='same-local-study',weight=1,quality=1,reliability=1,independence=.5,observed_at=AS_OF,expires_at=EXPIRES,content_base64=base64.b64encode(raw).decode(),sha256=sha(raw)))
    register('corpus','The two supplied synthetic datasets have unique exact fingerprints and training-only demonstrations were rebuilt.',['catalog.json','corpus.jsonl','audit.json'])
    register('evaluation','The saved local evaluation trajectories and aggregate counts replayed successfully.',['results.json','traces.json','audit.json'])
    register('promotion','The declared local validation rule selects the supervised checkpoint for each of the three seeds.',['promotion.json','audit.json'])
    register('external','Independent reproduction and kernel-checked mathematical interoperability remain to be established.',['audit.json'])
    # TECT direction: prerequisite -> dependent. Relation operations reopen
    # the three connected claims at UNVERIFIED before their validation evidence.
    op('relation','validator',dict(source='corpus',target='evaluation',relation='depends_on'))
    op('relation','validator',dict(source='evaluation',target='promotion',relation='depends_on'))
    # Only scoped checked claims receive evidence. No fake attacks or independent reproduction.
    for cid,packet in [('corpus',{'tasks':audit['tasks'],'training_tasks':audit['training_tasks'],'corpus_rebuilt':audit['corpus_rebuilt'],'unique':audit['exact_fingerprints_unique'],'audit_sha256':sha((OUT/'audit.json').read_bytes())}),('evaluation',{'replays':audit['evaluation_replays'],'certificates':audit['successful_certificates'],'metrics_replayed':audit['aggregate_metrics_replayed'],'results_sha256':sha((OUT/'results.json').read_bytes()),'traces_sha256':sha((OUT/'traces.json').read_bytes())}),('promotion',promotion)]:
        evidence(cid,packet)
        for target in ('SUPPORTED','ADVERSARIAL_TEST','REPRODUCED'):
            op('transition','validator',dict(claim=cid,target=target))
    op('transition','validator',dict(claim='external',target='UNVERIFIED'))
    op('transition','validator',dict(claim='external',target='SUPPORTED'))
    return dict(schema_version=1,as_of=AS_OF,policy=policy,operations=ops)
def run_core(path,s):
    p=path.resolve();raw=p.read_bytes()
    if sha(raw)!=CORE_SHA256 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=CORE_BLOB:raise ValueError('canonical TECT source pin mismatch')
    spec=importlib.util.spec_from_file_location('pinned_tect_core',p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    c=module.replay(s);report=c.report();c2=module.replay(s)
    if c2.ledger!=c.ledger or c2.report()!=report:raise ValueError('TECT replay mismatch')
    if any(x['state']=='ASSURED' for x in report['state']['claims'].values()):raise ValueError('unexpected assurance')
    return dict(source_sha256=sha(raw),replay_consistent=True,ledger=c.ledger,report=report)
def main():
    p=argparse.ArgumentParser();p.add_argument('--core',type=__import__('pathlib').Path);a=p.parse_args();s=scenario();(OUT/'tect_scenario.json').write_text(json.dumps(s,indent=2))
    if a.core:
        r=run_core(a.core,s);(OUT/'tect_native_replay.json').write_text(json.dumps(r,indent=2));print('Native replay passed; assurance remains blocked.')
    else:print('Native-format scenario exported. Canonical runtime not executed.')
if __name__=='__main__':main()
