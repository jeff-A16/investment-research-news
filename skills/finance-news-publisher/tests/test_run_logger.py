import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

_spec=importlib.util.spec_from_file_location("tested_run_logger",Path(__file__).parents[1]/"scripts/run_logger.py")
log=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(log)

class ToolSchemaWriteTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.run=Path(self.tmp.name);meta={"run_id":"test","skill":"finance-news-publisher"};log.save_new(self.run/"manifest.json",log.canonical(meta)+b"\n");log.save_new(self.run/"events.jsonl",b"");log.append_unlocked(self.run,"run_start",{"manifest_sha256":log.digest((self.run/"manifest.json").read_bytes())})
 def start(self):
  log.append_unlocked(self.run,"tool_start",{"call_id":"real-check","tool":"code_check","source_ids":["RSS_PUBLICATION"]})
 def test_reject_missing_source_ids_without_writing_event(self):
  before=(self.run/"events.jsonl").read_bytes()
  with self.assertRaisesRegex(ValueError,"source_ids"):
   log.append_unlocked(self.run,"tool_start",{"call_id":"bad","tool":"exec_command"})
  self.assertEqual(before,(self.run/"events.jsonl").read_bytes())
 def test_reject_partial_test_return_then_allow_complete_result(self):
  self.start();before=(self.run/"events.jsonl").read_bytes()
  with self.assertRaises(ValueError):
   log.append_unlocked(self.run,"tool_end",{"call_id":"real-check","status":"success","returncode":0,"duration_ms":227})
  self.assertEqual(before,(self.run/"events.jsonl").read_bytes())
  log.append_unlocked(self.run,"tool_end",{"call_id":"real-check","status":"success","duration_ms":227,"truncated":False,"result":{"returncode":0,"stdout":"","stderr":"Ran 66 tests; OK"}})
  checked=log.check(self.run);self.assertTrue(checked["integrity_ok"]);self.assertEqual([],checked["pending_call_ids"])
 def test_complete_tool_evidence_preserves_payload_and_pair(self):
  self.start();payload={"count":681,"checks_passed":True}
  log.append_unlocked(self.run,"tool_end",{"call_id":"real-check","status":"success","duration_ms":3,"truncated":False,"result":payload})
  self.assertEqual(payload,log.read_events(self.run)[-1]["data"]["result"]);self.assertTrue(log.check(self.run)["integrity_ok"])

if __name__=="__main__":unittest.main()
