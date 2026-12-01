# Copyright (c) 2026 Dawid Kurek <hello@dawikur.dev>

from collections.abc import Iterable
from enum import IntEnum, auto, unique
from typing import Any, cast

from .colors import Colors
from .model import Array, Select, Settings, Single
from .options import StableOptions
from .source import Datum, Source


@unique
class Options(StableOptions):
    AUTO = auto()
    NONE = auto()
    GLOBAL = auto()

    ALARM = auto()
    BATTERY_DAYS_REMAINING = auto()
    BATTERY_ICON = auto()
    BATTERY_PERCENTAGE = auto()
    BLUETOOTH_CONNECTED = auto()
    BLUETOOTH_DISCONNECTED = auto()
    SUNRISE_AND_SUNSET = auto()
    SUNRISE_AND_SUNSET_MOON = auto()
    SUNRISE_AND_SUNSET_SUN = auto()
    SUNRISE_OR_SUNSET = auto()
    SUNRISE_OR_SUNSET_MOON = auto()
    SUNRISE_OR_SUNSET_SUN = auto()
    GAUGE = auto()
    ICON = auto()
    LARGE = auto()
    NORMAL = auto()
    NOTIFICATIONS = auto()
    SMALL = auto()


EXTRA_WIDGETS = [
    Options.NONE,
    Options.BATTERY_DAYS_REMAINING,
    Options.BATTERY_ICON,
    Options.BATTERY_PERCENTAGE,
    Options.SUNRISE_AND_SUNSET,
    Options.SUNRISE_AND_SUNSET_MOON,
    Options.SUNRISE_AND_SUNSET_SUN,
    Options.SUNRISE_OR_SUNSET,
    Options.SUNRISE_OR_SUNSET_MOON,
    Options.SUNRISE_OR_SUNSET_SUN,
]


class Sizes(IntEnum):
    AUTO = Options.AUTO.value
    LARGE = Options.LARGE.value
    NORMAL = Options.NORMAL.value
    SMALL = Options.SMALL.value


class MetricWidths(IntEnum):
    AUTO = Options.AUTO.value
    NONE = Options.NONE.value
    WIDTH_1 = 1
    WIDTH_2 = 2
    WIDTH_3 = 3
    WIDTH_4 = 4
    WIDTH_5 = 5
    WIDTH_6 = 6
    WIDTH_7 = 7
    WIDTH_8 = 8
    WIDTH_9 = 9
    WIDTH_10 = 10


class MetricStyle(IntEnum):
    AUTO = Options.AUTO.value
    NONE = Options.NONE.value

    ICON = Options.ICON.value
    GAUGE = Options.GAUGE.value


ColorOptions = cast(
    Any,
    IntEnum(
        "ColorOptions",
        {
            "GLOBAL": Options.GLOBAL.value,
            **{color.name: color.value for color in Colors},
        },
    ),
)


def Widgets(  # pylint: disable=invalid-name
    data: Iterable[Datum],
) -> type[IntEnum]:
    data_ids = {datum.value for datum in data}
    for option in EXTRA_WIDGETS:
        if option.value in data_ids:
            raise ValueError(f"Widget ID collision for {option.name}: {option.value}")
    DataWidget = cast(
        Any,
        IntEnum(
            "Widget",
            {option.name: option.value for option in EXTRA_WIDGETS},
        ),
    )

    return DataWidget


def Status(data: Source) -> Any:  # pylint: disable=invalid-name
    return IntEnum(
        "Status",
        {
            "NONE": Options.NONE.value,
            "EMPTY": data.EMPTY,
            "ALARM": Options.ALARM.value,
            "BLUETOOTH_CONNECTED": Options.BLUETOOTH_CONNECTED.value,
            "BLUETOOTH_DISCONNECTED": Options.BLUETOOTH_DISCONNECTED.value,
            "NOTIFICATIONS": Options.NOTIFICATIONS.value,
        },
    )


def MemoryLow(  # pylint: disable=invalid-name
    data: Source,
    widgets: Any,
) -> Settings:
    DataStatus = Status(data)
    DataAll = data.all
    DataWithIcon = data.with_icon
    DataWithValueMax = data.with_value_max

    return Settings(
        Single(
            "global",
            "Global",
            [
                Select("accent", Colors.ORANGE),
                Select("foreground", Colors.WHITE),
                Select("shade", Colors.CHARCOAL),
                Select("background", Colors.BLACK),
            ],
        ),
        Single(
            "clock",
            "Clock",
            [
                Select("foreground", ColorOptions.LIGHT_ORANGE),
                Select("shade", ColorOptions.GLOBAL),
                Select("size", Sizes.AUTO),
            ],
        ),
        Array(
            "status",
            "Status",
            [
                [
                    Select("data", DataStatus.ALARM),
                ],
                [
                    Select("data", DataStatus.BLUETOOTH_CONNECTED),
                ],
                [
                    Select("data", DataStatus.NOTIFICATIONS),
                ],
            ],
        ),
        Array(
            "gauges",
            "Gauge",
            [
                [
                    Select("data", DataWithValueMax.BODY_BATTERY),
                    Select("accent", ColorOptions.CYAN),
                ],
                [
                    Select("data", DataWithValueMax.STRESS),
                    Select("accent", ColorOptions.YELLOW),
                ],
                [
                    Select("data", DataWithValueMax.MOVE_BAR),
                    Select("accent", ColorOptions.RED),
                ],
            ],
        ),
        Single(
            "top outer",
            "Widget",
            [
                Select("data", widgets.SUNRISE_OR_SUNSET_MOON),
            ],
        ),
        Array(
            "top middle",
            "Metric",
            [
                [
                    Select("data", DataWithIcon.RAIN),
                    Select("width", MetricWidths.AUTO),
                ],
                [
                    Select("data", DataWithIcon.UV_INDEX),
                    Select("width", MetricWidths.AUTO),
                ],
            ],
        ),
        Array(
            "bottom middle",
            "Metric",
            [
                [
                    Select("data", DataAll.HEART_RATE),
                    Select("width", MetricWidths.AUTO),
                ],
                [
                    Select("data", DataAll.STEPS),
                    Select("width", MetricWidths.AUTO),
                ],
            ],
        ),
        Single(
            "bottom outer",
            "Widget",
            [
                Select("data", widgets.BATTERY_ICON),
            ],
        ),
    )


def MemoryMedium(  # pylint: disable=invalid-name
    data: Source,
    widgets: Any,
) -> Settings:
    DataStatus = Status(data)
    DataAll = data.all
    DataWithValueMax = data.with_value_max

    return Settings(
        Single(
            "global",
            "Global",
            [
                Select("accent", Colors.ORANGE),
                Select("foreground", Colors.WHITE),
                Select("shade", Colors.CHARCOAL),
                Select("background", Colors.BLACK),
            ],
        ),
        Single(
            "clock",
            "Clock",
            [
                Select("foreground", ColorOptions.LIGHT_ORANGE),
                Select("shade", ColorOptions.GLOBAL),
                Select("size", Sizes.AUTO),
            ],
        ),
        Array(
            "status",
            "Status",
            [
                [
                    Select("data", DataStatus.ALARM),
                ],
                [
                    Select("data", DataStatus.BLUETOOTH_CONNECTED),
                ],
                [
                    Select("data", DataStatus.NOTIFICATIONS),
                ],
                [
                    Select("data", DataStatus.NONE),
                ],
            ],
        ),
        Array(
            "gauges",
            "Gauge",
            [
                [
                    Select("data", DataWithValueMax.BODY_BATTERY),
                    Select("accent", ColorOptions.CYAN),
                ],
                [
                    Select("data", DataWithValueMax.STRESS),
                    Select("accent", ColorOptions.YELLOW),
                ],
                [
                    Select("data", DataWithValueMax.MOVE_BAR),
                    Select("accent", ColorOptions.RED),
                ],
                [
                    Select("data", DataWithValueMax.NONE),
                    Select("accent", ColorOptions.BLUE),
                ],
            ],
        ),
        Single(
            "top outer",
            "Widget",
            [
                Select("data", widgets.SUNRISE_OR_SUNSET_MOON),
            ],
        ),
        Array(
            "top middle",
            "Metric",
            [
                [
                    Select("data", DataAll.RAIN),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.UV_INDEX),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.WIND),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.NONE),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
            ],
        ),
        Array(
            "bottom middle",
            "Metric",
            [
                [
                    Select("data", DataAll.HEART_RATE),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.STEPS),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.FLOORS_CLIMBED),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
                [
                    Select("data", DataAll.NONE),
                    Select("width", MetricWidths.AUTO),
                    Select("style", MetricStyle.AUTO),
                ],
            ],
        ),
        Single(
            "bottom outer",
            "Widget",
            [
                Select("data", widgets.BATTERY_ICON),
            ],
        ),
    )


def MemoryHigh(  # pylint: disable=invalid-name
    data: Source,
    widgets: Any,
) -> Settings:
    return MemoryMedium(data, widgets)
