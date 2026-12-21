from datetime import date
from contextlib import closing
from fastapi import HTTPException
from pydantic import BaseModel, Field

class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)

class Details(BaseModel):
    project_id: int | None = None
    due: date | None = None
    description: str = Field(default="", max_length=2000)

class Comment(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

def install_workspace(app, connect):
    with closing(connect()) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS task_details(task_id INTEGER PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE,
            project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL, due TEXT, description TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            text TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS comments_task ON comments(task_id);
        CREATE INDEX IF NOT EXISTS details_project ON task_details(project_id);
        ''')
        c.commit()

    @app.post("/projects", status_code=201)
    def create_project(item: ProjectInput):
        import sqlite3
        with closing(connect()) as c:
            try:
                cur=c.execute("INSERT INTO projects(name,description) VALUES (?,?)",(item.name.strip(),item.description))
                if not item.name.strip():
                    raise HTTPException(422,"Blank name")
                c.commit()
                return {"id":cur.lastrowid,"name":item.name.strip()}
            except sqlite3.IntegrityError:
                raise HTTPException(409,"Project name already exists")

    @app.get("/projects")
    def projects():
        with closing(connect()) as c:
            return [dict(row) for row in c.execute("SELECT * FROM projects ORDER BY name")]

    @app.put("/tasks/{task_id}/details")
    def save_details(task_id: int, item: Details):
        with closing(connect()) as c:
            if not c.execute("SELECT 1 FROM tasks WHERE id=?",(task_id,)).fetchone():
                raise HTTPException(404,"Task not found")
            if item.project_id is not None and not c.execute("SELECT 1 FROM projects WHERE id=?",(item.project_id,)).fetchone():
                raise HTTPException(404,"Project not found")
            c.execute("INSERT INTO task_details VALUES(?,?,?,?) ON CONFLICT(task_id) DO UPDATE SET project_id=excluded.project_id,due=excluded.due,description=excluded.description",
                      (task_id,item.project_id,item.due.isoformat() if item.due else None,item.description))
            c.commit()
            return {"saved":True}

    @app.get("/workspace/tasks")
    def search(project_id: int | None=None, query: str="", overdue: bool=False, limit: int=100):
        sql="SELECT t.*,d.project_id,d.due,d.description FROM tasks t LEFT JOIN task_details d ON d.task_id=t.id WHERE instr(lower(t.title),lower(?))>0"
        args=[query]
        if project_id is not None:
            sql+=" AND d.project_id=?"; args.append(project_id)
        if overdue:
            sql+=" AND t.done=0 AND d.due < ?"; args.append(date.today().isoformat())
        with closing(connect()) as c:
            return [dict(r) for r in c.execute(sql+" ORDER BY t.priority,t.id LIMIT ?",(*args,max(1,min(limit,200))))]

    @app.post("/tasks/{task_id}/comments",status_code=201)
    def comment(task_id:int, item:Comment):
        with closing(connect()) as c:
            if not c.execute("SELECT 1 FROM tasks WHERE id=?",(task_id,)).fetchone():
                raise HTTPException(404,"Task not found")
            cur=c.execute("INSERT INTO comments(task_id,text) VALUES(?,?)",(task_id,item.text));c.commit()
            return {"id":cur.lastrowid}

    @app.get("/tasks/{task_id}/comments")
    def comments(task_id:int):
        with closing(connect()) as c:
            return [dict(r) for r in c.execute("SELECT * FROM comments WHERE task_id=? ORDER BY id",(task_id,))]

    @app.get("/workspace/report")
    def report():
        with closing(connect()) as c:
            summary=dict(c.execute("SELECT count(*) AS total,coalesce(sum(done),0) AS completed,coalesce(sum(1-done),0) AS pending FROM tasks").fetchone())
            summary["overdue"]=c.execute("SELECT count(*) FROM task_details d JOIN tasks t ON d.task_id=t.id WHERE t.done=0 AND d.due<?",(date.today().isoformat(),)).fetchone()[0]
            summary["projects"]=[dict(r) for r in c.execute("SELECT p.id,p.name,count(t.id) AS total,coalesce(sum(t.done),0) AS completed FROM projects p LEFT JOIN task_details d ON p.id=d.project_id LEFT JOIN tasks t ON t.id=d.task_id GROUP BY p.id ORDER BY p.name")]
            return summary
