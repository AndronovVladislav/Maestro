import asyncio

import pytest

from maestro.core.base import ImproperUsage
from tests.test_core.mocks import DummyFailingWorker, DummyIO, DummyWorker


@pytest.mark.asyncio
class TestBaseWorker:
    @pytest.fixture
    def worker(self) -> DummyWorker:
        return DummyWorker()

    @pytest.fixture
    def failing_worker(self) -> DummyFailingWorker:
        return DummyFailingWorker("failing")

    async def test_start_sets_task_and_runs_worker(self, worker: DummyWorker):
        task = await worker.start()
        await worker.wait()
        assert worker.started
        assert not worker.running
        assert worker.completed
        assert worker.was_run
        assert not worker.abort_handled
        assert isinstance(task, asyncio.Task)

    async def test_start_only_once(self, worker: DummyWorker):
        task1 = await worker.start()
        task2 = await worker.start()
        assert task1 is task2

    async def test_stop_before_start_raises(self, worker: DummyWorker):
        with pytest.raises(ImproperUsage):
            await worker.stop()

    async def test_wait_before_start_raises(self, worker: DummyWorker):
        with pytest.raises(ImproperUsage):
            await worker.wait()

    async def test_wait_with_timeout(self):
        class SlowWorker(DummyWorker):
            async def _run(self) -> None:
                await asyncio.sleep(0.01)

        worker = SlowWorker()
        await worker.start()
        result = await worker.wait(timeout=0.001)
        assert result is None

    async def test_exception_does_not_prevent_on_abort(
        self, failing_worker: DummyFailingWorker
    ):
        await failing_worker.start()
        with pytest.raises(RuntimeError):
            await failing_worker.wait(return_exception=False)

    async def test_return_exception_flag(self, failing_worker: DummyFailingWorker):
        await failing_worker.start()
        assert isinstance(
            await failing_worker.wait(return_exception=True), RuntimeError
        )

    async def test_read_input_returns_none_if_input_is_none(self, worker: DummyWorker):
        assert await worker._read_input() is None

    async def test_write_output_does_nothing_if_output_is_none(
        self, worker: DummyWorker
    ):
        assert await worker._write_output("anything") is None

    async def test_read_input_calls_io(self):
        io = DummyIO()
        worker = DummyWorker(input_=io)
        result = await worker._read_input()
        assert result == "test-input"
        assert io.read_called is True

    async def test_write_output_calls_io(self):
        io = DummyIO()
        worker = DummyWorker(output=io)
        await worker._write_output("output-value")
        assert io.written_value == "output-value"

    async def test_stop_cancels_task(self):
        class BlockingWorker(DummyWorker):
            async def _run(self) -> None:
                await asyncio.Event().wait()

        worker = BlockingWorker()
        await worker.start()
        await asyncio.sleep(0)
        await worker.stop()
        await asyncio.sleep(0)

        assert worker._task.cancelled()
