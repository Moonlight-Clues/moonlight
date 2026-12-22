"""Ticket LANES1 (MAIN 17). A lane that fails must not leave another lane waiting for ever.

engine._in_lanes starts lane n only when lane n-1 has begun. When a lane fails, the queued lanes are cancelled, and a
cancelled lane never says "begun". A lane already running behind it then waits for ever and the pool never closes.
This is the hang of tests/test_engine.py::test_a_problem_with_one_protein_is_still_raised.

A stand-in pool fixes who is running and who is queued, so nothing is left to luck. No network.
"""

import threading
from concurrent.futures import Future

import pytest

from moonlight import engine

QUEUED = 1
WAIT = 5  # seconds


class StandInPool:
    """Lane 0 and lane 2 run at once, each on its own thread. Lane 1 stays in the queue."""

    def __init__(self, max_workers=None):
        self.threads = {}
        self.futures = []
        self.stuck = []

    def submit(self, call, *args):
        number = len(self.futures)
        answer = Future()
        self.futures.append(answer)
        if number != QUEUED:
            answer.set_running_or_notify_cancel()  # running: cancel() cannot stop it

            def run():
                try:
                    answer.set_result(call(*args))
                except BaseException as problem:
                    answer.set_exception(problem)

            # daemon: a thread left waiting must not stop the test run from ending
            self.threads[number] = threading.Thread(target=run, daemon=True)
            self.threads[number].start()
        return answer

    def __enter__(self):
        return self

    def __exit__(self, *problem):
        for number, thread in self.threads.items():
            thread.join(WAIT)
            if thread.is_alive():
                self.stuck.append(number)
        return False


def test_a_failed_lane_does_not_leave_a_running_lane_waiting(monkeypatch):
    pools = []

    def make(max_workers=None):
        pools.append(StandInPool(max_workers))
        return pools[-1]

    monkeypatch.setattr(engine, "ThreadPoolExecutor", make)

    def work(number):
        if number == 0:
            raise ValueError("boom")
        return number

    with pytest.raises(ValueError, match="boom"):
        engine._in_lanes(3, work)
    (pool,) = pools
    assert pool.futures[QUEUED].cancelled()
    assert pool.stuck == [], f"lanes still waiting after {WAIT} s: {pool.stuck}"
