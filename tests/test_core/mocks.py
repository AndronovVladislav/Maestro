import asyncio

from maestro.core.base import BaseWorker
from maestro.core.protocols import IO


class DummyWorker(BaseWorker[None, None]):
    def __init__(self, **kwargs):
        super().__init__("dummy", **kwargs)
        self.was_run = False
        self.abort_handled = False

    async def _run(self) -> None:
        self.was_run = True
        await asyncio.sleep(0.01)

    async def _on_abort(self) -> None:
        self.abort_handled = True


class DummyIO(IO[str]):
    def __init__(self):
        self.read_called = False
        self.written_value: str | None = None

    async def read(self, nowait: bool = False) -> str:
        self.read_called = True
        return "test-input"

    async def write(self, value: str) -> None:
        self.written_value = value


class DummyFailingWorker(BaseWorker[int, int]):
    async def _run(self) -> None:
        raise RuntimeError("test error")
