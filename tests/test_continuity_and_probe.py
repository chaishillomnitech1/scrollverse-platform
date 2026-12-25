import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from scrollverse_continuity_engine import ContinuityEngine
from verify_live_deployment import probe,same_origin,scan
class ContinuityTests(unittest.TestCase):
 def test_hash_chain_checkpoint_export(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);a=p/"evidence.json";a.write_text('{"original":true}')
   e=ContinuityEngine(p/"events.jsonl");first=e.record_event(event_id="E1",domain="T",event_type="record",status_tag="TESTED",author="test",payload={},artifact_path=a)
   cp=e.checkpoint("CP1","snapshot",p/"cp.json");self.assertEqual(cp["previous_event_hash"],first["event_hash"]);self.assertTrue(e.verify()["valid"])
   self.assertEqual(e.export_svpack(p/"bundle.svpack")["event_count"],2)
 def test_artifact_tamper_detected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);a=p/"evidence.json";a.write_text('{"original":true}')
   e=ContinuityEngine(p/"events.jsonl")
   e.record_event(event_id="E1",domain="T",event_type="record",status_tag="TESTED",author="test",payload={},artifact_path=a)
   a.write_text('{"original":false}')
   with self.assertRaisesRegex(ValueError,"Artifact SHA-256 mismatch"):
    e.verify()
   with self.assertRaisesRegex(ValueError,"Artifact SHA-256 mismatch"):
    e.export_svpack(p/"tampered.svpack")
 def test_missing_artifact_detected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);a=p/"evidence.json";a.write_text("evidence")
   e=ContinuityEngine(p/"events.jsonl")
   e.record_event(event_id="E1",domain="T",event_type="record",status_tag="TESTED",author="test",payload={},artifact_path=a)
   a.unlink()
   with self.assertRaisesRegex(ValueError,"Referenced artifact is missing"):
    e.verify()
 def test_tamper_detected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);a=p/"a";a.write_text("x");e=ContinuityEngine(p/"events.jsonl")
   e.record_event(event_id="E1",domain="T",event_type="x",status_tag="T",author="t",payload={},artifact_path=a)
   v=json.loads(e.path.read_text());v["payload"]["bad"]=1;e.path.write_text(json.dumps(v)+"\n")
   with self.assertRaises(ValueError):e.verify()
class ProbeTests(unittest.TestCase):
 def test_origin_spoof(self):self.assertFalse(same_origin("https://example.org","https://example.org.attacker.test"))
 def test_static_scan(self):
  bad,markers=scan("window.ethereum PROTOTYPE_REVIEW HYPOTHETICAL")
  self.assertTrue(bad);self.assertTrue(markers["PROTOTYPE_REVIEW"]);self.assertTrue(markers["HYPOTHETICAL"])
 def test_https_required(self):
  with self.assertRaises(ValueError):probe("http://example.org",["/"])
if __name__=="__main__":unittest.main()

class ContinuityRegressionTests(unittest.TestCase):
 def test_continuity_rejects_missing_artifact_digest_key(self):
  """Removing artifact_sha256 entirely must fail verification."""
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);ledger=p/"continuity.jsonl";artifact=p/"evidence.json";artifact.write_text('{"pr":21,"status":"TESTED"}\\n',encoding="utf-8")
   engine_script=Path(__file__).resolve().parents[1]/"scrollverse_continuity_engine.py"
   subprocess.run([sys.executable,str(engine_script),"--ledger",str(ledger),"event","--id","SV-TEST-MISSING-DIGEST-01","--domain","SCROLLVERSE_PLATFORM","--type","verification","--status","TESTED","--artifact",str(artifact)],check=True,capture_output=True,text=True)
   lines=ledger.read_text(encoding="utf-8").splitlines();rec=json.loads(lines[-1]);rec.pop("artifact_sha256",None)
   body={k:v for k,v in rec.items() if k!="event_hash"}
   canonical=json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
   rec["event_hash"]=hashlib.sha256(canonical).hexdigest();lines[-1]=json.dumps(rec,sort_keys=True,ensure_ascii=False)
   ledger.write_text("\\n".join(lines)+"\\n",encoding="utf-8")
   proc=subprocess.run([sys.executable,str(engine_script),"--ledger",str(ledger),"verify"],capture_output=True,text=True,check=False)
   self.assertNotEqual(proc.returncode,0)
   self.assertIn("Missing artifact reference or SHA-256",proc.stderr)

 def test_repeated_lts_replays_preserve_prior_artifacts(self):
  """Consecutive sealed replays must retain distinct immutable evidence files."""
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);ledger=p/"continuity.jsonl";root=Path(__file__).resolve().parents[1]
   lts_script=root/"last_trader_standing_engine.py";engine_script=root/"scrollverse_continuity_engine.py"
   for _ in range(2):
    subprocess.run([sys.executable,str(lts_script),"--seal","--ledger",str(ledger)],cwd=p,check=True,capture_output=True,text=True)
   lines=[line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
   self.assertEqual(len(lines),2)
   first,second=(json.loads(line) for line in lines)
   self.assertNotEqual(first["artifact_path"],second["artifact_path"])
   for event in (first,second):
    artifact=Path(event["artifact_path"])
    if not artifact.is_absolute():artifact=p/artifact
    self.assertTrue(artifact.is_file(),str(artifact))
   proc=subprocess.run([sys.executable,str(engine_script),"--ledger",str(ledger),"verify"],cwd=p,capture_output=True,text=True,check=False)
   self.assertEqual(proc.returncode,0,proc.stderr)
