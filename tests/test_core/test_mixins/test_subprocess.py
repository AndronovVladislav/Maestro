import asyncio

import pytest

from maestro.core.mixins.subprocess import SubprocessWorkerMixin


@pytest.mark.asyncio
class TestSubprocessWorkerMixin:
    async def test_run_subprocess_success(self):
        code, stdout, stderr = await SubprocessWorkerMixin._run_subprocess(
            "echo", "hello"
        )
        assert code == 0
        assert stdout.strip() == "hello"
        assert stderr.strip() == ""

    async def test_run_subprocess_with_input(self):
        code, stdout, stderr = await SubprocessWorkerMixin._run_subprocess(
            "cat", input_data=b"foo\nbar\n"
        )
        assert code == 0
        assert stdout == "foo\nbar\n"
        assert stderr == ""

    async def test_run_subprocess_timeout(self):
        with pytest.raises(asyncio.TimeoutError):
            await SubprocessWorkerMixin._run_subprocess("sleep", "10", timeout=0.0001)
