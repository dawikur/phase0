import unittest
from threading import Event

from scripts.utils.build_pipeline import prefetched_builds


class BuildPipelineTest(unittest.TestCase):
    def test_prefetches_next_device_while_consuming_the_previous_one(self) -> None:
        second_started = Event()
        allow_second_to_finish = Event()

        def build(device: str) -> str:
            if device == "second":
                second_started.set()
                if not allow_second_to_finish.wait(timeout=3):
                    raise TimeoutError("The simulator did not consume the first build")
            return f"{device}.prg"

        with prefetched_builds(("first", "second"), build) as ready:
            try:
                self.assertEqual(next(ready), "first.prg")
                self.assertTrue(second_started.wait(timeout=3))
            finally:
                allow_second_to_finish.set()
            self.assertEqual(list(ready), ["second.prg"])

    def test_preserves_order_for_empty_and_single_device_runs(self) -> None:
        for devices in ((), ("first",)):
            with (
                self.subTest(devices=devices),
                prefetched_builds(devices, str) as ready,
            ):
                self.assertEqual(list(ready), list(devices))
