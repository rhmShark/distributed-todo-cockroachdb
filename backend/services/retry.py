
import random
import time

from psycopg import OperationalError, errors
from psycopg_pool import PoolTimeout

MAX_ATTEMPTS = 5


def is_retryable(exc, retry_on_unique=False):
    if isinstance(exc, errors.UniqueViolation):
        return retry_on_unique

    if isinstance(
            exc,
            (
                    errors.SerializationFailure,
                    OperationalError,
                    errors.AdminShutdown,
                    PoolTimeout,
            ),
    ):
        return True

    return False


def run_with_retry(
        fn,
        max_attempts=MAX_ATTEMPTS,
        retry_on_unique=False,
):
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()

        except Exception as exc:
            if not is_retryable(exc, retry_on_unique):
                raise

            if attempt == max_attempts:
                raise

            delay = min(0.05 * 2**attempt, 1)
            time.sleep(delay + random.uniform(0, 0.05))
