"""Run against a locally started application; creates only demonstration data."""
import os,json,time
import httpx

def show(data):
    print(json.dumps(data,indent=2,ensure_ascii=False))

def main():
    base=os.getenv("APP_URL","http://127.0.0.1:8000")
    with httpx.Client(base_url=base,timeout=70,headers={}) as client:
        def get(path):
            r=client.get(path);r.raise_for_status();return r.json()
        def post(path,payload=None):
            r=client.post(path,json=payload);r.raise_for_status();return r.json()
        task=post("/tasks",{"title":"Prepare release","priority":1})["id"]
        sub=post(f"/tasks/{task}/subtasks",{"title":"Run tests"})
        post(f"/tasks/{task}/worklogs",{"minutes":30,"day":"2026-01-01","note":"Review"})
        show(get("/planning/ready"))
        show(get(f"/tasks/{task}/subtasks"))

if __name__=="__main__":
    main()
