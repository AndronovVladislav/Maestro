import asyncio

import pytest
from _pytest.logging import LogCaptureFixture

from maestro.core.mixins.polling import PollingWorkerMixin


class DummyFailingWorker(PollingWorkerMixin):
    def __init__(self, interval: float = 0, **kwargs):
        super().__init__(interval=interval, name="dummy-failing", **kwargs)

    async def _step(self) -> None:
        raise RuntimeError("boom")


class DummyPollingWorker(PollingWorkerMixin):
    def __init__(self, interval: float = 0, **kwargs):
        super().__init__(interval=interval, name="dummy-polling", **kwargs)
        self.steps = 0

    async def _step(self) -> None:
        self.steps += 1


@pytest.mark.asyncio
class TestPollingWorker:
    async def test_runs_multiple_steps_until_stopped(self):
        worker = DummyPollingWorker()
        await worker.start()

        await asyncio.sleep(0.005)
        await worker.stop()
        await worker.wait()

        assert worker.steps >= 2
        assert not worker.running
        assert worker.completed

    async def test_stop_sets_event_and_calls_base_stop(self):
        worker = DummyPollingWorker()

        await worker.start()
        await worker.stop()

        assert worker._stop_event.is_set()
        assert worker._task.cancelling()

    async def test_exception_in_step_logged(self, caplog: LogCaptureFixture):
        worker = DummyFailingWorker(interval=0.001)

        await worker.start()
        await asyncio.sleep(0.005)
        await worker.stop()
        await worker.wait()

        assert all(message == "boom" for message in caplog.messages)
