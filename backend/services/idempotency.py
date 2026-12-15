
import hashlib
import json

from psycopg.types.json import Jsonb


def compute_hash(payload: dict) -> str:
    serialized = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def check_idempotency(conn, key: str, payload: dict):
    req_hash = compute_hash(payload)

    result = conn.execute(
        """
        SELECT request_hash, response_body
        FROM idempotency_keys
        WHERE key = %s
        """,
        (key,)
    )

    row = result.fetchone()

    if row:
        saved_hash, saved_response = row[0], row[1]

        if saved_hash != req_hash:
            raise ValueError(
                "Idempotency-Key reused with different request payload!"
            )

        return saved_response

    return None


def save_idempotency(conn, key: str, payload: dict, response_body: dict):
    req_hash = compute_hash(payload)

    conn.execute(
        """
        INSERT INTO idempotency_keys
        (key, request_hash, response_body)
        VALUES (%s, %s, %s)
        """,
        (key, req_hash, Jsonb(response_body))
    )
