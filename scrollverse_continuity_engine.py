"""Append-only hash-linked continuity ledger and portable SVPACK exporter."""
import argparse,hashlib,json,zipfile
from datetime import datetime,timezone
from pathlib import Path
AUTHORITY={"live_execution_authority":"NONE","wallet_signing_authority":"NONE","transaction_execution":"DISABLED","production_live_status":"UNVERIFIED"}
def canonical(v): return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def digest(b): return hashlib.sha256(b).hexdigest()
class ContinuityEngine:
 def __init__(self,ledger_path="logs/continuity_events.jsonl"):
  self.path=Path(ledger_path);self.path.parent.mkdir(parents=True,exist_ok=True)
 def read_events(self):
  if not self.path.exists(): return []
  out=[]
  for n,line in enumerate(self.path.read_text(encoding="utf-8").splitlines(),1):
   if line.strip():
    try: out.append(json.loads(line))
    except json.JSONDecodeError as e: raise ValueError(f"Invalid ledger JSON at line {n}") from e
  return out
 def verify(self):
  prev="GENESIS";events=self.read_events()
  for n,e in enumerate(events,1):
   body={k:v for k,v in e.items() if k!="event_hash"}
   if e.get("previous_event_hash")!=prev: raise ValueError(f"Broken previous-event link at event {n}")
   if e.get("event_hash")!=digest(canonical(body)): raise ValueError(f"Event hash mismatch at event {n}")
   artifact_path=e.get("artifact_path")
   expected=e.get("artifact_sha256")
   if not artifact_path or not expected:
    raise ValueError(f"Missing artifact reference or SHA-256 at event {n}")
   artifact=Path(artifact_path)
   if not artifact.is_file():
    raise ValueError(f"Referenced artifact is missing at event {n}: {artifact_path}")
   actual=digest(artifact.read_bytes())
   if actual!=expected:
    raise ValueError(f"Artifact SHA-256 mismatch at event {n}: {artifact_path}")
   prev=e["event_hash"]
  return {"valid":True,"event_count":len(events),"head_hash":prev,"artifacts_verified":len(events)};
 def record_event(self,*,event_id,domain,event_type,status_tag,author,payload,artifact_path):
  artifact=Path(artifact_path)
  if not artifact.is_file(): raise FileNotFoundError("Cannot seal missing artifact: "+str(artifact))
  self.verify();events=self.read_events()
  if any(e.get("event_id")==event_id for e in events): raise ValueError("Duplicate event_id: "+event_id)
  event={"event_id":event_id,"domain":domain,"event_type":event_type,"status_tag":status_tag,"author":author,"payload":payload,"artifact_path":str(artifact),"artifact_sha256":digest(artifact.read_bytes()),"recorded_at":datetime.now(timezone.utc).isoformat(),"previous_event_hash":events[-1]["event_hash"] if events else "GENESIS"}
  event["event_hash"]=digest(canonical(event))
  with self.path.open("a",encoding="utf-8") as f: f.write(json.dumps(event,sort_keys=True,ensure_ascii=False)+"\n")
  return event
 def checkpoint(self,checkpoint_id,note,artifact_path,author="ScrollVerse Continuity Engine"):
  p=Path(artifact_path);p.parent.mkdir(parents=True,exist_ok=True)
  body={"checkpoint_id":checkpoint_id,"note":note,"created_at":datetime.now(timezone.utc).isoformat(),"ledger_path":str(self.path),"ledger_head_before_checkpoint":self.verify()["head_hash"],"authority":AUTHORITY}
  p.write_text(json.dumps(body,indent=2,sort_keys=True)+"\n",encoding="utf-8")
  return self.record_event(event_id=checkpoint_id,domain="CONTINUITY",event_type="checkpoint",status_tag="CHECKPOINTED",author=author,payload=body,artifact_path=p)
 def export_svpack(self,output):
  self.verify();events=self.read_events();output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
  manifest={"format":"scrollverse-continuity-pack","format_version":1,"created_at":datetime.now(timezone.utc).isoformat(),"ledger_path":str(self.path),"event_count":len(events),"ledger_head":events[-1]["event_hash"] if events else "GENESIS","authority":AUTHORITY}
  with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as z:
   z.writestr("manifest.json",json.dumps(manifest,indent=2,sort_keys=True)+"\n")
   z.writestr("events.jsonl",self.path.read_bytes() if self.path.exists() else b"")
   seen=set()
   for e in events:
    p=Path(e["artifact_path"])
    if p.is_file():
     name="artifacts/"+p.as_posix().lstrip("/")
     if name not in seen: z.write(p,name);seen.add(name)
  return {"path":str(output),"event_count":len(events),"ledger_head":manifest["ledger_head"]}
def main():
 p=argparse.ArgumentParser(description="Offline append-only ScrollVerse continuity ledger");p.add_argument("--ledger",default="logs/continuity_events.jsonl");s=p.add_subparsers(dest="command",required=True)
 e=s.add_parser("event")
 for flag in ("id","domain","type","status","artifact"): e.add_argument("--"+flag,required=True)
 e.add_argument("--author",default="ScrollVerse Continuity Engine");e.add_argument("--payload",default="{}")
 c=s.add_parser("checkpoint");c.add_argument("--id",required=True);c.add_argument("--note",required=True);c.add_argument("--artifact")
 x=s.add_parser("export");x.add_argument("--out",required=True);s.add_parser("verify")
 a=p.parse_args();engine=ContinuityEngine(a.ledger)
 if a.command=="event": result=engine.record_event(event_id=a.id,domain=a.domain,event_type=a.type,status_tag=a.status,author=a.author,payload=json.loads(a.payload),artifact_path=a.artifact)
 elif a.command=="checkpoint": result=engine.checkpoint(a.id,a.note,a.artifact or f"continuity_vault/checkpoints/{a.id}.json")
 elif a.command=="export": result=engine.export_svpack(a.out)
 else: result=engine.verify()
 print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__": main()
