import asyncio

import pytest

from maestro.group.utils import AsyncDict, run_limited


@pytest.mark.asyncio
async def test_run_without_semaphore():
    async def coro():
        return 42

    assert await run_limited(None, coro()) == 42


@pytest.mark.asyncio
async def test_run_with_semaphore_limits_parallelism():
    semaphore = asyncio.Semaphore(1)
    started_at = []
    finished_at = []

    async def limited_coro(i):
        started_at.append((i, asyncio.get_event_loop().time()))
        await asyncio.sleep(0.01)
        finished_at.append((i, asyncio.get_event_loop().time()))
        return i

    results = await asyncio.gather(
        run_limited(semaphore, limited_coro(1)),
        run_limited(semaphore, limited_coro(2)),
    )

    assert results == [1, 2]

    first_finished = finished_at[0][1]
    second_started = started_at[1][1]
    assert second_started >= first_finished


@pytest.mark.asyncio
class TestAsyncDict:
    async def test_set_and_values(self):
        d = AsyncDict[str, int]()
        await d.set("a", 1)
        await d.set("b", 2)
        values = await d.values()
        assert set(values) == {1, 2}

    async def test_pop_existing_key(self):
        d = AsyncDict({"x": 10})
        result = await d.pop("x")
        assert result == 10
        assert await d.values() == []

    async def test_pop_with_default(self):
        d = AsyncDict()
        result = await d.pop("missing", default=42)
        assert result == 42

    async def test_pop_without_default_raises(self):
        d = AsyncDict()
        with pytest.raises(KeyError):
            await d.pop("nope")
