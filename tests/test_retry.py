"""Unit tests for the retry handler (no database needed)."""

import pytest
from psycopg import OperationalError, errors
from psycopg_pool import PoolTimeout

from services import retry as retry_module
from services.retry import is_retryable, run_with_retry


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)


def flaky(exc, fail_times):
    state = {"calls": 0}

    def fn():
        state["calls"] += 1
        if state["calls"] <= fail_times:
            raise exc
        return "ok"

    return fn, state


@pytest.mark.parametrize(
    "exc",
    [
        errors.SerializationFailure(),        # SQLSTATE 40001
        OperationalError("connection lost"),  # no sqlstate = dropped connection
        errors.AdminShutdown(),               # 57P01, node shutting down
        PoolTimeout(),
    ],
)
def test_retries_transient_errors_then_succeeds(exc):
    fn, state = flaky(exc, fail_times=2)
    assert run_with_retry(fn) == "ok"
    assert state["calls"] == 3


def test_gives_up_after_max_attempts():
    fn, state = flaky(errors.SerializationFailure(), fail_times=99)
    with pytest.raises(errors.SerializationFailure):
        run_with_retry(fn, max_attempts=4)
    assert state["calls"] == 4


def test_does_not_retry_logic_errors():
    for exc in (errors.CheckViolation(), errors.ForeignKeyViolation(), ValueError("x")):
        fn, state = flaky(exc, fail_times=99)
        with pytest.raises(type(exc)):
            run_with_retry(fn)
        assert state["calls"] == 1


def test_unique_violation_only_retried_when_enabled():
    fn, state = flaky(errors.UniqueViolation(), fail_times=1)
    with pytest.raises(errors.UniqueViolation):
        run_with_retry(fn)
    assert state["calls"] == 1

    fn, state = flaky(errors.UniqueViolation(), fail_times=1)
    assert run_with_retry(fn, retry_on_unique=True) == "ok"
    assert state["calls"] == 2


def test_is_retryable_flags():
    assert is_retryable(errors.SerializationFailure())
    assert not is_retryable(errors.SyntaxError())