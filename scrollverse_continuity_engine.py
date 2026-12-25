"""Append-only hash-linked local event ledger for LTS artifacts."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
class ContinuityEngine:
 def __init__(self,ledger_path="logs/continuity_events.jsonl"):
  self.path=Path(ledger_path);self.path.parent.mkdir(parents=True,exist_ok=True)
 def record_event(self,*,event_id,domain,event_type,status_tag,author,payload,artifact_path):
  artifact=Path(artifact_path)
  if not artifact.is_file():raise FileNotFoundError("Cannot seal missing artifact: "+str(artifact))
  previous="GENESIS"
  if self.path.exists():
   lines=[x for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]
   if lines:previous=json.loads(lines[-1])["event_hash"]
  event={"event_id":event_id,"domain":domain,"event_type":event_type,"status_tag":status_tag,"author":author,"payload":payload,"artifact_path":str(artifact),"artifact_sha256":hashlib.sha256(artifact.read_bytes()).hexdigest(),"recorded_at":datetime.now(timezone.utc).isoformat(),"previous_event_hash":previous}
  event["event_hash"]=hashlib.sha256(json.dumps(event,sort_keys=True,separators=(",",":")).encode()).hexdigest()
  with self.path.open("a",encoding="utf-8") as f:f.write(json.dumps(event,sort_keys=True)+"\n")
  return event
