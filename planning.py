from contextlib import closing
from fastapi import HTTPException
from pydantic import BaseModel,Field

class Subtask(BaseModel):
    title:str=Field(min_length=1,max_length=180)
class Completion(BaseModel):
    done:bool
class Dependency(BaseModel):
    prerequisite_id:int

def install_planning(app,connect):
    with closing(connect()) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS subtasks(id INTEGER PRIMARY KEY,task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,title TEXT NOT NULL,done INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS dependencies(task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE, prerequisite_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE, PRIMARY KEY(task_id,prerequisite_id),CHECK(task_id!=prerequisite_id));
        ''')
    def require(c,tid):
        if not c.execute("SELECT 1 FROM tasks WHERE id=?",(tid,)).fetchone():raise HTTPException(404,"Task not found")
    @app.post("/tasks/{tid}/subtasks",status_code=201)
    def add(tid:int,p:Subtask):
        with closing(connect()) as c:
            require(c,tid)
            cur=c.execute("INSERT INTO subtasks(task_id,title) VALUES(?,?)",(tid,p.title));c.commit()
            return {"id":cur.lastrowid,"title":p.title,"done":False}
    @app.get("/tasks/{tid}/subtasks")
    def list_subtasks(tid:int):
        with closing(connect()) as c:
            require(c,tid)
            return [dict(r) for r in c.execute("SELECT * FROM subtasks WHERE task_id=? ORDER BY id",(tid,))]
    @app.patch("/subtasks/{sid}")
    def complete(sid:int,p:Completion):
        with closing(connect()) as c:
            if not c.execute("UPDATE subtasks SET done=? WHERE id=?",(int(p.done),sid)).rowcount:raise HTTPException(404,"Subtask not found")
            c.commit();return {"done":p.done}
    @app.post("/tasks/{tid}/dependencies",status_code=201)
    def link(tid:int,p:Dependency):
        with closing(connect()) as c:
            c.execute("BEGIN IMMEDIATE");require(c,tid);require(c,p.prerequisite_id)
            cycle=c.execute("WITH RECURSIVE chain(id) AS (SELECT ? UNION SELECT d.prerequisite_id FROM dependencies d JOIN chain ON d.task_id=chain.id) SELECT 1 FROM chain WHERE id=?",(p.prerequisite_id,tid)).fetchone()
            if cycle:raise HTTPException(409,"Dependency cycle")
            c.execute("INSERT OR IGNORE INTO dependencies VALUES(?,?)",(tid,p.prerequisite_id));c.commit()
            return {"prerequisite_id":p.prerequisite_id}
    @app.get("/tasks/{tid}/dependencies")
    def dependencies(tid:int):
        with closing(connect()) as c:
            require(c,tid)
            return [dict(r) for r in c.execute("SELECT t.id,t.title,t.done FROM dependencies d JOIN tasks t ON t.id=d.prerequisite_id WHERE d.task_id=?",(tid,))]
    @app.get("/planning/ready")
    def ready():
        with closing(connect()) as c:
            return [dict(r) for r in c.execute("SELECT t.* FROM tasks t WHERE t.done=0 AND NOT EXISTS(SELECT 1 FROM dependencies d JOIN tasks p ON p.id=d.prerequisite_id WHERE d.task_id=t.id AND p.done=0) ORDER BY priority,id")]
