from contextlib import closing
from datetime import date
from fastapi import HTTPException
from pydantic import BaseModel,Field
from fastapi.responses import StreamingResponse
from io import StringIO
import csv

class Worklog(BaseModel):
    minutes:int=Field(ge=1,le=1440)
    day:date
    note:str=Field(default="",max_length=500)

def install_worklogs(app,connect):
    with closing(connect()) as c:
        c.execute("CREATE TABLE IF NOT EXISTS worklogs(id INTEGER PRIMARY KEY,task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,minutes INTEGER NOT NULL,day TEXT NOT NULL,note TEXT NOT NULL)");c.commit()
    @app.post("/tasks/{tid}/worklogs",status_code=201)
    def log(tid:int,p:Worklog):
        with closing(connect()) as c:
            if not c.execute("SELECT 1 FROM tasks WHERE id=?",(tid,)).fetchone():raise HTTPException(404,"Task not found")
            cur=c.execute("INSERT INTO worklogs(task_id,minutes,day,note) VALUES(?,?,?,?)",(tid,p.minutes,p.day.isoformat(),p.note));c.commit()
            return {"id":cur.lastrowid}
    @app.get("/tasks/{tid}/worklogs")
    def logs(tid:int):
        with closing(connect()) as c:
            return [dict(r) for r in c.execute("SELECT * FROM worklogs WHERE task_id=? ORDER BY day,id",(tid,))]
    @app.get("/worklogs/summary")
    def summary(start:date,end:date):
        if start>end:raise HTTPException(422,"Start must precede end")
        with closing(connect()) as c:
            rows=[dict(r) for r in c.execute("SELECT task_id,sum(minutes) AS minutes FROM worklogs WHERE day BETWEEN ? AND ? GROUP BY task_id ORDER BY task_id",(start.isoformat(),end.isoformat()))]
        return {"minutes":sum(x["minutes"] for x in rows),"tasks":rows}
    @app.get("/exports/tasks.csv")
    def export():
        output=StringIO();w=csv.writer(output);w.writerow(["id","title","priority","done"])
        with closing(connect()) as c:
            for r in c.execute("SELECT id,title,priority,done FROM tasks ORDER BY id"):
                title=r["title"];title="'"+title if title[:1] in ("=","+","-","@",chr(9),chr(13),chr(10)) else title
                w.writerow([r["id"],title,r["priority"],r["done"]])
        return StreamingResponse(iter([output.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=tasks.csv"})
