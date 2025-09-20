import asyncio
from typing import Any

import pytest

from maestro.core.base import BaseWorker
from maestro.core.exceptions import IncorrectConfiguring
from maestro.core.protocols import IO
from maestro.group.orchestrator import Orchestrator
from tests.test_group.mocks import DummyWorker, InMemoryIO


class DummyInstructionsInput(IO[dict]):
    def __init__(self, items: list[dict]):
        self._items = items

    async def read(self, nowait: bool = False) -> dict:
        if not self._items:
            raise asyncio.QueueEmpty
        return self._items.pop(0)

    async def write(self, value: dict) -> None:
        pass


class DummyInput(IO[str]):
    def __init__(self) -> None:
        self._written: list[str] = []

    async def read(self, nowait: bool = False) -> str:
        return self._written[0]

    async def write(self, value: str) -> None:
        self._written.append(value)

    def written(self) -> list[str]:
        return self._written


class EchoWorker(BaseWorker[str, str]):
    def __init__(self, *, input_: IO[str], output: IO[str]) -> None:
        super().__init__(name="echo", input_=input_, output=output)

    async def _run(self) -> None:
        await self._write_output(await self._read_input())


class DummyOrchestrator(Orchestrator[None]):
    def __init__(self, **kwargs: Any):
        super().__init__(InMemoryIO, interval=0, name="dummy-orchestator", **kwargs)
        self._written: list[Any] = []

    async def _write_output(self, value: dict[str, Any]) -> None:
        self._written.append(value)

    def written(self) -> list[Any]:
        return self._written

    def _factory(self, input_: IO) -> DummyWorker:
        return EchoWorker(input_=input_, output=self._output)


@pytest.mark.asyncio
class TestOrchestrator:
    async def test_raises_if_no_input(self):
        with pytest.raises(
            IncorrectConfiguring, match="can't have factory without input queue"
        ):
            DummyOrchestrator()

    async def test_spawns_from_input_and_writes_output(self):
        out = DummyInput()

        factory_input = ["hello", "world"]

        input_queue = DummyInstructionsInput(factory_input)
        group = DummyOrchestrator(input_=input_queue, output=out)

        await group._step()
        await asyncio.sleep(0.01)
        await group._step()

        output = out.written()
        assert output == ["hello", "world"]
