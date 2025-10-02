import argparse
import sys
import uuid
import json
import os
from datetime import datetime, date

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except Exception:
    MYSQL_AVAILABLE = False

TASKS_FILE = "tasks.json"
PRIORITY_LEVELS = ["Low", "Medium", "High"]
STATUS_LEVELS = ["Pending", "In Progress", "Completed"]

# --------------------------
# Task class
# --------------------------
class Task:
    def __init__(self, title, description, due_date, priority,
                 status="Pending", task_id=None, created_at=None):
        if priority not in PRIORITY_LEVELS:
            raise ValueError("Invalid priority")
        if status not in STATUS_LEVELS:
            raise ValueError("Invalid status")

        # Parse only if due_date is string
        if isinstance(due_date, str):
            due_date = datetime.strptime(due_date, "%Y-%m-%d").date()
        elif not isinstance(due_date, date):
            raise ValueError("due_date must be str or datetime.date")
        self.due_date = due_date

        # Handle created_at strings from JSON or datetime from MySQL
        if isinstance(created_at, str):
            self.created_at = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
        else:
            self.created_at = created_at or datetime.now()

        self.id = task_id or str(uuid.uuid4())
        self.title = title
        self.description = description
        self.priority = priority
        self.status = status

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date.strftime("%Y-%m-%d") if isinstance(self.due_date, date) else self.due_date,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if isinstance(self.created_at, datetime) else self.created_at
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            title=d.get("title"),
            description=d.get("description"),
            due_date=d.get("due_date"),
            priority=d.get("priority"),
            status=d.get("status"),
            task_id=d.get("id"),
            created_at=d.get("created_at")
        )

# --------------------------
# TaskManager class
# --------------------------
class TaskManager:
    def __init__(self, db_url=None):
        self.db_url = db_url or os.environ.get("DATABASE_URL")
        self._use_db = False
        self._db_conn = None

        if self.db_url and MYSQL_AVAILABLE:
            try:
                self._connect_db()
                self._ensure_table()
                self._use_db = True
            except Exception as e:
                print(f"DB connect failed: {e}. Using JSON fallback.", file=sys.stderr)
        else:
            self._tasks_cache = self._load_tasks_from_file()

    def _connect_db(self):
        if not self.db_url.startswith("mysql://"):
            raise ValueError("Invalid DATABASE_URL")
        without_scheme = self.db_url.replace("mysql://", "")
        creds, dbname = without_scheme.split("/", 1)
        userpass, hostport = creds.split("@")
        user, password = userpass.split(":")
        host, port = hostport.split(":")
        self._db_conn = mysql.connector.connect(
            user=user, password=password,
            host=host, port=int(port),
            database=dbname
        )

    def _ensure_table(self):
        sql = """
        CREATE TABLE IF NOT EXISTS tasks (
            id VARCHAR(64) PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            description TEXT,
            due_date DATE NOT NULL,
            priority VARCHAR(10) NOT NULL,
            status VARCHAR(20) NOT NULL,
            created_at DATETIME NOT NULL
        );
        """
        cur = self._db_conn.cursor()
        cur.execute(sql)
        self._db_conn.commit()

    def _load_tasks_from_file(self):
        try:
            with open(TASKS_FILE, "r") as f:
                return [Task.from_dict(x) for x in json.load(f)]
        except:
            return []

    def _save_tasks_to_file(self):
        with open(TASKS_FILE, "w") as f:
            json.dump([t.to_dict() for t in self._tasks_cache], f, indent=2)

    def add_task(self, task: Task):
        if self._use_db:
            sql = """INSERT INTO tasks
                     (id, title, description, due_date, priority, status, created_at)
                     VALUES (%s,%s,%s,%s,%s,%s,%s)"""
            cur = self._db_conn.cursor()
            cur.execute(sql, (task.id, task.title, task.description,
                              task.due_date, task.priority, task.status,
                              task.created_at))
            self._db_conn.commit()
        else:
            self._tasks_cache.append(task)
            self._save_tasks_to_file()

    def list_tasks(self):
        if self._use_db:
            cur = self._db_conn.cursor(dictionary=True)
            cur.execute("SELECT * FROM tasks")
            return [Task.from_dict(row) for row in cur.fetchall()]
        else:
            return self._tasks_cache

    def complete_task(self, task_id: str):
        if self._use_db:
            cur = self._db_conn.cursor()
            cur.execute("UPDATE tasks SET status='Completed' WHERE id=%s", (task_id,))
            self._db_conn.commit()
            return cur.rowcount > 0
        else:
            for t in self._tasks_cache:
                if t.id == task_id:
                    t.status = "Completed"
                    self._save_tasks_to_file()
                    return True
            return False

    def delete_task(self, task_id: str):
        if self._use_db:
            cur = self._db_conn.cursor()
            cur.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
            self._db_conn.commit()
            return cur.rowcount > 0
        else:
            before = len(self._tasks_cache)
            self._tasks_cache = [t for t in self._tasks_cache if t.id != task_id]
            self._save_tasks_to_file()
            return len(self._tasks_cache) < before

# --------------------------
# CLI Functions
# --------------------------
def print_task(t: Task):
    print(f"[{t.id}] {t.title} ({t.status}) due {t.due_date}, priority {t.priority}")

def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Add
    add_p = subparsers.add_parser("add")
    add_p.add_argument("title")
    add_p.add_argument("description")
    add_p.add_argument("due_date")
    add_p.add_argument("priority", choices=PRIORITY_LEVELS)
    add_p.add_argument(
    "--status",
    choices=STATUS_LEVELS,
    default="Pending",
    help="Task status (default: Pending)"
    )

    # List
    subparsers.add_parser("list")

    # Complete
    comp_p = subparsers.add_parser("complete")
    comp_p.add_argument("id")

    # Delete
    del_p = subparsers.add_parser("delete")
    del_p.add_argument("id")

    args = parser.parse_args()
    tm = TaskManager()

    if args.command == "add":
        task = Task(args.title, args.description, args.due_date, args.priority, status=args.status)
        tm.add_task(task)
        print("Added:", task.id)
    elif args.command == "list":
        for t in tm.list_tasks():
            print_task(t)
    elif args.command == "complete":
        if tm.complete_task(args.id):
            print("Task completed.")
        else:
            print("Task not found.")
    elif args.command == "delete":
        if tm.delete_task(args.id):
            print("Task deleted.")
        else:
            print("Task not found.")


if __name__ == "__main__":
    main()
