import random
import time

from psycopg import errors

MAX_ATTEMPTS = 5


def run_with_retry(fn, max_attempts=MAX_ATTEMPTS):
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except (errors.SerializationFailure, errors.UniqueViolation):
            if attempt == max_attempts:
                raise
            time.sleep(min(0.05 * 2**attempt, 1) + random.uniform(0, 0.05))