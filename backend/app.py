import os
import time
import json

import psycopg2
import redis
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app) 

# Environmental variables
DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "appdb")
DB_USER = os.environ.get("DB_USER", "appuser")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "apppassword")

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def get_db_connection(retries=5, delay=2):
    last_error = None
    for attempt in range(retries):
        try:
            return psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
            )
        except psycopg2.OperationalError as e:
            last_error = e
            time.sleep(delay)
    raise last_error


def get_redis_connection():
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "backend"})


@app.route("/api/items", methods=["GET"])
def list_items():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, created_at FROM items ORDER BY id;")
            rows = cur.fetchall()
        items = [
            {"id": r[0], "name": r[1], "created_at": r[2].isoformat()} for r in rows
        ]
        return jsonify(items)
    finally:
        conn.close()


@app.route("/api/items", methods=["POST"])
def add_item():
    data = request.get_json(force=True)
    name = data.get("name")
    if not name:
        return jsonify({"error": "name is required"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO items (name) VALUES (%s) RETURNING id;", (name,)
            )
            new_id = cur.fetchone()[0]
            conn.commit()
        return jsonify({"id": new_id, "name": name}), 201
    finally:
        conn.close()


@app.route("/api/processed-tasks", methods=["GET"])
def list_processed_tasks():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, task_name, processed_by, processed_at "
                "FROM processed_tasks ORDER BY id DESC LIMIT 20;"
            )
            rows = cur.fetchall()
        tasks = [
            {
                "id": r[0],
                "task_name": r[1],
                "processed_by": r[2],
                "processed_at": r[3].isoformat(),
            }
            for r in rows
        ]
        return jsonify(tasks)
    finally:
        conn.close()


@app.route("/api/cache/<key>", methods=["GET"])
def get_cache(key):
    r = get_redis_connection()
    value = r.get(key)
    return jsonify({"key": key, "value": value})


@app.route("/api/cache/<key>", methods=["POST"])
def set_cache(key):
    data = request.get_json(force=True)
    value = data.get("value", "")
    r = get_redis_connection()
    r.set(key, value, ex=300)  # expires in 5 minutes
    return jsonify({"key": key, "value": value, "ttl": 300})


@app.route("/api/tasks", methods=["POST"])
def queue_task():
    data = request.get_json(force=True)
    task_name = data.get("task_name", "unnamed-task")

    r = get_redis_connection()
    r.rpush("tasks", json.dumps({"task_name": task_name}))
    return jsonify({"queued": task_name}), 202


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
