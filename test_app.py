import tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app
class TaskTests(unittest.TestCase):
 def test_persistence_filter_and_delete(self):
  with tempfile.TemporaryDirectory() as d:
   db=str(Path(d)/"tasks.db");c=TestClient(create_app(db))
   task=c.post("/tasks",json={"title":"Read source","priority":1}).json()
   self.assertEqual(c.patch("/tasks/"+str(task["id"]),json={"done":True}).status_code,200)
   c=TestClient(create_app(db))
   self.assertEqual(len(c.get("/tasks?done=true").json()),1)
   self.assertEqual(c.delete("/tasks/"+str(task["id"])).status_code,200)
   self.assertEqual(c.get("/tasks").json(),[])
