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
- `development` HEAD doesn't import. `modules.py` imports `FishingDataPartial`, which only exists in the uncommitted `ff14angler/_types.py`.
- `Recipe.get_base_materials()` returns wrong totals.
    - The loop variable `count` shadows the `count` parameter, so `count=10` returns the same as `count=1`.
    - `results.update()` overwrites materials shared between pre-crafts. Iron Lance gives 3 Iron Ore and 2 Ice Shard, should be 6 and 3.
- `Item.gathering` is `None` for every item.
    - `_gathering_items_ref` maps gathering id -> item id, but `_is_gatherable()` looks it up by item id. Needs `flip_key_value=True`.
    - With that flipped, `_is_gatherable()` still fails, it requires a `quest` key that `gathering_item.json` no longer has (columns renamed to `unknown4`/`unknown5`?).
- `FishingSpot` lists spots whose `place_name` is 0 (Merlthor Goby, Malm Kelp). They probably shouldn't be listed at all.
- A `Moogle` built while FF14 Angler can't be reached keeps its angler maps as `None`. Nothing fetches them later.
- `get_suggested_price()` reports `World.UNK` when `world_or_dc` is passed and `NQ` when `item_quality="HQ"` is passed. Both checks should be `is not None`.
- `Moogle()` hands `UniversalisAPI` the Garland Tools `CachedSession`, so market data is cached for 2 days (`expire_after=172800`).
- `Moogle.get_item()`'s second overload is wrong.
    - It says any `limit_results: int` returns `list[Item]`, but a variable holding 1 returns the `Item` itself. Pyright misses it.
    - It leaves out `match`, so type checkers reject `match` unless `limit_results=1`.
    - Return `Item | list[Item]` there, or always return a list and add a separate method for a single `Item`?
- No `py.typed` file.
