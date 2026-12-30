from moogle_intuition import Moogle
from moogle_intuition.ext.allagan_tools import AllaganTools, InventoryItem, RecipeCrafting


async def build_test() -> None:
    """|CORO|

    Tests the FFXIVBuilder class.

    Testing the build function,
    also making sure it can get Fish/Fishing related items, Recipe and gatherable items properly.

    """
    item_handler: Moogle = await Moogle().build()
    # Item lookup test.
    item: Item = item_handler.get_item(item="Angelfish", limit_results=1)  # Angelfish
    item.level_item
    print(item)  # noqa:

    # Fishing Item test
    # This is to check the types of Fish vs SpearFishing
    print(type(item.fishing))
    print(item.fishing)

    # FF14 Angler Test...
    data: Optional[AnglerFish] = await item.fishing.get_angler_data()
    print(data)
    print(data.best_bait())

    # Recipe Item Test
    item: Item = item_handler.get_item(item="27300")  # Titania Shadow Box
    print(item)
    print(item.recipe)

    # Gathering Item Test
    item: Item = item_handler.get_item(item="36164")  # Bismuth Ore
    print(item)
    print(item.gathering)

    # Marketboard Test
    await item_mb_test(item="27300")


async def item_mb_test(item: str) -> Item | list[Item]:
    """Co-routine"""
    item_handler = await Moogle().build()
    stime = time()
    items: list[Item] = item_handler.get_item(item=item)

    print(len(items))
    if isinstance(items, list):
        for entry in items:
            print(entry.name, entry.id)
            print(entry.recipe)
            print(entry.get_current_marketboard())
    LOGGER.info("Completed item_name search in %s seconds...", format(time() - stime, ".3f"))
    return items

async def recipe_crafting_cost_from_inventory():
    moogle: Moogle = await Moogle().build(ignore_validation=True)
    steel_spear = "Steel Spear" # Nested crafting recipes
    wind_shard = InventoryItem.from_obj(moogle.get_item("wind_shard", limit_results=1))
    iron_ore = InventoryItem.from_obj(moogle.get_item("iron ore", limit_results=1))
    bomb_ash = InventoryItem.from_obj(moogle.get_item("bomd ash", limit_results=1))
    bomb_ash.quantity = 1
    iron_ore.quantity = 2
    wind_shard.quantity = 5
    fake_inv: list[InventoryItem] = [bomb_ash, iron_ore, wind_shard]
    item = moogle.get_item(steel_spear, limit_results=1)
    # print(item)
    # print(item._raw)
    inv_item = InventoryItem.from_obj(item)
    # print(inv_item)
    if inv_item.recipe is None:
        return
    val = 0
    for recipe in inv_item.recipe:
        # print(recipe)
        # input()
        res: RecipeCrafting = recipe.inventory_crafting(inventory=fake_inv)
        for item in res.get("used", []):
            val += item.quantity
        print("Missing Quantity", val)
        print("Recipe Quantity", inv_item.recipe[0].total_ingredient_quantity )
        print((val / inv_item.recipe[0].total_ingredient_quantity )*100)
        # print(res["inventory"])
        # print("MISSING")
        # print(res["missing"])
    # print(type(inv_item.recipe), inv_item.recipe)
    # if inv_item.recipe is not None:
    #     for job in inv_item.recipe:
    #         print(type(job), job)
    # print(await item.get_garlandtools_data())
    # print(await item.get_icon())
    # await currency(moogle)

async def garlandtools_icon_test(moogle: Moogle, item_name: str) -> None:
    item = moogle.get_item(item_name, limit_results=1)
    print(await item.get_icon())

