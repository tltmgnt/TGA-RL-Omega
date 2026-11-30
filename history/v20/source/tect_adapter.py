"""Native TECT v0.1 scenario export; only run externally supplied hash-pinned core."""
import argparse,base64,hashlib,importlib.util,json
from pathlib import Path
from optimize import RUN
CORE_SHA256='f00f5c34be6d0e2cc107754b46da2f94fd2a2b43a7cf08a86cae4c114dec520e'
CORE_BLOB='6eeb933cfcd4ebb547a8cb87006a6307ee307499'
AS_OF='2026-11-30T22:00:00Z'; EXPIRES='2026-12-30T22:00:00Z'
def sha(b):return hashlib.sha256(b).hexdigest()
def scenario():
 audit=json.loads((RUN/'audit.json').read_text());promotion=json.loads((RUN/'promotion.json').read_text())
 policy=dict(actors={r:[r] for r in ['author','validator','adversary','reproducer','reviewer']},minimum_density=.15,minimum_groups=1,epsilon=.1,required_attacks=['source_poisoning','contradiction_injection','assumption_violation'],required_validations=['tga-local-audit-v2'])
 ops=[]
 def op(kind,actor,data):ops.append(dict(op=kind,actor=actor,data=data))
 claims=[('bounds','Saved two-resource optimization search witnesses and reference objective checks replayed in the local audit.',['audit.json','traces.json'],audit),('promotion','Local validation gate rejects the candidate RL branching policy.',['promotion.json','results.json'],promotion)]
 for cid,statement,files,_ in claims:
  op('register','author',dict(id=cid,statement=statement,provenance=[f'{f}:sha256:{sha((RUN/f).read_bytes())}' for f in files],confidence=.5,assurance_scope='Local synthetic experiment only; no external certification or operational authorization'))
 op('relation','validator',dict(source='bounds',target='promotion',relation='depends_on'))
 for cid,_,_,packet in claims:
  raw=(json.dumps(packet,sort_keys=True,separators=(',',':'))+'\n').encode()
  op('evidence','validator',dict(id=cid+'-audit',claim=cid,claim_version=1,kind='validation',result='PASS',source='TGA v2.0 local replay',method='tga-local-audit-v2',run_id='v20-local',group='same-study',weight=1,quality=1,reliability=1,independence=.5,observed_at=AS_OF,expires_at=EXPIRES,content_base64=base64.b64encode(raw).decode(),sha256=sha(raw)))
  for target in ['SUPPORTED','ADVERSARIAL_TEST','REPRODUCED']:op('transition','validator',dict(claim=cid,target=target))
 return dict(schema_version=1,as_of=AS_OF,policy=policy,operations=ops)
def main():
 p=argparse.ArgumentParser();p.add_argument('--core',type=Path);a=p.parse_args();s=scenario();(RUN/'tect_scenario.json').write_text(json.dumps(s,indent=2)+'\n')
 if a.core:
  raw=a.core.read_bytes()
  if sha(raw)!=CORE_SHA256 or hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=CORE_BLOB:raise ValueError('pinned TECT core mismatch')
  spec=importlib.util.spec_from_file_location('pinned_tect',a.core);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);c=m.replay(s);c2=m.replay(s);assert c.report()==c2.report() and c.ledger==c2.ledger;assert all(x['state']!='ASSURED' for x in c.report()['state']['claims'].values());(RUN/'tect_native_replay.json').write_text(json.dumps(dict(report=c.report(),ledger=c.ledger),indent=2)+'\n')
 else:print('Native-format scenario exported; canonical execution pending.')
if __name__=='__main__':main()
