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

import datetime
import logging
from typing import TYPE_CHECKING, Literal, NamedTuple, Optional, Unpack, overload

from moogle_intuition._types import ShoppingItem
from moogle_intuition.errors import MoogleLookupError
from moogle_intuition.ext.allagan_tools import ATOOLS_OMIT_INV_LOCS, ATOOLS_OMIT_ITEM_NAMES, AllaganTools, InventoryItem
from moogle_intuition.modules import PlaceName, SpearFishingSpot

from ._enums import ColorRef

if TYPE_CHECKING:
    # from collections.abc import Iterator

    import aiohttp
    from aiohttp_client_cache.session import CachedSession
    from async_garlandtools import GarlandToolsAsync
    from async_universalis import CurrentData, CurrentDataEntries, UniversalisAPI

    from moogle_intuition import Item
    from moogle_intuition._types import CurMarketBoardParams, Shopping, ShoppingCurrency, ShoppingItem
    from moogle_intuition.ext.allagan_tools import InventoryLocation
    from moogle_intuition.ff14angler import Angler

    from ._types import FurnitureFixtures, FurnitureMaterial, FurnitureProperty, MakePlaceData


LOGGER = logging.getLogger(__name__)

DATETIMEFMT: str = "%d/%m | %H:%M(%Z)"

__all__ = ("MakePlace",)
__version__ = "1.0.1"


class VersionInfo(NamedTuple):
    major: int
    minor: int
    revision: int
    release_level: Literal["release", "development"]


version_info: VersionInfo = VersionInfo(major=1, minor=0, revision=1, release_level="development")


class MakePlace(AllaganTools):
    """Handling MakePlace related functionality.

    .. note::
        Inherits from :class:`AllaganTools` to compare MakePlace layouts against an Allagan Tools inventory CSV.

    """

    def __init__(
        self,
        *,
        session: Optional[aiohttp.ClientSession | CachedSession] = None,
        universalis: Optional[UniversalisAPI] = None,
        angler: Optional[Angler] = None,
        garlandtools: Optional[GarlandToolsAsync] = None,
    ) -> None:
        """Build your MakePlace.

        Parameters
        ----------
        session : :class:`Optional[aiohttp.ClientSession]`, optional
            A pre-existing `<aiohttp.ClientSession>` object if applicable, by default None.
        universalis : :class:`Optional[UniversalisAPI]`, optional
            A pre-existing `<universalis.UniversalisAPI>` object if applicable, by default None.
        angler : :class:`Optional[Angler]`, optional
            A pre-existing `<ff14angler.Angler>` object if applicable, by default None.
        garlandtools : :class:`Optional[GarlandToolsAsync]`, optional
            A pre-existing `<async_garlandtools.GarlandToolsAsync>` object if applicable, by default None.

        """
        super().__init__(session, universalis, angler, garlandtools)

    def _parse_makeplace_json(self, data: MakePlaceData) -> list[InventoryItem]:
        """Parses MakePlace JSON data structure into a list of :class:`Item`.

        .. note::
            A simple `json.loads()` will suffice for passing in the required data as long as the proper keys are present.


        Parameters
        ----------
        data : :class:`MakePlaceData`
            The MakePlace JSON data to parse.

        Returns
        -------
        :class:`list[InventoryItem]`
            A list of :class:`InventoryItem`, one per Item ID with the `quantity` the layout needs.

        """
        # Keyed by Item ID, so a repeated item adds to the quantity of the first instead of a new entry.
        items: dict[int, InventoryItem] = {}
        keys: list[str] = ["interiorFixture", "interiorFurniture", "exteriorFixture", "exteriorFurniture"]
        bad_keys: list[str] = ["district", "side door"]
        for key in keys:
            value: list[FurnitureFixtures] | None = data.get(key, None)
            if value is None:
                continue

            for entry in value:
                if "type" in entry and entry["type"].lower() in bad_keys:
                    continue
                try:
                    item = self.get_item(item=str(entry["itemId"]), limit_results=1)
                    self._add_wanted_item(items=items, item=item)
                except MoogleLookupError:
                    LOGGER.error(
                        "<%s.%s> | Failed Item lookup. | Value: %s",
                        __class__.__name__,
                        "_parse_makeplace_json",
                        str(entry["itemId"]),
                    )
                    continue
                properties: FurnitureProperty | None = entry.get("properties")
                if properties is not None:
                    colour: str | None = properties.get("color")
                    if colour is not None:
                        temp = ""

                        try:
                            temp = ColorRef(colour[:-2])
                            item = self.get_item(item=temp.name.replace("_", " "), limit_results=1)
                            self._add_wanted_item(items=items, item=item)

                        except ValueError:
                            LOGGER.error(
                                "<%s.%s> | Failed Color Hex lookup. | Value: %s",
                                __class__.__name__,
                                "_parse_makeplace_json",
                                colour,
                            )
                            continue
                        except MoogleLookupError:
                            LOGGER.error("<%s.%s> | Failed Item lookup. | Value: %s", __class__.__name__, "_parse_makeplace_json", temp)
                            continue

                    material: FurnitureMaterial | None = properties.get("material")
                    if material is not None:
                        temp = ""
                        try:
                            temp = material.get("itemId")
                            try:
                                item: Item = self.get_item(item=str(temp), limit_results=1)
                            except MoogleLookupError:
                                LOGGER.error("<%s.%s> | Failed Item lookup. | Value: %s", __class__.__name__, "_parse_makeplace_json", temp)
                                continue
                            self._add_wanted_item(items=items, item=item)
                        except MoogleLookupError:
                            LOGGER.error("<%s.%s> | Failed Item lookup. | Value: %s", __class__.__name__, "_parse_makeplace_json", temp)
                            continue

        return list(items.values())

    @staticmethod
    def _add_wanted_item(items: dict[int, InventoryItem], item: Item) -> None:
        """Add a MakePlace furniture piece to our wanted items, or raise the quantity of its existing entry.

        Parameters
        ----------
        items : :class:`dict[int, InventoryItem]`
            The wanted items so far, keyed by Item ID.
        item : :class:`Item`
            The Final Fantasy 14 Item the MakePlace layout uses.

        """
        existing: InventoryItem | None = items.get(item.id)
        if existing is not None:
            existing.quantity += 1
            return

        items[item.id] = InventoryItem.from_obj(item, source="makeplace")

    def _parse_makeplace_item(
        self,
        data: ShoppingItem,
        currency: ShoppingCurrency,
        *,
        depth: int = 0,
    ) -> tuple[list[str], ShoppingCurrency]:
        """Parse each :class:`MakePlaceItem` data struct into a Markdown format.

        Parameters
        ----------
        data : :class:`ShoppingItem`
            The data to be parsed.
        currency : :class:`ShoppingCurrency`
            A data struct to hold any currencies we need during parsing.
        depth : :class:`int`, optional
            Controls the Header size during recursive interaction for the :class:`Item` name header, by default 0.

        Returns
        -------
        :class:`tuple[list[str], ShoppingCurrency]`
            The list of Markdown formatted strings and the :class:`ShoppingCurrency` object filled with data during iterations.

        """
        output: list[str] = []
        item: Item = data["item"]
        header = f"{depth * '#'}## __[{item.name}]({item.garland_tools_url})__ [{item.id}]"
        output.append(header)
        output.append(f"> Count: {data.get('count')}\n")
        ingredients: dict[int, ShoppingItem] = data.get("ingredients", {})
        # This is just simply parsing the `Item` object.
        # Ingredient Information, Name, URL, ID and Count
        # Gathering...
        if item.gathering is not None:
            LOGGER.debug("<%s.%s> | Parsing Gathering for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            output.append("#### **Gathering**:")
            if item.gathering.nodes is not None:
                for node in item.gathering.nodes[:3]:
                    zone_name = node.zone_name.name if isinstance(node.zone_name, PlaceName) else f"ID: {node.zone_name}"
                    output.append(
                        f"> **Lv. {node.lvl}** | [{zone_name}, {node.area_name}]({node.garland_tools_url}) | `{node.coords}`\n",
                    )
            else:
                # Remove the gathering tag if for some reason no nodes exist but the flag was set.
                output.pop()

        # Fishing...
        if item.fishing is not None:
            LOGGER.debug("<%s.%s> | Parsing Fishing for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            output.append(f"#### **Fishing**: Angler URL -> {item.fishing.angler_url}")
            if item.fishing.fishing_spots is not None:
                for spot in item.fishing.fishing_spots[:3]:
                    place_name = spot.place_name.name if isinstance(spot.place_name, PlaceName) else spot.place_name
                    output.append(
                        f"> {place_name} | {spot.fishing_spot_category.name} | `{spot.x}, {spot.z}",
                    )
            else:
                # Remove the fishing tag if ....
                output.pop()

        # Spearfishing...
        if item.spear_fishing is not None:
            LOGGER.debug("<%s.%s> | Parsing SpearFishing for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            output.append(f"#### **SpearFishing**: Angler URL -> {item.spear_fishing.territory_type.angler_url}")
            spearfishing_spot: SpearFishingSpot = item.spear_fishing.territory_type
            output.append(
                f"> {spearfishing_spot.place_name} | Shadow: {spearfishing_spot.is_shadow_node} | "
                f"`{spearfishing_spot.x}, {spearfishing_spot.y}",
            )

        # Marketboard/Universalis Info.
        if item.mb_current is not None:
            LOGGER.debug("<%s.%s> | Parsing Universalis for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            marketboard: CurrentData = item.mb_current

            market_listing: CurrentDataEntries = min(marketboard.listings, key=lambda x: x.price_per_unit)
            currency["marketboard_gil"] += market_listing.tax + market_listing.total
            # TODO(@k8thekat): Improve timestamp display, show date and time as UTC.
            if isinstance(market_listing.last_review_time, datetime.datetime):
                output.append(f"#### __Marketboard__: [{market_listing.last_review_time.date()}]")
            else:
                output.append(f"#### __Marketboard__: [{market_listing.last_review_time}]")

            output.append(f"> **World/DC**: {market_listing.world_name}/{market_listing.dc_name}\n")
            output.append(f"> **PPU [Listing Count]**: {market_listing.price_per_unit:,d} gil [{market_listing.quantity:,d}]\n")
            output.append(f"> **Total**: {market_listing.tax + market_listing.total:,d} gil")

        # Vendors info...
        if item.vendors is not None:
            LOGGER.debug("<%s.%s> | Parsing Vendors for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            vendor_cur_flag = True
            output.append("#### **Vendor**:")
            for cur_vendor in item.vendors[:3]:
                output.append(
                    f"- [{cur_vendor.get('name')} | {cur_vendor.get('shop_name')}]({cur_vendor.get('url', 'N/A')})",
                )
                currency_item: Item | None = cur_vendor.get("currency")
                price = cur_vendor.get("price", 0)
                if currency_item is not None:
                    # See if the currency exists; if not set a default value of 0
                    if currency["currencies"].get(currency_item.id) is None:
                        currency["currencies"][currency_item.id] = 0

                    output.append(f"\t - Currency: {currency_item} | Cost: {price}")
                    if vendor_cur_flag is True:
                        currency["currencies"][currency_item.id] += price
                        vendor_cur_flag = False
                else:
                    output.append(f"\t - Currency: Gil | Cost: {price}")
                    if vendor_cur_flag is True:
                        currency["currencies"][0] += price
                        vendor_cur_flag = False

        # Tradeshop Info...
        if item.tradeshops is not None:
            LOGGER.debug("<%s.%s> | Parsing TradeShops for Item | Item: %s", __class__.__name__, "_parse_makeplace_item", item)
            shop_cur_flag = True
            output.append("#### **Tradeshops**:")
            for cur_shop in item.tradeshops[:3]:
                output.append(
                    f"- [{cur_shop.get('name')} | {cur_shop.get('shop_name')}]({cur_shop.get('url', 'N/A')})",
                )
                currency_item: Item | None = cur_shop.get("currency")
                price = cur_shop.get("price", 0)
                if currency_item is not None:
                    # See if the currency exists; if not set a default value of 0
                    if currency["currencies"].get(currency_item.id) is None:
                        currency["currencies"][currency_item.id] = 0

                    output.append(f"\t - Currency: {currency_item.name} | Cost: {price}")
                    if shop_cur_flag is True:
                        currency["currencies"][currency_item.id] += price
                        shop_cur_flag = False
                else:
                    output.append(f"\t - Currency: Gil | Cost: {price}")
                    if shop_cur_flag is True:
                        currency["currencies"][0] += price
                        shop_cur_flag = False

        if len(ingredients) > 0:
            LOGGER.debug(
                "<%s.%s> | Parsing Crafting Ingredients for Item | Item: %s | # of Ingredients: %s | Array: %s",
                __class__.__name__,
                "_parse_makeplace_item",
                item,
                len(ingredients),
                ingredients,
            )
            for entry in ingredients:
                ref_item: ShoppingItem | None = ingredients.get(entry)
                if ref_item is not None:
                    res = self._parse_makeplace_item(data=ref_item, currency=currency, depth=depth + 1)
                    # We want to insert a link/ref for the Item this ingredient is related to.
                    res[0][1:1] = [f"- **Crafting Ingredient for** [{item.name}]({item.name.lower().replace(' ', '-')}-{item.id})"]
                    output.extend(res[0])
        return output, currency

    def _parse_makeplace_shopping(self, data: Shopping) -> Optional[list[str]]:
        """Create an array of Markdown formatted strings from our :class:`Shopping` provided data.

        Parameters
        ----------
        data : :class:`Shopping`
            Our MakePlace Shopping data from :class:`Moogle.makeplace_housing`.

        Returns
        -------
        :class:`Optional[list[str]]`
            List of Markdown formatted strings.

        Raises
        ------
        :class:`MoogleLookupError`
            If we fail to find the Currency Item ID in our Final Fantasy 14 Items.

        """
        output: list[str] = []
        output.append("# MakePlace Shopping List:")
        output.append("*Note*: Marketboard Total includes Tax. *(mb listing count * price per unit + tax)*\n")
        output.append(f"__[TeamCraft List URL]({data.get('teamcraft_url', '')})__")
        items: dict[int, ShoppingItem] | None = data.get("items")
        if items is None:
            return None
        output.append(f"\n- Total # of Items: {data.get('total_item_count', 'UNK')}\n----")

        items: dict[int, ShoppingItem] | None = data.get("items")
        if items is None:
            return None

        data["currencies"] = {"marketboard_gil": 0, "currencies": {0: 0}}
        currency: ShoppingCurrency = data["currencies"]

        for entry in items:
            value: ShoppingItem | None = items.get(entry)
            if value is None:
                continue
            res = self._parse_makeplace_item(data=value, currency=currency)
            output.extend(res[0])
            currency = res[1]
            output.append("\n")
            output.append("---")
        output.append("## Total Costs:")
        output.append(f"**Total Marketboard Gil**: {currency['marketboard_gil']:,d}\n")
        output.append(f"**Total Vendor Gil**: {currency['currencies'][0]:,d}\n")
        output.append("### Currencies:")
        for key, count in currency["currencies"].items():
            if key == 0:
                continue
            try:
                currency_item: Item = self.get_item(item=str(key), limit_results=1)
            except MoogleLookupError:
                LOGGER.error("<%s.%s> | Failed to find Currency Item | Item: %s", __class__.__name__, "_parse_makeplace_shopping", key)
                raise

            output.append(f"[{currency_item.name}]({currency_item.garland_tools_url}) | Count: {count:,d}\n")

        return output

    async def create_itemlist(
        self,
        makeplace_data: MakePlaceData,
        atools_data: bytes | str,
        omit_item_names: Optional[list[str]] = None,
        omit_inv_locs: Optional[list[InventoryLocation]] = None,
    ) -> list[InventoryItem]:
        """Compares MakePlace JSON data with Allagon Tools CSV data to find items not in your inventory.

        Parameters
        ----------
        makeplace_data : :class:`MakePlaceData`
            The MakePlace JSON data.
        atools_data : :class:`bytes | str`
            The Allagon Tools CSV data.
        omit_inv_locs : :class:`Optional[list[InventoryLocationEnum]]`, optional
            The inventory location of the item to omit from our returned list, by default is None.
            - If `None`, will use the global `ATOOLS_OMIT_INV_LOCS`.
        omit_item_names : :class:`Optional[list[str]]`, optional
            Any item names to omit such as `Free Company Credits` as it's not apart of the XIV Item.json, by default [].
            - If `None`, will use the global `ATOOLS_OMIT_ITEM_NAMES`.


        Returns
        -------
        :class:`list[InventoryItem]`
            A list of :class:`InventoryItem` objects not found in your inventory, with `quantity` as the number still missing.

        """
        have_items: list[InventoryItem] = self.parse_atools_csv(
            atools_data,
            omit_inv_locs=ATOOLS_OMIT_INV_LOCS if omit_inv_locs is None else omit_inv_locs,
            omit_item_names=ATOOLS_OMIT_ITEM_NAMES if omit_item_names is None else omit_item_names,
        )
        want_items: list[InventoryItem] = self._parse_makeplace_json(makeplace_data)

        # Total on hand per Item ID, as the same item can sit in several inventories (bag, retainer, storeroom..).
        # We count into our own dict so the parsed inventory items keep their quantities.
        on_hand: dict[int, int] = {}
        for inv_entry in have_items:
            on_hand[inv_entry.id] = on_hand.get(inv_entry.id, 0) + inv_entry.quantity

        missing: list[InventoryItem] = []
        for want in want_items:
            owned: int = on_hand.get(want.id, 0)
            used: int = min(owned, want.quantity)
            on_hand[want.id] = owned - used
            want.quantity -= used
            if want.quantity > 0:
                missing.append(want)

        return missing

    @overload
    async def makeplace_housing(self, items: list[Item], *, to_markdown: Literal[True]) -> Optional[list[str]]: ...

    @overload
    async def makeplace_housing(self, items: list[Item], *, to_markdown: bool = ...) -> Shopping: ...

    # TODO(@k8thekat): See about using our InventoryItem array and deduct item.recipe ingredients from our on hand quantity/etc
    async def makeplace_housing(
        self,
        items: list[Item],
        *,
        to_markdown: bool = False,
        **kwargs: Unpack[CurMarketBoardParams],
    ) -> Shopping | Optional[list[str]]:
        """Parses an array of :class:`Item` objects to convert into a :class:`MakePlaceShopping` data struct..

        .. note::
            Iterates through our list of :class:`Item` objects and populate attributes such as `mb_current`, `gathering`,
            `recipe` and `garlandtools_data` to then be parsed into :class:`MakePlaceShopping`.


        Parameters
        ----------
        items : :class:`list[Item]`
            A list of Final Fantasy 14 Item objects.
        to_markdown : :class:`bool`, optional
            Convert the resulting data into a Markdown style sheet, by default False.
        **kwargs : :class:`Unpack[CurmarketBoardParams]`
            Any additional params to pass to `<UniversalisAPI.get_bulk_current_data()>`.

        Returns
        -------
        :class:`MakePlaceShopping | Optional[list[str]]`
            Either a :class:`TypedDict` structured with the parsed data or
            if `to_marketdown` is `True` will return a list of strings formatted in a Markdown structure..

        """
        shopping: Shopping = {}
        url: str | None = self.teamcraft_list(items)
        shopping["teamcraft_url"] = "" if url is None else url
        shopping["total_item_count"] = len(items)
        shopping["items"] = {}

        for item in items:
            if item.mb_current is None:
                await item.get_current_marketboard(**kwargs)
            if item.garlandtools_data is None:
                # print("Garland Tools Data for Item", item.name)
                await item.get_garlandtools_data()
                item.get_vendors()
                item.get_tradeshops()
            if item.gathering is not None:
                await item.gathering.get_gathering_nodes()
            # See if the item already exists; if not populate a generic `Crafting` dict for it.
            # else, we update the count and go to our next entry.
            if shopping["items"].get(item.id) is None:
                shopping["items"][item.id] = {"item": item, "count": 1, "ingredients": {}}
            else:
                shopping["items"][item.id]["count"] += 1
                continue

            # Recipe check, then update our Crafting struct related to key.
            if item.jobrecipes is not None:
                # set up an ingredients dict related to our Item, keyed by the ingredient's Item ID.
                item_ingredients: dict[int, ShoppingItem] = shopping["items"][item.id].setdefault("ingredients", {})
                for recipe in item.jobrecipes:
                    for ingredient in recipe:
                        # If the ingredient has a recipe; let's parse it's information.
                        if ingredient[0].jobrecipes is not None:
                            # We are going to access the "items" key only to update our parent level Item.
                            # print("Parsing ingredient Name | Count", ingredient[0].name, ingredient[1])
                            data: Shopping = await self.makeplace_housing(items=[ingredient[0]])
                            res: dict[int, ShoppingItem] | None = data.get("items", None)
                            if res is not None:
                                # We update the count based upon the recipe ingredient amount at top level.
                                res[ingredient[0].id]["count"] = ingredient[1]
                                item_ingredients.update(res)
                            else:
                                continue
                        else:
                            if item.mb_current is None:
                                await item.get_current_marketboard(**kwargs)
                            if ingredient[0].garlandtools_data is None:
                                # print("Garland Tools Data for Item", item.name)
                                await ingredient[0].get_garlandtools_data()
                                ingredient[0].get_vendors()
                                ingredient[0].get_tradeshops()
                                if ingredient[0].gathering is not None:
                                    await ingredient[0].gathering.get_gathering_nodes()
                            item_ingredients[ingredient[0].id] = {"item": ingredient[0], "count": ingredient[1], "ingredients": {}}
                    break
        if to_markdown is True:
            return self._parse_makeplace_shopping(data=shopping)
        return shopping
