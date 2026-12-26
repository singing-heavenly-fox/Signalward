from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler


class SchedulerManager:
    """Wrapper around APScheduler's AsyncIOScheduler."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def add_job(self, func, trigger, **kwargs):
        return self.scheduler.add_job(func, trigger=trigger, **kwargs)

    def get_jobs(self):
        return self.scheduler.get_jobs()
