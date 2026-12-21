from pathlib import Path
import sqlite3,os
from contextlib import closing
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
class NewTask(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    priority:int=Field(default=2,ge=1,le=3)
class UpdateTask(BaseModel):
    done:bool
def create_app(db=None):
    db=db or os.getenv("TASKFLOW_DB","tasks.db")
    app=FastAPI(title="TaskFlow")
    def connect():
        c=sqlite3.connect(db);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");return c
    with closing(connect()) as c:
        c.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT NOT NULL,priority INTEGER NOT NULL,done INTEGER NOT NULL DEFAULT 0)");c.commit()
    @app.get("/")
    def home():return FileResponse(Path(__file__).with_name("index.html"))
    @app.get("/tasks")
    def listing(done:bool|None=None):
        with closing(connect()) as c:
            sql="SELECT * FROM tasks";params=[]
            if done is not None:sql+=" WHERE done=?";params.append(int(done))
            return [dict(row) for row in c.execute(sql+" ORDER BY priority,id",params)]
    @app.post("/tasks",status_code=201)
    def create(t:NewTask):
        title=t.title.strip()
        if not title:raise HTTPException(422,"Title cannot be blank")
        with closing(connect()) as c:
            cur=c.execute("INSERT INTO tasks(title,priority) VALUES(?,?)",(title,t.priority));c.commit()
            return {"id":cur.lastrowid,"title":title,"priority":t.priority,"done":0}
    @app.patch("/tasks/{ident}")
    def update(ident:int,t:UpdateTask):
        with closing(connect()) as c:
            cur=c.execute("UPDATE tasks SET done=? WHERE id=?",(int(t.done),ident))
            if not cur.rowcount:raise HTTPException(404,"Task not found")
            c.commit();return {"updated":True}
    @app.delete("/tasks/{ident}")
    def delete(ident:int):
        with closing(connect()) as c:
            cur=c.execute("DELETE FROM tasks WHERE id=?",(ident,))
            if not cur.rowcount:raise HTTPException(404,"Task not found")
            c.commit();return {"deleted":True}
    from workspace import install_workspace
    install_workspace(app,connect)
    from planning import install_planning
    from worklogs import install_worklogs
    install_planning(app,connect)
    install_worklogs(app,connect)
    return app
app=create_app()
