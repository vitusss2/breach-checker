import os
import re

import psycopg2
import redis
import requests
from flask import Flask, jsonify, request

import hmac
import hashlib

app = Flask(__name__)

cache = redis.Redis(
    host=os.environ["REDIS_HOST"],
    decode_responses=True,
    socket_timeout=1,
    socket_connect_timeout=1
)
CACHE_TTL = 300
CACHE_SECRET = os.environ["CACHE_SECRET"].encode()
LOG_URL = os.environ["LOG_URL"]


def connect(**options):
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        **options,
    )


conn = connect()
with conn.cursor() as cur:
    cur.execute("SELECT count(*) FROM leaked_hashes")
    print(f"W bazie jest {cur.fetchone()[0]} hashy", flush=True)
conn.close()


def find_in_db(h):
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT EXISTS (SELECT 1 FROM leaked_hashes WHERE hash = %s)",
                (h,)
            )
            return cur.fetchone()[0]
    finally:
        conn.close()

def cache_key(h):
    return hmac.new(CACHE_SECRET, h.encode(), hashlib.sha256).hexdigest()

# python3 -c 'import secrets; print(secrets.token_hex(32))'

def find_cached(h):
    key = cache_key(h)
    try:
        value = cache.get(key)
        if value is not None:
            return value == "1", "hit"
        found = find_in_db(h)
        cache.set(key, "1" if found else "0", ex=CACHE_TTL)
        return found, "miss"
    except redis.RedisError:
        return find_in_db(h), "niedostępny"


def send_to_log(h, found):
    try:
        requests.post(
            LOG_URL,
            json={"hash_prefix": h[:5], "found": found},
            timeout=1
        )
    except requests.RequestException:
        print("log: usługa niedostępna - odpowiadam bez zapisu próby", flush=True)


@app.post("/check")
def check():
    data = request.get_json(silent=True) or {}
    if "hash" not in data:
        return jsonify({"error": "brak pola 'hash'"}), 400

    h = str(data["hash"]).lower()
    if not re.fullmatch(r"[0-9a-f]{40}", h):
        return jsonify({
            "error": "pole 'hash' musi być skrótem SHA-1 (40 znaków hex)"
        }), 400

    found, cache_status = find_cached(h)
    print(f"check: hash={h[:5]}... cache={cache_status}", flush=True)
    send_to_log(h, found)
    return jsonify({"found": found})


@app.get("/health")
def health():
    # Gotowość = baza odpowiada i tabela jest czytelna; limity czasu, żeby sprawdzenie nie zawisło
    try:
        conn = connect(connect_timeout=2, options="-c statement_timeout=2000")
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM leaked_hashes LIMIT 1")
        finally:
            conn.close()
    except psycopg2.Error:
        return jsonify({"status": "brak bazy"}), 503
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
