"""Overlap one serial build worker with a simulator consuming ready builds."""

from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from typing import TypeVar

Input = TypeVar("Input")
Output = TypeVar("Output")


@contextmanager
def prefetched_builds(
    items: Iterable[Input], build: Callable[[Input], Output]
) -> Iterator[Iterator[Output]]:
    """Schedule the next build before yielding each completed one."""
    with ThreadPoolExecutor(max_workers=1) as worker:

        def ready() -> Iterator[Output]:
            pending: Future[Output] | None = None
            for item in items:
                if pending is None:
                    pending = worker.submit(build, item)
                    continue
                completed = pending.result()
                pending = worker.submit(build, item)
                yield completed

            if pending is not None:
                yield pending.result()

        # Leave the worker joined even when the simulator fails. Builds may
        # have cleanup to do before their shared generated inputs can be reused.
        yield ready()
