# TODO
The current issues and TODOs for `Moogle Intuition`.
- Setup pypi/etc
- Double check docstrings and names.
- Perform a Unit Test.

## Features:
- Add full Currency parsing to build Enums.

- Support Company/FC Workshop Items?
-- CompanyCraftSequence.csv has part fields -> CompanyCraftPart.csv has process fields -> CompanyCraftProcess.csv that has the actual item and quantity values


## MakePlace
- Finish integration


## GarlandTools Parsing
- Support `Item` -> Instance parsing (where to get/etc)
- Support `Item` -> Quest info
- Support `Item` -> Vendor Info


## Issues:
- `InventoryRecipe` in `ext/allagan_tools` has its own `get_crafting_cost()` and `total_ingredient_quantity`, both still ignore how many a pre-craft makes.
- 87 items have two or more rows in `gathering_item.json` (a level each). `Item.gathering` uses the last row.
- `Gathering.quest` is `True` when the row names a required quest, as the sheet's old `quest` column is gone. Is `unknown4` or `unknown5` the old flag?
