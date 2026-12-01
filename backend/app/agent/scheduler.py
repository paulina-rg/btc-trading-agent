"""UTC daily scheduling and cancelable standard-library waits."""

from datetime import timedelta
from threading import Event, Thread


def scheduled_at(now):
    return now.replace(hour=0, minute=5, second=0, microsecond=0)


def next_daily(now):
    due = scheduled_at(now)
    return due if now < due else due + timedelta(days=1)


class Scheduler:
    def __init__(self, agent):
        self.agent = agent
        self.cancel = Event()
        self.wake = Event()
        self.thread = None
        self.attempted_day = None

    def tick(self):
        now = self.agent.dependencies.clock()
        if self.cancel.is_set() or now < scheduled_at(now):
            return {"status": "WAITING"}
        if self.agent.controls.read()["state"]["status"] != "RUNNING":
            return {"status": "WAITING"}
        if self.attempted_day == now.date():
            return {"status": "WAITING"}
        result = self.agent.cycle()
        if result.get("reason") != "CYCLE_ACTIVE":
            self.attempted_day = now.date()
        return result

    def notify_start(self):
        self.attempted_day = None
        self.wake.set()

    def _run(self):
        while not self.cancel.is_set():
            self.tick()
            now = self.agent.dependencies.clock()
            self.wake.wait(max(1, (next_daily(now) - now).total_seconds()))
            self.wake.clear()

    def start(self):
        if self.thread is not None and self.thread.is_alive():
            return
        self.cancel.clear()
        self.thread = Thread(target=self._run, name="agent-015a-scheduler", daemon=True)
        self.thread.start()

    def stop(self, timeout=1):
        self.cancel.set()
        self.wake.set()
        if self.thread is not None:
            self.thread.join(timeout)
        return self.thread is None or not self.thread.is_alive()
