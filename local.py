# pyright: ignore
#ruff: noqa
from __future__ import annotations

import argparse
import asyncio
import base64
import contextlib
import copy
import csv
import datetime
import inspect
import json
import logging
import random

# import operator
# import pickle
import subprocess
import sys
from argparse import Namespace
from collections.abc import Iterable
from configparser import ConfigParser
from json import JSONEncoder
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from pprint import pprint
from time import time
from typing import TYPE_CHECKING, Any, ClassVar, NotRequired, Optional, TypedDict, Union, Unpack

import aiohttp
import asqlite

# import aiohttp.web
# from aiohttp import FormData
# from async_garlandtools import GarlandToolsAsync as GarlandTools, IconType
# from async_garlandtools._types import  NodeResponse, TradeShops
# from async_garlandtools.modules import Object
from async_garlandtools._types import ItemResponse
from async_universalis import CurrentData, CurrentDataEntries, DataCenter, HistoryData, HistoryDataEntries, MultiPart, UniversalisAPI, World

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
    import sqlite3
    from collections.abc import Callable, Coroutine  # pyright: ignore[reportUnusedImport]

    from async_garlandtools._types import ItemResponse

    from moogle_intuition._types import CurrencySpender
    from moogle_intuition.ff14angler._types import FishingData


LOCAL_DATA_PATH: Path = Path(__file__).parent.joinpath(".local_data")
"`Path(__file__).parent.joinpath('local_data')`"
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




class DumpParameters(TypedDict, total=False):
    skipkeys: bool
    ensure_ascii: bool
    check_circular: bool
    allow_nan: bool
    cls: type[JSONEncoder] | None
    indent: int | str | None
    separators: tuple[str, str] | None
    default: Callable[[Any], Any] | None
    sort_keys: bool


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

    Local.write_data_to_file("vendor_items", data=results, path=LOCAL_DATA_PATH)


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
        Local.write_data_to_file(file_name="inv_crafting", data=output, path=LOCAL_DATA_PATH)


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
        Local.write_data_to_file(
            file_name=f"{currency.name}_{world_or_dc.name}.txt",
            data=Converter.parse_shopping_data(res),
            path=Path().joinpath("local_data/dumps"),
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
    Local.write_data_to_file(**kwargs)


class Local:
    """Local class housing useful functionality."""

    async def request(
        self,
        url: str,
        session: Optional[aiohttp.ClientSession] = None,
        auto_close: bool = True,
        raw_bytes: bool = False,
    ) -> Optional[bytes | dict[Any, Any]]:  # pyright: ignore[reportUnusedFunction]
        if session is None:
            session = aiohttp.ClientSession()

        res: aiohttp.ClientResponse = await session.get(url=url)
        if res.status != 200:
            LOGGER.error("<%s._request> failed to access the url. | Status Code: %s | URL: %s", __file__, res.status, url)
            return None
            # raise ConnectionError("Unable to access the url: %s", url)
        if raw_bytes:
            data = await res.content.read()
        else:
            data = await res.json()
        if auto_close:
            await session.close()
        return data

    def csv_parse(self, file: Path) -> Any:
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

    async def time_validation(self, func: Callable[..., Coroutine[Any, Any, Any]]) -> Any:
        stime = time()
        if inspect.iscoroutinefunction(func):
            var = await func()
        else:
            var = func()

        LOGGER.info("Completed local_test() in %s seconds...", format(time() - stime, ".3f"))
        return var

    def ini_load(self, file: Path, section: str, options: list[str]) -> list[str | None]:
        """Parse an ini file.

        Parameters
        ----------
        file : :class:`Path`
            The file path.
        section : :class:`str`
            The name of the section. `[section_name]`.
        options : :class:`list[str]`
            The options to load as a list.

        Returns
        -------
            The list of options loaded in the same order.

        """
        if file.is_file():
            settings = ConfigParser(converters={"list": lambda setting: [value.strip() for value in setting.split(",")]})
            settings.read(filenames=file)
            res: list[str | None] = []
            for entry in options:
                res.append(settings.get(section=section, option=entry, fallback=None))
            return res
        msg = f"<local.ini_load> | Failed to load file. | Path: {file.as_posix()}"
        raise FileNotFoundError(msg)

    def flatten(self, data: Iterable[Any], new_list: list[Any]) -> list[Any]:
        """Flatten a list."""
        for i in data:
            if isinstance(i, list):
                self.flatten(i, new_list)
            else:
                new_list.append(i)
        return new_list

    def load_data_from_file(
        self,
        path: Path,
        size: Optional[int] = None,
        is_json: bool = False,
        encoding: str = "utf-8",
    ) -> str | dict[str, dict[str, Any]] | dict[str, Any]:
        """Basic file read.

        Parameters
        ----------
        path : :class:`Path`
            The Path to load the data from.
        size : :class:`Optional[int]`, optional
            The amount of data to read if needed, by default None will read until EOF.
        is_json : :class:`bool`, optional
            If the file is a json file, by default False.
        encoding : :class:`str`, optional
            The encoding to use, by default "utf-8".

        Returns
        -------
        :class:`str`
            The file data.

        Raises
        ------
        FileNotFoundError
            If the file path doesn't exist.

        """
        if path.exists() is False:
            msg = "<%s.%s> | The Path provided does not exist. | Path: %s"
            raise FileNotFoundError(msg, __name__, "load_data_from_file", path)

        with path.open(mode="r", encoding=encoding) as file:
            if is_json is True:
                return json.loads(file.read(size))

            return file.read(size)

    @staticmethod
    def write_data_to_file(
        file_name: str,
        data: bytes | dict[Any, Any] | str | list[str],
        path: Path = Path(__file__).parent,
        *,
        mode: str = "w+",
        **kwargs: Unpack[DumpParameters],
    ) -> None:
        """Basic file dump with json handling. If the data parameter is of type `dict`, `json.dumps()` will be used with an indent of 4.

        Parameters
        ----------
        path : :class:`Path`, optional
            The Path to write the data, default's to `Path(__file__).parent`.
        file_name : :class:`str`
            The name of the file, include the file extension.
        data : :class:`bytes | dict | str | list`
            The data to write out to the path and file_name provided.
        mode : :class:`str`, optional
            The mode to open the provided file path with using `<Path.open()>`.
        **kwargs : :class:`Unpack[DumpParameters]`
            Any additional kwargs to be supplied to `<json.dumps()>`, if applicable.

        """
        if kwargs.get("indent") is None:
            kwargs["indent"] = 4

        with path.joinpath(file_name).open(mode=mode) as file:
            LOGGER.debug("<%s.%s> | Wrote data to file %s located at: %s", __name__, "write_data_to_file", path, file_name)
            if isinstance(data, bytes):
                file.write(data.decode(encoding="utf-8"))
            elif isinstance(data, dict):
                file.write(json.dumps(data, **kwargs))
            elif isinstance(data, list):
                file.write("\n".join(data))
            else:
                file.write(data)
        LOGGER.info(
            "<%s.%s> | File write successful to path: %s ",
            __name__,
            "write_data_to_file",
            path.joinpath(file_name).as_posix(),
        )

    def type_builder(self, data: dict, new_list: list) -> list[str]:
        for key, value in data.items():
            # print(key, type(value), value)
            if isinstance(value, dict):
                new_list.append(self.type_builder(value, new_list))
                continue
            new_list.append(f"{key}: {type(value)}")
        return new_list


# TODO: Add a function to get a table's schema (with or without data)
class SQLHandler:
    """Generic ASQlite handler.

    Supports:
    - Creating Tables
    - Adding | Removing Columns
    - Adding | Removing Constraints
    - Renaming Columns and Tables.

    """

    _pool: Optional[asqlite.Pool]

    @property
    def pool(self) -> Optional[asqlite.Pool]:
        """ASQLITE Database connection pool."""
        return self._pool

    async def add_column(self, table: str, column: str, constraints: Iterable[str]) -> None:
        """Add a column to an existing table.

        Parameters
        ----------
        table : :class:`str`
            The name of the table to alter.
        column : :class:`str`
            The name of the new column.
        constraints : :class:`Iterable[str]`
            The column type and any constraints, e.g. ``["TEXT", "NOT NULL", "DEFAULT ''"]``.

        """
        column_def = " ".join(constraints)
        sql = f"ALTER TABLE {table} ADD COLUMN {column} {column_def}"
        if self.pool is None:
            LOGGER.error("<%s.add_column> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.info("<%s.add_column> | Added column '%s' to table '%s'.", __class__.__name__, column, table)

    async def add_constraints(self, table: str, column: str, constraints: Iterable[str]) -> None:
        """Add constraints to an existing column.

        This function does not catch any errors, such as duplicate constraints/etc.

        Parameters
        ----------
        table : :class:`str`
            The name of the table to alter.
        column : :class:`str`
            The name of the existing column to add constraints to.
        constraints : :class:`Iterable[str]`
            The constraints to add, e.g. ``["NOT NULL", "DEFAULT ''"]``.

        """
        column_def = " ".join(constraints)
        sql = f"ALTER TABLE {table} ADD CONSTRAINT {column} {column_def}"
        if self.pool is None:
            LOGGER.error("<%s.add_constraints> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.debug(
            "<%s.add_constraints> | Added constraints to column '%s' in table '%s' | Constraints: %s.",
            __class__.__name__,
            column,
            table,
            column_def,
        )

    async def change_column_name(self, table: str, column: str, new_column: str) -> None:
        """Rename a column on an existing table.

        Parameters
        ----------
        table : :class:`str`
            The name of the table to alter.
        column : :class:`str`
            The current name of the column.
        new_column : :class:`str`
            The new name for the column.

        """
        sql = f"ALTER TABLE {table} RENAME COLUMN {column} TO {new_column}"
        if self.pool is None:
            LOGGER.error("<%s.change_column_name> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.debug("<%s.change_column_name> | Renamed column '%s' to '%s' on table '%s'.", __class__.__name__, column, new_column, table)

    async def create_pool(
        self,
        database: Union[str, bytes],
        *,
        init: Optional[Callable[[sqlite3.Connection], None]] = None,
        size: int = 10,
        **kwargs: Any,
    ) -> Optional[asqlite.Pool]:
        """Generic wrapper for handling the :class:`asqlite` library ``create_pool`` function.

        Parameters
        ----------
        database : :class:`Union[str, bytes]`
            The path to the SQLite database file.
        init : :class:`Optional[Callable[[sqlite3.Connection], None]]`, optional
            An optional callable to initialize the connection, by default ``None``.
        size : :class:`int`, optional
            The number of connections to keep in the pool, by default ``10``.
        **kwargs : :class:`Any`
            Any additional kwargs passed to :func:`asqlite.create_pool`.

        Returns
        -------
        :class:`Optional[asqlite.Pool]`
            The connection pool, or ``None`` if an error occurred.

        """
        try:
            self._pool = await asqlite.create_pool(database=database, init=init, size=size, **kwargs)  # pyright: ignore[reportAttributeAccessIssue] # We know it will resolve to an `asqlite.Pool` object.
        except Exception as e:
            LOGGER.exception("<%s.%s> | Encountered an error creating our pool", __class__.__name__, "create_pool", exc_info=e)
            self._pool = None
        return self._pool

    async def create_table(self, schema: str) -> None:
        """Create a table using the provided schema SQL.

        Parameters
        ----------
        schema : :class:`str`
            The full ``CREATE TABLE`` SQL statement to execute.

        """
        if self.pool is None:
            LOGGER.error("<%s.create_table> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(schema)
            await conn.commit()
        LOGGER.debug("<%s.create_table> | Created table using schema: %s", __class__.__name__, schema)

    async def drop_column(self, table: str, column: str) -> None:
        """Drop a column from an existing table.

        Parameters
        ----------
        table : :class:`str`
            The name of the table to alter.
        column : :class:`str`
            The name of the column to drop.

        """
        sql = f"ALTER TABLE {table} DROP COLUMN {column}"
        if self.pool is None:
            LOGGER.error("<%s.drop_column> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.debug("<%s.drop_column> | Dropped column '%s' from table '%s'.", __class__.__name__, column, table)

    async def drop_constraints(self, table: str, column: str, constraints: Iterable[str]) -> None:
        """Remove constraints from an existing column.

        This function does not catch any errors or validate constraints.

        Parameters
        ----------
        table : :class:`str`
            The name of the table to alter.
        column : :class:`str`
            The name of the existing column to remove constraints from.
        constraints : :class:`Iterable[str]`
            The constraints to remove, e.g. ``["NOT NULL", "DEFAULT ''"]``.

        """
        column_def = " ".join(constraints)
        sql = f"ALTER TABLE {table} DROP CONSTRAINT {column} {column_def}"
        if self.pool is None:
            LOGGER.error("<%s.drop_constraints> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.debug(
            "<%s.drop_constraints> | Dropped Constraints from '%s' to table '%s' | Constraints: %s.",
            __class__.__name__,
            column,
            table,
            column_def,
        )

    async def rename_table(self, table: str, new_table: str) -> None:
        """Rename an existing table.

        Parameters
        ----------
        table : :class:`str`
            The current name of the table.
        new_table : :class:`str`
            The new name for the table.

        """
        sql = f"ALTER TABLE {table} RENAME TO {new_table}"
        if self.pool is None:
            LOGGER.error("<%s.rename_table> | Our connection pool is `None`.", __class__.__name__)
            return
        async with self.pool.acquire() as conn:
            await conn.execute(sql)
            await conn.commit()
        LOGGER.debug("<%s.rename_table> | Renamed table '%s' to '%s'.", __class__.__name__, table, new_table)


class LogHandler:
    """Local Log Handler.

    Discord Multi-line code block formats:
    - https://github.com/highlightjs/highlight.js/blob/main/SUPPORTED_LANGUAGES.md

    """

    cur_log: Path
    code_formats: ClassVar[list[str]] = ["excel", "nc", "ml", " nim", " ps", " prolog", "thor"]
    default_code_format: str = "ps"

    def __init__(self, sentry: str = "", level: int = logging.INFO, webhook_url: str = "", local_dev: bool = True) -> None:  # noqa: D107
        if not local_dev:
            LOGGER.info("Sentry SDK is Enabled -- Flag: %s", local_dev)
            # sentry_sdk.init(dsn=sentry, integrations=[AioHttpIntegration(), AsyncioIntegration()])
        else:
            LOGGER.warning("Sentry SDK is Disabled -- Flag: %s", local_dev)
        # self.webhook_url: str = webhook_url
        # self.session: aiohttp.ClientSession
        self.path: Path = Path(__file__).parent.joinpath("logs")
        if self.path.exists() is False:
            self.path.mkdir()
        self.cur_log: Path = Path(__file__).parent.joinpath("logs/log.log")

        logging.basicConfig(
            level=level,
            format="%(asctime)s [%(threadName)s] [%(levelname)s]  %(message)s",
            datefmt="%m/%d/%Y %I:%M:%S %p",
            handlers=[
                logging.StreamHandler(stream=sys.stdout),
                TimedRotatingFileHandler(
                    filename=Path.as_posix(self=self.path) + "/log.log",
                    when="midnight",
                    atTime=datetime.datetime.min.time(),
                    backupCount=4,
                    encoding="utf-8",
                    utc=True,
                ),
            ],
        )


class Launcher(Namespace):
    local: bool
    build: bool
    dev: bool
    info: bool
    debug: bool
    upgrade: Optional[str]


_parser = argparse.ArgumentParser(description="Local arg parse for Python Package development")
_parser.add_argument("-local", help="Run our local_test() function", default=False, required=False, action="store_true")
_parser.add_argument("-dev", help="Run our dev_test() function", default=False, required=False, action="store_true")
_parser.add_argument("-build", help="Run our build_test() function", default=False, required=False, action="store_true")
# uv sync -n --upgrade-package foo
_parser.add_argument("--upgrade", help="Run `uv sync -n --upgrade-package package_name`")
# If I want to add a group, this is what I use.
# group: argparse._MutuallyExclusiveGroup = _parser.add_mutually_exclusive_group(required=False)
_parser.add_argument("-info", help="Set the logging level to `INFO`.", default=False, required=False, action="store_true")
_parser.add_argument("-debug", help="Set the logging level to `INFO`.", default=False, required=False, action="store_true")
_parsed_args: Launcher = _parser.parse_known_args(namespace=Launcher())[0]

# Logging section.
LOGGER.name = "Local Logging - "
if _parsed_args.info:
    LogHandler(level=logging.INFO)
elif _parsed_args.debug:
    LogHandler(level=logging.DEBUG)


# Any specific handling of launch args.
# Update `Launcher` class with new args and type def.
stime: float = time()
if _parsed_args.upgrade:
    LOGGER.info("Running uv sync upgrade. | Package: %s", _parsed_args.upgrade)
    subprocess.run(["uv", "sync", "-n", "--upgrade-package", _parsed_args.upgrade], check=False)  # noqa: S603
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.local:
    LOGGER.info("Running local_test()...")
    with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
        asyncio.run(local_test())
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.build:
    LOGGER.info("Build...")
    # subprocess.call("./build.bash")
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.dev:
    LOGGER.info("Running dev_test()...")
    with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
        asyncio.run(dev_test())
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))
