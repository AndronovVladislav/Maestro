from typing import Any

import pytest

from maestro.core.base import BaseWorker
from maestro.group.task import Task
from tests.test_group.mocks import DummyWorker


class DummyTask(Task[str]):
    def __init__(self, workers: list[BaseWorker], **kwargs: Any):
        super().__init__(input_="dummy", workers=workers, name="dummy-task", **kwargs)
        self.output_written: dict[str, str] | None = None

    async def _write_output(self, value: dict[str, str]) -> None:
        self.output_written = value


@pytest.mark.asyncio
class TestTask:
    async def test_collects_and_writes_output(self):
        w1 = DummyWorker("w1", "A")
        w2 = DummyWorker("w2", "B")
        task = DummyTask([w1, w2])

        await task.start()
        await task.wait()

        assert task.output_written is None

    async def test_propagates_exceptions(self):
        w1 = DummyWorker("w1", "A", raise_exc=True)
        w2 = DummyWorker("w2", "B")
        task = DummyTask([w1, w2], fail_fast=True)

        await task.start()
        with pytest.raises(RuntimeError, match="wait failed for w1"):
            await task.wait()
