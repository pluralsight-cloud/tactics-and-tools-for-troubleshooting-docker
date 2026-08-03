import os
import time
import json
import socket

import psycopg2
import redis

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "appdb")
DB_USER = os.environ.get("DB_USER", "appuser")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "apppassword")

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))

WORKER_NAME = os.environ.get("WORKER_NAME", socket.gethostname())


def connect_db(retries=10, delay=3):
    last_error = None
    for attempt in range(retries):
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
            )
            conn.autocommit = True
            print(f"[worker] connected to db at {DB_HOST}:{DB_PORT}", flush=True)
            return conn
        except psycopg2.OperationalError as e:
            last_error = e
            print(
                f"[worker] db connection attempt {attempt + 1}/{retries} failed: {e}",
                flush=True,
            )
            time.sleep(delay)
    raise last_error


def connect_redis(retries=10, delay=3):
    last_error = None
    for attempt in range(retries):
        try:
            r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            r.ping()
            print(f"[worker] connected to redis at {REDIS_HOST}:{REDIS_PORT}", flush=True)
            return r
        except redis.exceptions.ConnectionError as e:
            last_error = e
            print(
                f"[worker] redis connection attempt {attempt + 1}/{retries} failed: {e}",
                flush=True,
            )
            time.sleep(delay)
    raise last_error


def main():
    db_conn = connect_db()
    r = connect_redis()

    print(f"[worker] {WORKER_NAME} ready, waiting for tasks on 'tasks' queue...", flush=True)

    while True:
        # Blocks until a task is available
        result = r.blpop("tasks", timeout=30)
        if result is None:
            continue

        _, raw_task = result
        task = json.loads(raw_task)
        task_name = task.get("task_name", "unnamed-task")

        print(f"[worker] processing task: {task_name}", flush=True)

        with db_conn.cursor() as cur:
            cur.execute(
                "INSERT INTO processed_tasks (task_name, processed_by) VALUES (%s, %s);",
                (task_name, WORKER_NAME),
            )

        print(f"[worker] finished task: {task_name}", flush=True)


if __name__ == "__main__":
    main()
