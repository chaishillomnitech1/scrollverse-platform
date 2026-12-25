import json,tempfile,unittest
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
