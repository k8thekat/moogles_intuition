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

import copy
import csv
import logging
from typing import TYPE_CHECKING, ClassVar, Literal, NamedTuple, Optional, Unpack, overload

from moogle_intuition import Item as MoogleItem, Moogle, Recipe as MoogleRecipe
from moogle_intuition.errors import MoogleLookupError
from moogle_intuition.ext.allagan_tools._types import RecipeCrafting
from moogle_intuition.modules import JobRecipe as MoogleJobRecipe

from ._enums import InventoryLocation

if TYPE_CHECKING:
    from collections.abc import Iterator

    from moogle_intuition._types import CurMarketBoardParams, ItemData, ObjectParams, RecipeData, RecipeLookUpData, ShoppingItem
    from moogle_intuition.ext.allagan_tools._types import AllaganToolsData
    from moogle_intuition.modules import DataTypeAliases

    from ._types import AllaganToolsInventoryCSV, RecipeCrafting


LOGGER = logging.getLogger(__name__)

ATOOLS_OMIT_INV_LOCS: list[InventoryLocation] = [
    InventoryLocation.FREE_COMPANY,
    InventoryLocation.CURRENCY,
    InventoryLocation.CRYSTALS,
    InventoryLocation.GLAMOUR_CHEST,
    InventoryLocation.MARKET,
    InventoryLocation.ARMOIRE,
    InventoryLocation.ARMORY,
    InventoryLocation.EQUIPPED_GEAR,
]
"""Default Omitted Inventory Locations:
```
    InventoryLocation.FREE_COMPANY,
    InventoryLocation.CURRENCY,
    InventoryLocation.CRYSTALS,
    InventoryLocation.GLAMOUR_CHEST,
    InventoryLocation.MARKET,
    InventoryLocation.ARMOIRE,
    InventoryLocation.ARMORY,
    InventoryLocation.EQUIPPED_GEAR
```
"""

ATOOLS_OMIT_ITEM_NAMES: list[str] = []
DATETIMEFMT: str = "%d/%m | %H:%M(%Z)"

__all__ = ("ATOOLS_OMIT_INV_LOCS", "ATOOLS_OMIT_ITEM_NAMES", "AllaganTools", "InventoryItem", "InventoryRecipe")
__version__ = "1.0.1"


class VersionInfo(NamedTuple):
    major: int
    minor: int
    revision: int
    release_level: Literal["release", "development"]


version_info: VersionInfo = VersionInfo(major=1, minor=0, revision=1, release_level="development")


class AllaganTools(Moogle):
    """An expanded handler similar to :class:`Moogle`; but has the ability to parse `Allagan Tools` CSV data."""

    @overload
    def get_inv_item(self, item: str, *, limit_results: Literal[1], match: int = ...) -> InventoryItem: ...

    @overload
    def get_inv_item(self, item: str, *, limit_results: int = ...) -> list[InventoryItem]: ...

    def get_inv_item(self, item: str, *, limit_results: int = 10, match: int = 80) -> InventoryItem | list[InventoryItem]:
        """Retrieves a possible match to the `item_name` or `item_id` parameter as an FFXIV Item.

        Parameters
        ----------
        item : :class:`str`
            Search for a Final Fantasy 14 Item, by name or item id.
        match : :class:`int`, optional
            The percentage required for the Fuzzy match comparison, by default 80.
        limit_results : :class:`int`, optional
            You can limit the number of results if needed; otherwise it will return the only 10 entries by default.

        Returns
        -------
        :class:`Item | list[Item]`
            A list or single entry of an Item.

        Raises
        ------
        :class:`MoogleLookupError`
            If we are unable to find the item parameter provided for any reason.

        """
        res: MoogleItem | list[MoogleItem] = super().get_item(item=item, limit_results=limit_results, match=match)  # pyright: ignore[reportArgumentType]
        if isinstance(res, list):
            return [InventoryItem.from_obj(entry) for entry in res]  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]

        return InventoryItem.from_obj(res)

    # Handles interactions with AllaganTools CSV data and Moogles Intuition as a separate class.
    def parse_atools_csv(
        self,
        data: bytes | str,
        *,
        omit_item_names: Optional[list[str]] = ATOOLS_OMIT_ITEM_NAMES,
        omit_inv_locs: Optional[list[InventoryLocation]] = ATOOLS_OMIT_INV_LOCS,
    ) -> list[InventoryItem]:
        r"""Parse a Allagon Tools Inventory CSV.

        Take's the `bytes` or `str` array and returns a list of :class:`InventoryItem`.
        - These objects are a smaller reference of :class:`FFXIVItem` as they contain character specific information.

        Parameters
        ----------
        data : :class:`bytes | str `
            The source of the CSV file data. This assumes the data structure of the CSV file is using `\n` as a seperator for rows.
        omit_inv_locs : :class:`Optional[list[InventoryLocationEnum]]`, optional
            The inventory location of the item to omit from our returned list, by default is :variable:`ATOOLS_OMIT_INV_LOCS`.
        omit_item_names : :class:`Optional[list[str]]`, optional
            Any item names to omit such as `Free Company Credits` as
            it's not apart of the XIV Item.json, by default :variable:`ATOOLS_OMIT_ITEM_NAMES`.

        Returns
        -------
        :class:`list[InventoryItem]`
            Returns a list of converted CSV data into InventoryItem.

        """
        if isinstance(data, bytes):
            data = data.decode(encoding="utf-8")

        keys = data.split("\n")[0]

        if omit_inv_locs is None:
            omit_inv_locs = []

        if omit_item_names is None:
            omit_item_names = []

        # Keys= "Favorite?", "Icon", "Name", "Type", "Total Quantity Available", "Source", "Inventory Location"
        # We know the structure of res to be Iterator[AllagonToolsInventoryCSV].
        # _keys: list[str] = keys.strip().replace("?", "").lower().replace(" ", "_").split(",")
        _keys: list[str] = ["favorite", "icon", "name", "type", "total_quantity_available", "source", "inventory_location"]
        res: Iterator[AllaganToolsInventoryCSV] = csv.DictReader(data.split("\n")[1:], fieldnames=_keys)  # type: ignore[reportAssignmentType]
        next(res)  # force bypass the header/keys
        LOGGER.debug(
            "<%s.%s> | Reading CSV data. | keys: %s | data size: %s",
            __class__.__name__,
            "parse_atools_csv",
            _keys,
            len(data[len(keys) :]),
        )
        inventory: list[InventoryItem] = []
        for entry in res:
            if entry["name"].lower().startswith("free company credits") or entry["name"].lower() in omit_item_names:
                LOGGER.debug("<%s.%s> | Skipping entry. | entry: %s", __class__.__name__, "parse_atools_csv", entry["name"])
                continue
            # Given we are using item names; there is a "small" chance it will return incorrect items
            # but it should find everything as it's directly from the game.
            try:
                found: MoogleItem = self.get_item(item=entry["name"], limit_results=1, match=95)
            except MoogleLookupError:
                LOGGER.warning("<%s.%s> | Failed to lookup item name. | item: %s", __class__.__name__, "parse_atools_csv", entry["name"])
                continue

            # Build from the CSV row so the item keeps its quantity, quality, source and inventory location.
            item: InventoryItem = InventoryItem.from_obj(found, **entry)

            # inv_item: InventoryItem | None = InventoryItem.from_obj(obj=item, **entry)
            # if inv_item is None:
            #     LOGGER.warning(
            #         "<%s.%s> | Failed to convert Item -> InventoryItem. | item: %s", __class__.__name__, "parse_atools_csv", item,
            #     )
            #     continue
            # If we have inventory locations to omit and our item is NOT in that list of locations, lets add it to our results.
            if item.location not in omit_inv_locs:
                inventory.append(item)

        return inventory


class InventoryItem(MoogleItem):
    """Represents an Item from a parsed Allagon Tools Inventory CSV file.

    Attributes
    ----------
    name : :class:`str`
        The name of the item.
    id : :class:`int`
        The item ID.
    quality : :class:`Literal["HQ", "NQ"]`
        The quality of the item, either HQ or NQ.
    quantity : :class:`int`
        The number of said item from the CSV data.
    source : :class:`str`
        Who has the item, typically a character, retainer or FC name.
    location : :class:`InventoryLocationEnum`
        What type of inventory the item is located, such as Bag, Saddlebag, Glamour chest...

    """

    name: str
    id: int
    quality: Literal["HQ", "NQ"]
    quantity: int
    source: str
    location: InventoryLocation

    _jobrecipes: Optional[MoogleJobRecipe | InventoryJobRecipe]

    _locations: ClassVar[dict[str, InventoryLocation]] = {
        "armory": InventoryLocation.ARMORY,
        "armoire": InventoryLocation.ARMOIRE,
        "bag": InventoryLocation.BAG,
        "currency": InventoryLocation.CURRENCY,
        "crystals": InventoryLocation.CRYSTALS,
        "equipped gear": InventoryLocation.EQUIPPED_GEAR,
        "free company": InventoryLocation.FREE_COMPANY,
        "glamour chest": InventoryLocation.GLAMOUR_CHEST,
        "market": InventoryLocation.MARKET,
        "premium saddlebag left": InventoryLocation.PREMIUM_SADDLEBAG_LEFT,
        "premium saddlebag right": InventoryLocation.PREMIUM_SADDLEBAG_RIGHT,
        "saddlebag left": InventoryLocation.SADDLEBAG_LEFT,
        "saddlebag right": InventoryLocation.SADDLEBAG_RIGHT,
        "housing interior placed": InventoryLocation.HOUSING_INTERIOR_PLACED,
        "housing interior storeroom": InventoryLocation.HOUSING_INTERIOR_STORED,
        "housing exterior placed": InventoryLocation.HOUSING_EXTERIOR_PLACED,
        "housing exterior storeroom": InventoryLocation.HOUSING_EXTERIOR_STORED,
    }

    def __init__(self, data: ItemData, atools_data: Optional[AllaganToolsData] = None, **kwargs: Unpack[ObjectParams]) -> None:
        """Build your InventoryItem object.

        Parameters
        ----------
        data : :class:`ItemData`
            The JSON data from XIV Item JSON.
        atools_data : :class:`ItemData`
            The JSON data from Allagan Tools CSV parsing.
        **kwargs : :class:`Unpack[ObjectParams]`
            Any additional functionality such as a :class:`Angler` object or :class:`UniversalisAPI` object.
            - By default the :class:`Moogle` object is required for functionality.

        """
        super().__init__(data, moogle=kwargs["moogle"])
        self._repr_keys = ["name", "id", "quality", "quantity", "location", "source"]
        __slots__ = (
            "inventory_location",
            # "name",
            "source",
            "total_quantity_available",
            "type",
        )
        if atools_data is None:
            atools_data = {}

        for key in __slots__:
            value: Optional[int | bool | str] = atools_data.get(key)

            if key.lower() == "type":
                if value is None:
                    self.quality = "NQ"
                if isinstance(value, str) and value.lower() == "nq":
                    self.quality = "NQ"

                elif isinstance(value, str) and value.lower() == "hq":
                    self.quality = "HQ"

            elif key.lower() == "total_quantity_available":
                if value is None:
                    self.quantity = 1
                    continue
                self.quantity = int(value)

            elif key.lower() == "inventory_location":
                if value is None:
                    self.location = InventoryLocation.NULL
                    continue
                if isinstance(value, str):
                    self.location = self._convert_inv_loc_to_enum(location=value)

            else:
                setattr(self, key, value)

        if self._jobrecipes is not None:
            self._jobrecipes = self._get_item_job_recipes(self.id)

    def __eq__(self, other: object) -> bool:  # noqa: D105
        return super().__eq__(other=other)

    def __hash__(self) -> int:  # noqa: D105
        return super().__hash__()

    def __lt__(self, other: object) -> bool:  # noqa: D105
        return super().__lt__(other=other)

    def __copy__(self) -> InventoryItem:
        """A "generic" copy of the object typically to `de-reference` similar objects.

        Returns
        -------
        :class:`InventoryItem`
            A new `InventoryItem` object.

        """
        new_data: AllaganToolsData = {}
        new_data["inventory_location"] = self.location.name
        new_data["total_quantity_available"] = self.quantity
        new_data["source"] = self.source
        new_data["type"] = self.quality
        new = InventoryItem(self._raw, atools_data=new_data, moogle=self._moogle)  # pyright: ignore[reportArgumentType] # I am unsure how to narrow the scope of the `self._raw` for an Item.
        new._external = self.external
        return new

    @staticmethod
    def _convert_inv_loc_to_enum(location: str) -> InventoryLocation:
        """Convert a provided location string from the Allagon Tools CSV into a :class:`InventoryLocationEnum`.

        Parameters
        ----------
        location : :class:`str`
            The inventory location string.

        Returns
        -------
        :class:`InventoryLocationEnum`
            The converted inventory location as an Enum, otherwise will return a `NULL` inventory slot if lookup fails.

        """
        for key, value in InventoryItem._locations.items():
            if location.lower().startswith(key):
                return value

        return InventoryLocation.NULL

    @staticmethod
    def from_obj(obj: MoogleItem, **data: Unpack[AllaganToolsData]) -> InventoryItem:
        """Converts an existing :class:`MoogleItem` into an InventoryItem for use with Inventory deduction via Recipe/Crafting ingredients.

        Parameters
        ----------
        obj : :class:`MoogleItem`
            An existing Moogle Item object to be converted.
        **data : :class:`Unpack[AllaganToolsData]`, optional
            All keys in :class:`AllaganToolsData` are optional, default values will be filled in.
            ```
            "inventory_location" = "NULL"
            "total_quantity_available" = 1
            "source" = "UNK"
            "type" = "NQ"
            ```

        Returns
        -------
        :class:`InventoryItem`
            The resulting converted item with the additional attributes set including any external data attached to the original Item.

        """
        # Key validation for our passed in data.
        new_data: AllaganToolsData = {}
        new_data["inventory_location"] = data.get("inventory_location", "NULL")
        new_data["total_quantity_available"] = data.get("total_quantity_available", 1)
        new_data["source"] = data.get("source", "UNK")
        new_data["type"] = data.get("type", "NQ")
        new: InventoryItem = InventoryItem(data=obj._raw, atools_data=new_data, moogle=obj._moogle)  # pyright: ignore[reportArgumentType] # We have type control via object validation.
        new._external = obj.external
        return new

    @property
    def jobrecipes(self) -> Optional[InventoryJobRecipe]:
        """Any recipe information stored in seperately attached attributes related to the :class:`Item`, if applicable.

        Returns
        -------
        :class:`Optional[JobRecipe]`
            Returns any related recipe information as an object representing the data from the recipe.json.

        """
        if type(self._jobrecipes) is MoogleJobRecipe:
            return InventoryJobRecipe.from_obj(self._jobrecipes)
        if type(self._jobrecipes) is InventoryJobRecipe:
            return self._jobrecipes
        return None

    @property
    def recipe(self) -> Optional[InventoryRecipe]:
        """The first job specific recipe, if applicable.

        Returns
        -------
        :class:`Optional[Recipe]`
            A representation of a Final Fantasy 14 Recipe.

        """
        if self._jobrecipes is not None:
            return InventoryRecipe.from_obj(self._jobrecipes[0])
        return self._jobrecipes

    def _get_item_job_recipes(self, item_id: int) -> InventoryJobRecipe | None:
        LOGGER.debug(
            "<%s.%s> | Searching... Job Recipe by Item ID: %s | Entries: %s",
            __class__.__name__,
            "_get_item_job_recipes",
            item_id,
            len(self._moogle._recipe_lookups),
        )

        data: Optional[DataTypeAliases] = self._moogle._recipe_lookups.get(str(item_id), None)
        if data is None or "CRP" not in data:
            return None

        return InventoryJobRecipe(data=data, item=self, moogle=self._moogle)

    def get_recipes(self) -> Optional[list[InventoryRecipe]]:
        """Fetches all Recipe objects that this :class:`Item` is an ingredient for.

        Returns
        -------
        :class:`Optional[list[Recipe]]`
            A list of :class:`Recipe` objects pre populated related to this :class:`Item`.

        """
        recipe_ids: list[int] | None = self.material_for
        results: list[InventoryRecipe] = []

        if recipe_ids is None:
            return None

        for entry in recipe_ids:
            try:
                data: Optional[DataTypeAliases] = self._moogle._recipes.get(str(entry), None)
                if data is None or "item_result" not in data:
                    LOGGER.warning("<%s.%s> | Failed to find a Recipe ID. | Recipe ID: %s", __class__.__name__, "get_recipes", entry)
                    continue
                item_data: Optional[DataTypeAliases] = self._moogle._items.get(str(data["item_result"]))
                if item_data is None or ("equip_slot_category") not in item_data:
                    LOGGER.warning(
                        "<%s.%s> | Failed to find the Item Result. | Recipe ID: %s | Item ID: %s",
                        __class__.__name__,
                        "get_recipes",
                        entry,
                        data["item_result"],
                    )
                    continue

                item: InventoryItem = InventoryItem(data=item_data, moogle=self._moogle)
                res = InventoryRecipe(recipe_id=str(entry), data=data, item=item, moogle=self._moogle)

            except MoogleLookupError:
                LOGGER.warning("<%s.%s> | Failed to find a Recipe ID. | Recipe ID: %s", __class__.__name__, "get_recipes", entry)
                continue
            if res not in results:
                results.append(res)
        return results if len(results) > 0 else None


class InventoryJobRecipe(MoogleJobRecipe):
    """A represensation of Job specific information related to a Final Fantasy 14 Item.

    .. note::
        Each Disciple of Hand has an attribute and related :class:`Recipe` information, if applicable.
        - Supports iteration to access Job specific :class:`Recipe` objects.


    .. note::
        Inherits attributes and functions from :class:`Object`.


    Attributes
    ----------
    CRP : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Carpenter, if applicable.
    BSM : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Blacksmith, if applicable.
    ARM : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Armorsmith, if applicable.
    GSM : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Goldsmith, if applicable.
    LTW : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Leatherworker, if applicable.
    WVR : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Weaver, if applicable.
    ALC : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Alchemist, if applicable.
    CUL : :class:`Optional[InventoryRecipe]`
        The InventoryRecipe specific for the job of a Culinarian, if applicable.

    """

    _item: MoogleItem | InventoryItem
    CRP: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Carpenter, if applicable."
    BSM: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Blacksmith, if applicable."
    ARM: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Armorsmith, if applicable."
    GSM: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Goldsmith, if applicable."
    LTW: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Leatherworker, if applicable."
    WVR: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Weaver, if applicable."
    ALC: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Alchemist, if applicable."
    CUL: Optional[MoogleRecipe | InventoryRecipe]
    "The `InventoryRecipe` specific for the job of a Culinarian, if applicable."

    def __init__(self, data: RecipeLookUpData, item: InventoryItem, **kwargs: Unpack[ObjectParams]) -> None:
        """Build your `InventoryJobRecipe` object.

        Parameters
        ----------
        data : :class:`RecipeLookUpData`
            The JSON data.
        item : :class:`Item`
            The Final Fantasy :class:`Item` object associated to the :class:`Recipe` data.
        **kwargs : :class:`Unpack[ObjectParams]`
            Any additional functionality such as a :class:`Angler` object or :class:`UniversalisAPI` object.
            - By default the :class:`Moogle` object is required for functionality sake.

        """
        super().__init__(data=data, item=item, **kwargs)

        # This ensure consistency when accessing attributes.
        self._item = item

        # This is to update the Job attributes to the proper objects for Allagan Tools
        for key in self.__slots__:
            value: Optional[str | int | bool] = data.get(key, None)
            if value is None:
                continue
            if isinstance(value, int) and value != 0:
                if self.recipe_id is None:
                    self.recipe_id = value
                # This takes the value data and builds our FFXIVRecipe class from the raw JSON stored on our Moogle class.
                try:
                    recipe = self._get_recipe(str(value))
                    setattr(self, key, recipe)
                except MoogleLookupError:
                    LOGGER.warning("<%s> | Failed to Recipe ID. | Recipe: %s", __class__.__name__, value)
                    setattr(self, key, value)
            else:
                setattr(self, key, None)

    def _get_recipe(self, recipe_id: str) -> InventoryRecipe:
        """Lookup a Final Fantasy 14 Recipe by ID.

        Parameters
        ----------
        recipe_id : :class:`str`
            The recipe ID.

        Returns
        -------
        :class:`Recipe`
            A Recipe object containing crafting related information.

        Raises
        ------
        MoogleLookupError
            If the Recipe ID doesn't have the proper dict key.

        """
        # I am storing str "Recipe ID" : int "Item Result ID"
        LOGGER.debug(
            "<%s.%s> | Searching... recipe_id: %s | entries: %s",
            __class__.__name__,
            "_get_recipe",
            recipe_id,
            len(self._moogle._recipes),
        )

        data: Optional[DataTypeAliases] = self._moogle._recipes.get(recipe_id, None)
        if data is None or "item_result" not in data:
            raise MoogleLookupError(recipe_id, "recipe_id", "_get_recipe", self)

        if type(self._item) is InventoryItem:
            return InventoryRecipe(recipe_id=recipe_id, data=data, item=self._item, moogle=self._moogle)
        return InventoryRecipe(recipe_id=recipe_id, data=data, item=InventoryItem.from_obj(self._item), moogle=self._moogle)

    def __iter__(self) -> Iterator[InventoryRecipe]:
        _iter = 0
        while _iter < len(self.__slots__):
            try:
                attr = self.__slots__[_iter]
                data = getattr(self, attr)
                # We don't want to return any `int` or `None` values when during our loops.
                if isinstance(data, int) or data is None:
                    _iter += 1
                    continue
            except IndexError:
                raise StopIteration from IndexError

            _iter += 1
            yield data

    @staticmethod
    def from_obj(obj: MoogleJobRecipe) -> InventoryJobRecipe:
        """Convert your Moogle JobRecipe item into a Allagan Tools :class:`JobRecipe`.

        Similar to :class:`JobRecipe`; but simply a transformer to handle the :class:`Recipe` objects.

        Parameters
        ----------
        obj : :class:`MoogleJobRecipe`
            Convert an existing Moogle JobRecipe object into an Allagan Tools Recipe.

        Returns
        -------
        :class:`JobRecipe`
            A Allagan Tools based JobRecipe object to house the Allagan Tools Recipe objects.

        """
        new: InventoryJobRecipe = InventoryJobRecipe(obj._raw, item=InventoryItem.from_obj(obj._item), moogle=obj._moogle)  # pyright: ignore[reportArgumentType] # Type control comes from the function obj Type.
        return new


class InventoryRecipe(MoogleRecipe):
    """An extension of :class:`MoogleRecipe` for Allagan Tools interactions and functionality.

    .. note::
        Has functionality to calculate item quanity based upon provided Inventory information, see `inventory_crafting()`

    """

    item_result: MoogleItem | InventoryItem
    amount_result: int

    ingredient0: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient0: Optional[int]
    ingredient1: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient1: Optional[int]
    ingredient2: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient2: Optional[int]
    ingredient3: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient3: Optional[int]
    ingredient4: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient4: Optional[int]
    ingredient5: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient5: Optional[int]
    ingredient6: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient6: Optional[int]
    ingredient7: Optional[MoogleItem | InventoryItem | int]
    amount_ingredient7: Optional[int]

    @property
    def total_ingredient_quantity(self) -> int:
        """The cummilative total of every ingredient and it's quantity."""
        val = 0
        for item in self:
            if item.recipe is not None:
                val += item.recipe.total_ingredient_quantity
                continue
            val += item.quantity
        return val

    def __init__(self, recipe_id: str, data: RecipeData, item: InventoryItem, **kwargs: Unpack[ObjectParams]) -> None:
        """Build your InventoryRecipe object.

        Parameters
        ----------
        recipe_id : :class:`int`
            The Final Fantasy 14 recipe id.
        data : :class:`RecipeData`
            The JSON data.
        item : :class:`Item`
            The Final Fantasy :class:`Item` object associated to this :class:`Recipe`.
        **kwargs : :class:`Unpack[ObjectParams]`
            Any additional functionality such as a :class:`Angler` object or :class:`UniversalisAPI` object.
            - By default the :class:`Moogle` object is required for functionality sake.

        """
        super().__init__(recipe_id=recipe_id, data=data, item=item, **kwargs)
        # We replace MoogleRecipe keys, because of the amount changes.
        # self._repr_keys = ["id", "craft_type", "item_result", "is_expert", "item_required", "amount_result"]
        # self._repr_keys.extend([f"item_ingredient{idx}" for idx in range(8)])
        for entry in [f"amount_ingredient{idx}" for idx in range(8)]:
            self._repr_keys.remove(entry)

        self.item_result = item
        # This all relies on the above `super()` call.
        ikeys = [f"ingredient{idx}" for idx in range(8)]
        for idx, entry in enumerate(ikeys):
            value: int | MoogleItem | None = getattr(self, entry)
            if isinstance(value, MoogleItem):
                amount: int | None = getattr(self, f"amount_ingredient{idx}")
                if amount is not None:
                    setattr(self, entry, InventoryItem.from_obj(value, total_quantity_available=amount))
                    setattr(self, f"amount_ingredient{idx}", amount)

    def __iter__(self) -> Iterator[InventoryItem]:
        """Yields a tuple containing :class:`Item` and item count:class:`int`."""
        _iter = 0
        while _iter < 8:
            try:
                ingredient: Optional[InventoryItem] = getattr(self, f"ingredient{_iter}")
                # count: Optional[int] = getattr(self, f"amount_ingredient{_iter}")
                if isinstance(ingredient, int) or (ingredient is None):
                    _iter += 1
                    continue

            except IndexError:
                raise StopIteration from IndexError

            _iter += 1
            yield ingredient

    @staticmethod
    def from_obj(obj: MoogleRecipe) -> InventoryRecipe:
        """Convert your Moogle Recipe item into a Allagan Tools :class:`InventoryRecipe`.

        Similar to :class:`MoogleRecipe`; but simply a transformer to handle the :class:`InventoryRecipe` objects.

        Parameters
        ----------
        obj : :class:`MoogleRecipe`
            Convert an existing Moogle Recipe object into an Allagan Tools Recipe.

        Returns
        -------
        :class:`InventoryRecipe`
            A Allagan Tools based Recipe object to house the Allagan Tools Item objects.

        """
        if "can_quick_synth" not in obj._raw:
            err = "The data structure provided is not of the right type. Missing key `can_quick_synth`."
            raise TypeError(err)

        new: InventoryRecipe = InventoryRecipe(
            recipe_id=str(obj.id),
            data=obj._raw,
            item=InventoryItem.from_obj(obj.item_result),
            moogle=obj._moogle,
        )
        return new

    # TODO: Finish Inventory support and try func.
    async def get_crafting_cost(
        self,
        inventory: Optional[list[InventoryItem]] = None,
        *,
        count: int = 1,
        **kwargs: Unpack[CurMarketBoardParams],
    ) -> Optional[dict[int, ShoppingItem]]:
        """Fetches purchasing information related to the Recipe and it's ingredients.

        Retrieve Item, Marketboard, Vendor and Tradeshop information and returns the data in a useful structure.

        Parameters
        ----------
        count : :class:`int`, optional.
            Number of "ingredients" times number of Items to craft, default is 1.
        inventory : :class:`list[InventoryItem]`
            An array of `InventoryItem` objects as materials to use in checking craftability of this Recipe.
        **kwargs : :class:`Unpack[CurMarketBoardParams]`
            Any additional params to pass to `<UniversalisAPI.get_bulk_current_data()>`.

        Returns
        -------
        :class:`Optional[dict[int, ShoppingItem]]`
            Information about every Item needed to craft this Recipe.

        """
        # First iteration; set's the data structure up.
        # if results is None:
        results: dict[int, ShoppingItem] = {}
        if inventory is None:
            inventory = []

        # We are getting all the items and ingredients to craft the item.
        for ingredient in self:
            ingr_count: int = ingredient.quantity * count
            if ingredient.garlandtools_data is None:
                await ingredient.get_garlandtools_data()
                ingredient.get_vendors()
                ingredient.get_tradeshops()

            if ingredient.mb_current is None:
                await ingredient.get_current_marketboard(**kwargs)
            # If the item is in our Inventory, we see if we have enough to craft the recipe then
            # update our inventory and our recipe values.
            if ingredient in inventory:
                inv_item: InventoryItem = inventory[inventory.index(ingredient)]
                if inv_item.quantity >= ingr_count:
                    # Subtract recipe cost from our inventory.
                    inv_item.quantity -= ingr_count
                    ingr_count = 0
                else:
                    ingr_count -= inv_item.quantity

            if results.get(ingredient.id) is None:
                results[ingredient.id] = {"item": ingredient, "count": ingr_count}
            else:
                results[ingredient.id]["count"] += ingr_count
            # This is for the item if it has it's own recipe
            if ingredient.recipe is not None:
                res: dict[int, ShoppingItem] | None = await ingredient.recipe.get_crafting_cost(
                    count=ingr_count,
                    inventory=inventory,
                    **kwargs,
                )
                if res is not None:
                    results[ingredient.id]["ingredients"] = res

        return results

    def inventory_crafting(
        self,
        inventory: list[InventoryItem],
        *,
        count: int = 1,
        missing: Optional[list[InventoryItem]] = None,
        used: Optional[list[InventoryItem]] = None,
    ) -> RecipeCrafting:
        """Calculates the missing and used "Items" based upon the supplied Inventory array.

        Which can be used to calculate crafting cost, missing number of items vs completion or other stats.

        .. note::
            Use (:class:`Recipe.total_ingredient_quantity` / `data["used"]`) to calculate percent of ingredients for Recipe.

        Parameters
        ----------
        count : :class:`int`, optional
            The number of said item you wish to craft, by default 1.
        inventory : :class:`list[InventoryItem]`
            An array of `InventoryItem` objects as materials to use in checking craftability of this Recipe.
        missing : :class:`list[InventoryItem]`, optional
            An array of `InventoryItem` objects as the materials missing from your supplied inventory and are required for this Recipe.
        used:  :class:`list[InventoryItem]`, optional
            An array of `InventoryItem` objects as materials that were used to craft this Recipe.

        Returns
        -------
        :class:`RecipeCrafting`
            A dictionary with relevant crafting data seperated by the keys "used", "missing" and
            "inventory" which each house an array of :class:`InventoryItem`s.

        """
        i_item: InventoryItem

        # inventory: list[InventoryItem] = data.get("inventory", [])
        # used: list[InventoryItem] = data.get("used", [])
        # missing: list[InventoryItem] = data.get("missing", [])
        LOGGER.debug("<%s.%s> | Running deductions. | len(inventory): %s | len(self): %s", self, "crafting_cost", len(inventory), len(self))

        if missing is None:
            missing = []
        if used is None:
            used = []
        res: RecipeCrafting = {"inventory": inventory, "missing": missing, "used": used}
        for recipe_item in self:
            if recipe_item in inventory:
                i_item = inventory[inventory.index(recipe_item)]
                offset: int = i_item.quantity - (count * recipe_item.quantity)
                # If the recipe calls for more items than we have in our inventory,
                # lets check if below 0, make a copy of the item and insert it into our
                # "missing" list and set the negative quantity accordingly.
                if offset <= 0:
                    offset = abs(offset)
                    # Update our used array.
                    if recipe_item not in used:
                        # This assumes we used all the inventory item quantity;
                        # so with the copy we automatically have our "used" quantity.
                        used.append(copy.copy(i_item))
                    else:
                        used[used.index(recipe_item)].quantity += i_item.quantity

                    # clearly we used up all our inventory item; so remove it.
                    if offset == 0:
                        inventory.remove(i_item)
                        continue

                    # Update our missing array only when we don't have enough items.
                    if recipe_item not in missing:
                        # We need to adjust the "Missing" because we were short on quantity only.
                        m_item: InventoryItem = copy.copy(recipe_item)
                        m_item.quantity = offset
                        missing.append(m_item)
                    else:
                        missing[missing.index(recipe_item)].quantity += offset

                # This updates our inventory
                # This assumes we had more inventory quantity than the recipe; so using the quantity from the recipe
                # should provide an accurate "usage" quantity value.
                i_item.quantity = offset
                if recipe_item not in used:
                    used.append(copy.copy(recipe_item))
                else:
                    used[used.index(recipe_item)].quantity += offset
            else:
                if recipe_item.jobrecipes is not None:
                    res = next(iter(recipe_item.jobrecipes)).inventory_crafting(count=count, **res)
                else:
                    # We only want to add "non" recipe items because we know they
                    # don't have the Recipe item from above and we are deducting the ingredients of the recipe from their inventory.
                    if recipe_item not in missing:
                        missing.append(copy.copy(recipe_item))
                    else:
                        missing[missing.index(recipe_item)].quantity += recipe_item.quantity

        return res
