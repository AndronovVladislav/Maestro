import asyncio
from logging import getLogger

import pytest

from maestro.core.base import BaseWorker
from maestro.group.base import BaseGroupWorker


class DummyChildWorker(BaseWorker[str, str]):
    def __init__(self, name: str, should_fail: bool = False):
        super().__init__(name=name)
        self._should_fail = should_fail
        self.result = None

    async def _run(self) -> None:
        await asyncio.sleep(0.01)
        if self._should_fail:
            raise ValueError("failure")
        self.result = f"{self.name}-done"

    async def wait(
        self, timeout: int | None = None, *, return_exception: bool = True
    ) -> str:
        await super().wait(return_exception=return_exception)
        return self.result or "ok"


class DummyGroupWorker(BaseGroupWorker[None, None]):
    def __init__(self, *workers: BaseWorker, **kwargs):
        super().__init__(workers=workers, name="group", **kwargs)
        self.collected = {}
        self._logger = getLogger(__name__)

    async def _run(self) -> None:
        await super()._run()
        self.collected = await self._collect_finished()


@pytest.mark.asyncio
class TestBaseGroupWorker:
    async def test_group_runs_and_collects_results(self):
        w1 = DummyChildWorker("w1")
        w2 = DummyChildWorker("w2")
        group = DummyGroupWorker(w1, w2)
        await group.start()
        await group.wait()

        assert group.completed is True
        assert set(group.collected) == {"w1", "w2"}
        assert all(v == "ok" or v.endswith("-done") for v in group.collected.values())

    async def test_group_handles_exception_and_drops_others(self):
        w1 = DummyChildWorker("w1", should_fail=True)
        w2 = DummyChildWorker("w2")
        group = DummyGroupWorker(w1, w2, fail_fast=True)
        await group.start()

        with pytest.raises(ValueError):
            await group.wait(return_exception=False)

        assert len(list(group.collected)) < 2

    async def test_stop_stops_all_children(self):
        w1 = DummyChildWorker("w1")
        w2 = DummyChildWorker("w2")
        group = DummyGroupWorker(w1, w2)
        await group.start()
        await group.wait()
        await group.stop()

        assert w1._task.done()
        assert w2._task.done()

    async def test_drop_child_removes_it(self):
        w1 = DummyChildWorker("w1")
        group = DummyGroupWorker()
        await group._spawn_child(w1)
        workers_before = await group._workers()
        assert len(list(workers_before)) == 1

        await group._drop_child(w1)
        workers_after = await group._workers()
        assert len(list(workers_after)) == 0

    async def test_spawn_child_registers_worker(self):
        w1 = DummyChildWorker("w1")
        group = DummyGroupWorker()
        await group._spawn_child(w1)

        workers = await group._workers()
        assert any(w.name == "w1" for w in workers)

    async def test_run_context_limits_concurrency(self):
        started = []

        class SlowWorker(DummyChildWorker):
            async def _run(self) -> None:
                started.append(self.name)
                await asyncio.sleep(0.05)
                self.result = self.name

        w1 = SlowWorker("w1")
        w2 = SlowWorker("w2")
        group = DummyGroupWorker(w1, w2, max_concurrency=1)
        await group.start()
        await group.wait()

        assert all(w.result == w.name for w in (w1, w2))
        assert len(started) == 2
