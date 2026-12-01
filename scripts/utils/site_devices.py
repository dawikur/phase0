# Copyright (c) 2026 Dawid Kurek <hello@dawikur.dev>

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TypedDict

from data.devices import DEVICES, Device, ScreenType
from scripts.utils.manifest import CONNECT_IQ_NAMESPACE, supported_connect_iq_ids


class DeviceMemoryData(TypedDict):
    watchFace: int


class DeviceData(TypedDict):
    connectIqId: str
    productId: str
    supported: bool
    unsupportedReason: str | None
    resolution: dict[str, int]
    screenShape: str
    screenType: str
    memory: DeviceMemoryData
    apiVersion: str


def _api_version(version: str) -> tuple[int, ...]:
    return tuple(map(int, (version + ".0.0").split(".")[:3]))


def device_data(manifest_xml: Path = Path("manifest.xml.tmpl")) -> list[DeviceData]:
    supported_ids = set(supported_connect_iq_ids(manifest_xml))
    application = ET.parse(manifest_xml).find(".//iq:application", CONNECT_IQ_NAMESPACE)
    assert application is not None
    minimum_version = application.attrib["minApiLevel"]
    minimum_api_version = _api_version(minimum_version)

    def unsupported_reason(device: Device) -> str | None:
        if device.connect_iq_id in supported_ids:
            return None
        if _api_version(device.api_version) < minimum_api_version:
            return (
                f"phase0 requires Connect IQ API {minimum_version} or later. "
                f"This device lists API {device.api_version}."
            )
        if device.screen_type == ScreenType.MIP2:
            return "phase0 has no display profile for two-color MIP screens."
        if device.screen_type == ScreenType.MIP8:
            return "phase0 has no display profile for eight-color MIP screens."
        if device.supports_touch is None:
            return (
                "phase0 requires verified Connect IQ touch input capabilities. "
                "This model's touch input profile is unverified."
            )
        return (
            "phase0 is unavailable for this model. "
            "No specific compatibility limitation is documented."
        )

    return [
        {
            "connectIqId": device.connect_iq_id,
            "productId": device.product_id,
            "supported": device.connect_iq_id in supported_ids,
            "unsupportedReason": unsupported_reason(device),
            "resolution": {
                "height": device.resolution.height,
                "width": device.resolution.width,
            },
            "screenShape": device.screen_shape.value,
            "screenType": device.screen_type.value,
            "memory": {
                "watchFace": device.memory.watch_face,
            },
            "apiVersion": device.api_version,
        }
        for device in DEVICES
    ]


def write_devices_js(
    devices: list[DeviceData],
    output: Path,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(devices, indent=2, sort_keys=True)
    output.write_text(f"window.PHASE_DEVICES = {payload};\n", encoding="utf-8")


def build_site_devices(
    manifest_xml: Path = Path("manifest.xml.tmpl"),
    output: Path = Path("build/site/devices-data.js"),
) -> None:
    write_devices_js(device_data(manifest_xml), output)
