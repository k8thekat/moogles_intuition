# pyright: ignore
#ruff: noqa
from __future__ import annotations

import asyncio
import base64
import contextlib
import copy
import csv
import logging
import random

# import operator
# import pickle
from pathlib import Path
from pprint import pprint
from time import time
from typing import TYPE_CHECKING, Any, NotRequired, Optional, TypedDict, Unpack

# import aiohttp.web
# from aiohttp import FormData
# from async_garlandtools import GarlandToolsAsync as GarlandTools, IconType
# from async_garlandtools._types import  NodeResponse, TradeShops
# from async_garlandtools.modules import Object
from async_garlandtools._types import ItemResponse
from async_universalis import CurrentData, CurrentDataEntries, DataCenter, HistoryData, HistoryDataEntries, MultiPart, UniversalisAPI, World
from neko_devkit import DumpParameters, Launcher, build_parser, run_launcher, write_data_to_file

# from bs4 import BeautifulSoup
# from bs4.element import Tag
from moogle_intuition import Angler, Currency, Expansion, GatheringNode, Item, ItemUICategory, Moogle
from moogle_intuition._types import CurrencySpender, ShoppingItem, Vendor
from moogle_intuition.ext.allagan_tools import (
    ATOOLS_OMIT_INV_LOCS,
    AllaganTools,
    InventoryItem,
    InventoryLocation,
    InventoryRecipe as AToolsRecipe,
)

# from moogle_intuition.ext.allagan_tools._types import RecipeCrafting
from moogle_intuition.ext.allagan_tools._types import RecipeCrafting
from moogle_intuition.ext.converters import Converter

# from moogle_intuition.ff14angler import AnglerFish

if TYPE_CHECKING:
    from async_garlandtools._types import ItemResponse

    from moogle_intuition._types import CurrencySpender
    from moogle_intuition.ff14angler._types import FishingData


LOCAL_DATA_PATH: Path = Path(__file__).parent.joinpath(".local_data")
"`Path(__file__).parent.joinpath('.local_data')`"
LOGGER: logging.Logger = logging.getLogger(__name__)

missing = []
TIMESTAMP_FORMAT = "%d/%m | %H:%M(%Z)"

a = [
    "White Pepper",
    "Royal Maple Sap",
    "Raw Black Star",
    "Ra'Kaznar Ore",
    "Mountain Rock Salt",
    "Magnesia Powder",
    "Ginseng Log",
    "Claro Walnut Log",
    "Ceiba Log",
]




class WriteDataParametersPartial(DumpParameters):
    file_name: str
    data: NotRequired[bytes | dict[Any, Any] | str | list[str]]
    path: Path
    mode: NotRequired[str]


class WriteDataParameters(DumpParameters):  # noqa: D101
    file_name: str
    data: bytes | dict[Any, Any] | str | list[str]
    path: Path
    mode: str


b = """<UIForeground>F201F8</UIForeground><UIGlow>F201F9</UIGlow>EXP Bonus:<UIGlow>01</UIGlow><UIForeground>01</UIForeground> +3% <UIForeground>F201F8</UIForeground><UIGlow>F201F9</UIGlow>Duration:<UIGlow>01</UIGlow><UIForeground>01</UIForeground> 30m
(Duration can be extended to 60m by consuming multiple)"""


async def local_test() -> None:
    """Co-routine to run local tests."""
    moogle = await Moogle().build(use_v2=True, ignore_validation=True)
    await bulk_item_search(moogle, file_name="diadem_results", path=LOCAL_DATA_PATH)
    await moogle.clean_up()

async def finiding_gil_sinks(moogle: Moogle) -> None:
    """Checks every item in FFXIV and find's the most expensive via GarlandTools Data.

    Parameters
    ----------
    moogle : :class:`Moogle`
        Our Moogle object class.

    """
    results: list[str] = []
    # So I can check the "price" key and see what that has.
    for item_data in moogle._items.values():
        item: Item = Item(data=item_data, moogle=moogle)
        await item.get_garlandtools_data()
        results.append(f"{item.name}[{item.id}]")
        if item.garlandtools_data is not None:
            results.append(f"Cost: {item.garlandtools_data['item']['price']} | URL: {item.garland_tools_url}")
            continue
        results.append("NO DATA")

    write_data_to_file("vendor_items", data=results, path=LOCAL_DATA_PATH)


async def parse_vendor_items(path: Path) -> None:
    """Parses the dataset from "finding_gil"sinks."""
    data = path.read_text()
    data = data.split("\n")
    cost = 0
    for line in range(1, len(data), 2):
        # print(data[line])
        if data[line].lower().startswith("cost:"):
            temp = data[line].split("|")
            # print(temp[0].strip().replace("Cost:", ""))
            try:
                if int(temp[0].strip().replace("Cost:", "")) > 1000000:
                    # cost = int(temp[0].strip().replace("Cost:", ""))
                    print("Price", int(temp[0].strip().replace("Cost:", "")), "Item", temp[1])
            except:  # noqa: E722, S112
                continue


class InventoryCrafting(TypedDict):
    recipe: AToolsRecipe
    percent: int | float
    crafting_cost: Optional[dict[int, ShoppingItem]]


async def craftable_items_from_inv(atools: AllaganTools) -> None:
    inv_path = LOCAL_DATA_PATH.joinpath("Kat_laddisnacht_inventory")
    # A copy of the global with the housing locations added.
    # The global is the default for every `parse_atools_csv()` call, so adding to it would skip housing items there too.
    omit_inv_locs: list[InventoryLocation] = [
        *ATOOLS_OMIT_INV_LOCS,
        InventoryLocation.HOUSING_INTERIOR_PLACED,
        InventoryLocation.HOUSING_INTERIOR_STORED,
        InventoryLocation.HOUSING_EXTERIOR_PLACED,
        InventoryLocation.HOUSING_EXTERIOR_STORED,
    ]
    if inv_path.exists():
        stream = inv_path.read_bytes()
        bag: list[InventoryItem] = atools.parse_atools_csv(stream, omit_inv_locs=omit_inv_locs)
        output: list[str] = []
        struct: dict[int, InventoryCrafting] = {}
        for item in bag:
            if item.name.startswith("Approved Grade 4"):
                print(item.name, item.id)
                output.append(f"# Item: {item.name}[{item.id}]")
                print("Location:", item.location.name, "QTY:", item.quantity)
                # Only want recipe item data.
                # print(item.material_for)

                recipes: list[AToolsRecipe] | None = item.get_recipes()
                if recipes is None:
                    print(item.name, "NO RECIPES")
                    continue
                # Everything the item can be crafted into.
                for recipe in recipes:
                    val = 0
                    # TODO: Write converter function to parse inventory_crafting data similar to how it is being presented here.
                    #
                    print("Item is Used in:", recipe.item_result.name, recipe.item_result.id)
                    output.append(f"- Item is Used in: {recipe.item_result.name} [{recipe.item_result.id}]")
                    data: RecipeCrafting = recipe.inventory_crafting(inventory=bag)
                    for entry in data.get("used", []):
                        val += entry.quantity
                    complete_per = (val / recipe.total_ingredient_quantity) * 100
                    print("Percent:", int(complete_per), "%")
                    output.append(f"- Percent: {int(complete_per)}%")
                    if complete_per >= 100:
                        print("!! All materials available for Recipe !!")
                        continue
                    print("Checking Crafting Cost...")
                    crafting_cost: dict[int, ShoppingItem] | None = await recipe.get_crafting_cost(inventory=bag)
                    if crafting_cost is None:
                        print("No Crafting Cost information found.")
                        continue
                    struct[recipe.id] = {
                        "recipe": recipe,
                        "percent": (val / recipe.total_ingredient_quantity) * 100,
                        "crafting_cost": crafting_cost,
                    }

                    print(Converter.parse_crafting_cost(crafting_cost))
                    output.append("### " + Converter.parse_crafting_cost(crafting_cost))
                    # input()
        write_data_to_file(file_name="inv_crafting", data=output, path=LOCAL_DATA_PATH)


async def dev_test() -> None:  # noqa: D103
    stime = time()
    # moogle: Moogle = await Moogle().build(use_v2=True, ignore_validation=True)
    atools = await AllaganTools().build(use_v2=True, ignore_validation=True)
    await craftable_items_from_inv(atools)
    LOGGER.info("Completed dev_test() in %s seconds...", format(time() - stime, ".3f"))
    # await moogle.clean_up()
    await atools.clean_up()


async def currency_shopping(moogle: Moogle) -> None:  # noqa: D103
    currency = Currency.serpent_seal
    world_or_dc = World.Zalera
    res: dict[int, CurrencySpender] | None = await moogle.currency_spender(
        currency,
        patch=Expansion.shadowbringers,
        world_or_dc=world_or_dc,
    )

    if res is not None:
        write_data_to_file(
            file_name=f"{currency.name}_{world_or_dc.name}.txt",
            data=Converter.parse_shopping_data(res),
            path=Path().joinpath(".local_data/dumps"),
        )


temp = [
    "Approved Grade 4 Skybuilders' Goldsmith Crab",
    "Approved Grade 4 Skybuilders' Skyloach",
    "Approved Grade 4 Skybuilders' Kissing Fish",
    "Approved Grade 4 Skybuilders' Manasail",
    "Approved Grade 4 Skybuilders' Cyan Crab",
    "Approved Grade 4 Skybuilders' Proto-hropken",
    "Approved Grade 4 Skybuilders' Ashfish",
    "Approved Grade 4 Skybuilders' Ocean Cloud",
    "Approved Grade 4 Skybuilders' Sunfish",
    "Approved Grade 4 Artisanal Skybuilders' Sculptor",
    "Approved Grade 4 Artisanal Skybuilders' Lightning Chaser",
    "Approved Grade 4 Artisanal Skybuilders' Crimson Namitaro",
    "Approved Grade 4 Artisanal Skybuilders' Meganeura",
]


async def bulk_item_search(moogle: Moogle, **kwargs: Unpack[WriteDataParametersPartial]) -> None:
    # Most of this code exists in `AsyncUniversalis` library.
    # Just without the "get_item()" call.
    # moogle: Moogle = await Moogle().build(use_v2=True, ignore_validation=True)
    items = moogle.get_item("Approved Grade", limit_results=250)  # Glade Open-shelf Bookcase

    mb_items: list[Item] | None = await moogle.get_history_marketboard_bulk(items)
    results: list[str] = []
    if mb_items is None:
        return

    LOGGER.info("Len of Array -> %s", len(mb_items))
    for item in mb_items:
        if item.mb_history is None:
            mb_items.pop(mb_items.index(item))
            LOGGER.info("Removed %s", item)
        # else:
        # LOGGER.info("Item: %s | Sale Vel: %s", item.name, item.mb_history.regular_sale_velocity)
    for item in mb_items:
        if item.mb_history is None:
            mb_items.pop(mb_items.index(item))
            LOGGER.info("Removed %s", item)
    # LOGGER.info("Len of Array -> %s", len(mb_items))
    # for item in mb_items:
    #     print(item.name, item.mb_history)
    return
    mb_items = sorted(mb_items, key=lambda i: i.mb_history.regular_sale_velocity)

    for item in mb_items:
        if item.mb_history is None:
            print(" NO HISTORY", item.name)
            continue
        try:
            entry: HistoryDataEntries = item.mb_history.entries[0]
            # and item.regular_sale_velocity < entry.quantity
            # if entry.quantity >= stack_size and item.regular_sale_velocity >= low_velocity and entry.price_per_unit >= low_ppu:
            LOGGER.debug("Item Name: %s [%s]", item.name, item.id)
            LOGGER.debug("Sale Velocity: %s", item.mb_history.regular_sale_velocity)
            LOGGER.debug("PPU: %s | Stack Size Sold: %s", entry.price_per_unit, entry.quantity)
            results.append(
                f"Item: {item.name}[{item.id}] || Sale Velocity: {item.mb_history.regular_sale_velocity} || PPU: {entry.price_per_unit} || Stack Size: {entry.quantity}",
            )
        except IndexError:
            continue
    kwargs["data"] = results
    write_data_to_file(**kwargs)


def csv_parse(file: Path) -> Any:
    with file.open(mode="r", encoding="utf-8") as csv_file:
        column_keys = csv_file.readline()[0:-1].split(",")
        data = csv.DictReader(csv_file, fieldnames=column_keys)
        res = {}
        for row in data:
            # print(row)
            # if row["Color"] == "":
            #     continue
            res[row["##"]] = row["Name"]
            # print(f'{row["##"]} = "{row["Name"].replace(" ", "_")}"')
            print(f'{row["Name"].replace(" ", "_")} = "{row["##"][:-2]}"')


def build() -> None:
    LOGGER.info("Build...")
    # subprocess.call("./build.bash")


class MoogleLauncher(Launcher):
    dev: bool


if __name__ == "__main__":
    # Logging section.
    LOGGER.name = "Local Logging - "
    # Update `MoogleLauncher` class with new args and type def.
    _parser = build_parser()
    _parser.add_argument("-dev", help="Run our dev_test() function", default=False, required=False, action="store_true")
    _parsed_args: MoogleLauncher = _parser.parse_known_args(namespace=MoogleLauncher())[0]
    run_launcher(_parsed_args, local=local_test, build=build)

    # `-dev` runs after the launcher, so it logs to the handler `-info` or `-debug` set up.
    stime: float = time()
    if _parsed_args.dev:
        LOGGER.info("Running dev_test()...")
        with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
            asyncio.run(dev_test())
        LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))
