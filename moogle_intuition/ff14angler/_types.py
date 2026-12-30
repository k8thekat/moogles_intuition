"""Copyright (C) 2021-2025 Katelynn Cadwallader.

This file is part of Moogle's Intuition.

Moogle's Intuition is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 3, or (at your option)
any later version.

Moogle's Intuition is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public
License for more details.

You should have received a copy of the GNU General Public License
along with Moogle's Intuition; see the file COPYING.  If not, write to the Free
Software Foundation, 51 Franklin Street - Fifth Floor, Boston, MA
02110-1301, USA.
"""

from __future__ import annotations

from typing import NotRequired, Optional, TypedDict


class Baits(TypedDict):
    bait_name: str
    hook_percent: float | int | str


class FishingDataPartial(TypedDict):
    fish_name: str
    restrictions: list[str]
    hook_time: Optional[str]
    double_fish: int
    baits: dict[int, Baits]
    location: NotRequired[dict[str, dict[str, int]] | None]


class FishingData(TypedDict):
    fish_name: str
    restrictions: list[str]
    hook_time: Optional[str]
    double_fish: int
    # baits: dict[int, Baits]
    locations: dict[int, LocationData]


class LocationData(TypedDict):
    area: str
    sub_area: str
    baits: dict[int, Baits]
