import tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app
class PlanningTests(unittest.TestCase):
    def test_dependencies_cycle_and_ready(self):
        with tempfile.TemporaryDirectory() as d:
            c=TestClient(create_app(str(Path(d)/"t.db")))
            a=c.post("/tasks",json={"title":"A"}).json()["id"];b=c.post("/tasks",json={"title":"B"}).json()["id"]
            self.assertEqual(c.post(f"/tasks/{a}/dependencies",json={"prerequisite_id":b}).status_code,201)
            self.assertEqual(c.post(f"/tasks/{b}/dependencies",json={"prerequisite_id":a}).status_code,409)
            self.assertEqual([r["id"] for r in c.get("/planning/ready").json()],[b])
            c.patch(f"/tasks/{b}",json={"done":True})
            self.assertEqual([r["id"] for r in c.get("/planning/ready").json()],[a])
    def test_subtasks_logs_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            c=TestClient(create_app(str(Path(d)/"t.db")))
            i=c.post("/tasks",json={"title":"=TEST"}).json()["id"]
            s=c.post(f"/tasks/{i}/subtasks",json={"title":"Review"}).json()["id"]
            c.patch(f"/subtasks/{s}",json={"done":True})
            self.assertEqual(c.get(f"/tasks/{i}/subtasks").json()[0]["done"],1)
            c.post(f"/tasks/{i}/worklogs",json={"minutes":45,"day":"2025-01-02"})
            self.assertEqual(c.get("/worklogs/summary?start=2025-01-01&end=2025-01-03").json()["minutes"],45)
            self.assertIn("'=TEST",c.get("/exports/tasks.csv").text)
