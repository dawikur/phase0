# Copyright (c) 2026 Dawid Kurek <hello@dawikur.dev>
# Import orchestration locally to keep monkeypatch targets explicit.
# pylint: disable=import-outside-toplevel

from pathlib import Path
from threading import Event
from unittest.mock import MagicMock

import pytest

from scripts.utils.smoke import Simulator, SmokeSignals
from scripts.utils.store_screenshots import (
    Scenario,
    WindowSession,
    generate_screenshots,
)


@pytest.mark.parametrize("night_modes", ((False,), (False, True)))
def test_generate_screenshots_runs_selected_scenarios(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, night_modes: tuple[bool, ...]
) -> None:
    import scripts.utils.store_screenshots as screenshots

    scenarios = [Scenario("first", "fr255", {}), Scenario("second", "fenix7x", {})]
    monkeypatch.setattr(
        screenshots, "supported_devices", lambda _: ["fr255", "fenix7x"]
    )
    monkeypatch.setattr(screenshots, "require_capture_tools", lambda: None)
    monkeypatch.setattr(screenshots, "require_x11_display", lambda: None)
    monkeypatch.setattr(screenshots, "connect_iq_sdk_dir", lambda: tmp_path / "sdk")
    simulator = Simulator(MagicMock(), SmokeSignals(Event()), MagicMock())
    start_simulator = MagicMock(return_value=simulator)
    monkeypatch.setattr(screenshots, "start_simulator", start_simulator)
    monkeypatch.setattr(screenshots, "list_windows", lambda: {})
    monkeypatch.setattr(screenshots, "find_simulator_window", lambda **_kwargs: "0x2")
    monkeypatch.setattr(screenshots, "close_simulator_windows", lambda _owned: None)
    stop_simulator = MagicMock()
    monkeypatch.setattr(screenshots, "stop_simulator", stop_simulator)

    build_dir = tmp_path / "build"
    build_dir.mkdir()
    next_build_finished = Event()

    def build_scenario(
        scenario: Scenario, *, night_mode: bool, **_kwargs: object
    ) -> Path:
        artifact = build_dir / f"phase0-{scenario.device}_release.prg"
        artifact.write_bytes(bytes((night_mode,)))
        debug = artifact.with_name(artifact.name + ".debug.xml")
        if night_mode:
            debug.unlink(missing_ok=True)
        else:
            debug.write_text("debug", encoding="utf-8")
        settings = build_dir / f"phase0-{scenario.device}_release-settings.json"
        settings.write_text(str(night_mode), encoding="utf-8")
        if night_mode:
            next_build_finished.set()
        return settings

    def capture(scenario: Scenario, **kwargs: object) -> Path:
        settings = Path(str(kwargs["settings"]))
        night_mode = bool(kwargs["night_mode"])
        if not night_mode and True in night_modes:
            assert next_build_finished.wait(timeout=3)
        assert settings.read_text(encoding="utf-8") == str(night_mode)
        program = settings.with_name(
            settings.name.removesuffix("-settings.json") + ".prg"
        )
        assert program.read_bytes() == bytes((night_mode,))
        assert program.with_name(program.name + ".debug.xml").exists() is not night_mode
        folder = Path(str(kwargs["output_dir"]))
        filename = f"{scenario.name}-aod.png" if night_mode else f"{scenario.name}.png"
        return folder / filename

    monkeypatch.setattr(screenshots, "_build_scenario", build_scenario)
    run = MagicMock(side_effect=capture)
    monkeypatch.setattr(screenshots, "run_scenario", run)

    outputs = generate_screenshots(
        scenarios,
        manifest=tmp_path / "manifest.xml",
        make="make",
        name="phase0",
        build_dir=build_dir,
        sdk_dir=None,
        output_dir=tmp_path / "store",
        selected_names=["second"],
        night_modes=night_modes,
    )

    assert outputs == [
        tmp_path / "store" / ("second-aod.png" if night_mode else "second.png")
        for night_mode in night_modes
    ]
    start_simulator.assert_called_once_with(
        tmp_path / "sdk" / "bin" / "connectiq",
        env_overrides={"GDK_BACKEND": "x11"},
        cwd=screenshots.REPO_DIR,
    )
    stop_simulator.assert_called_once_with(simulator)
    assert [record.args[0] for record in run.call_args_list] == [scenarios[1]] * len(
        night_modes
    )
    assert [record.kwargs["night_mode"] for record in run.call_args_list] == list(
        night_modes
    )
    assert all(
        record.kwargs["window_session"] == WindowSession("0x2", {"0x2"})
        for record in run.call_args_list
    )


def test_generate_screenshots_returns_when_no_scenarios_selected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scripts.utils.store_screenshots as screenshots

    monkeypatch.setattr(screenshots, "supported_devices", lambda _: [])
    assert not generate_screenshots(
        [],
        manifest=tmp_path / "manifest.xml",
        make="make",
        name="phase0",
        build_dir=tmp_path / "build",
        sdk_dir=None,
        output_dir=tmp_path / "store",
    )


def test_generate_screenshots_stops_simulator_if_window_does_not_appear(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scripts.utils.store_screenshots as screenshots

    simulator = Simulator(MagicMock(), SmokeSignals(Event()), MagicMock())
    monkeypatch.setattr(screenshots, "supported_devices", lambda _: ["fr255"])
    monkeypatch.setattr(screenshots, "require_capture_tools", lambda: None)
    monkeypatch.setattr(screenshots, "require_x11_display", lambda: None)
    monkeypatch.setattr(screenshots, "list_windows", lambda: {})
    monkeypatch.setattr(screenshots, "start_simulator", lambda *_, **__: simulator)
    monkeypatch.setattr(
        screenshots,
        "find_simulator_window",
        MagicMock(side_effect=RuntimeError("window missing")),
    )
    stop = MagicMock()
    monkeypatch.setattr(screenshots, "stop_simulator", stop)
    monkeypatch.setattr(screenshots, "_restore_default_settings", lambda *_: None)

    with pytest.raises(RuntimeError, match="window missing"):
        generate_screenshots(
            [Scenario("preview", "fr255", {})],
            manifest=tmp_path / "manifest.xml",
            make="make",
            name="phase0",
            build_dir=tmp_path / "build",
            sdk_dir=tmp_path / "sdk",
            output_dir=tmp_path / "store",
        )

    stop.assert_called_once_with(simulator)


def test_generate_screenshots_rejects_invalid_scenarios_before_x11(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import scripts.utils.store_screenshots as screenshots

    monkeypatch.setattr(screenshots, "supported_devices", lambda _: ["fr255"])
    require_tools = MagicMock()
    monkeypatch.setattr(screenshots, "require_capture_tools", require_tools)

    with pytest.raises(ValueError, match="unsupported"):
        generate_screenshots(
            [Scenario("invalid", "fenix7x", {})],
            manifest=tmp_path / "manifest.xml",
            make="make",
            name="phase0",
            build_dir=tmp_path / "build",
            sdk_dir=tmp_path / "sdk",
            output_dir=tmp_path / "store",
        )

    require_tools.assert_not_called()
