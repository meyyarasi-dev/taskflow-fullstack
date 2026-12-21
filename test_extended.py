import tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app
class WorkspaceTests(unittest.TestCase):
 def test_project_details_comments_report(self):
  with tempfile.TemporaryDirectory() as d:
   db=str(Path(d)/"tasks.db");c=TestClient(create_app(db))
   project=c.post("/projects",json={"name":"Release"}).json()["id"]
   task=c.post("/tasks",json={"title":"Fix issue"}).json()["id"]
   self.assertEqual(c.put(f"/tasks/{task}/details",json={"project_id":project,"due":"2000-01-01"}).status_code,200)
   c.post(f"/tasks/{task}/comments",json={"text":"Verified"})
   c=TestClient(create_app(db));self.assertEqual(c.get("/workspace/tasks?overdue=true").json()[0]["id"],task)
   self.assertEqual(c.get("/workspace/report").json()["overdue"],1)
   self.assertEqual(c.get(f"/tasks/{task}/comments").json()[0]["text"],"Verified")
   c.delete(f"/tasks/{task}");self.assertEqual(c.get(f"/tasks/{task}/comments").json(),[])
