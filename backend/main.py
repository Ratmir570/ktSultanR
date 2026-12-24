import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = "health.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS health_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            sleep_hours REAL NOT NULL,
            steps INTEGER NOT NULL,
            pulse INTEGER NOT NULL,
            meds_taken BOOLEAN NOT NULL DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

init_db()

class LogCreate(BaseModel):
    log_date: str
    sleep_hours: float
    steps: int
    pulse: int

class LogUpdate(BaseModel):
    meds_taken: bool

@app.get("/api/logs")
def get_logs():
    conn = get_db()
    rows = conn.execute("SELECT * FROM health_logs ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.post("/api/logs")
def create_log(item: LogCreate):
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO health_logs (log_date, sleep_hours, steps, pulse, meds_taken) VALUES (?, ?, ?, ?, ?)",
        (item.log_date, item.sleep_hours, item.steps, item.pulse, False)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id, **item.model_dump(), "meds_taken": False}

@app.put("/api/logs/{log_id}")
def update_log(log_id: int, item: LogUpdate):
    conn = get_db()
    cursor = conn.execute(
        "UPDATE health_logs SET meds_taken = ? WHERE id = ?",
        (item.meds_taken, log_id)
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    return {"status": "updated"}

@app.delete("/api/logs/{log_id}")
def delete_log(log_id: int):
    conn = get_db()
    cursor = conn.execute("DELETE FROM health_logs WHERE id = ?", (log_id,))
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    return {"status": "deleted"}
