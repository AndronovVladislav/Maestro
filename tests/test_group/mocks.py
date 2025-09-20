import asyncio

from maestro.core.base import BaseWorker
from maestro.core.protocols import IO


class DummyWorker(BaseWorker[None, str]):
    def __init__(self, name: str, result: str, raise_exc: bool = False):
        super().__init__(name=name)
        self._result = result
        self._raise_exc = raise_exc

    async def _run(self) -> None:
        if self._raise_exc:
            raise RuntimeError(f"failed {self.name}")

    async def wait(
        self, timeout: int | None = None, *, return_exception: bool = True
    ) -> str:
        if self._raise_exc:
            exception = RuntimeError(f"wait failed for {self.name}")
            if return_exception:
                return exception
            raise exception
        return self._result


class InMemoryIO[T](IO[T]):
    def __init__(self):
        self._queue = asyncio.Queue()

    async def read(self, *, nowait: bool = False) -> T:
        if nowait:
            return self._queue.get_nowait()
        return await self._queue.get()

    async def write(self, value: T) -> None:
        await self._queue.put(value)
