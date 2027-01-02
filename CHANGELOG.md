# Version - 4.1.1-dev - [42dba80](https://github.com/k8thekat/moogles_intuition/commit/42dba80)
- *Claude AI-Assisted*

## Release notes
- `Recipe.get_base_materials()` returns the right totals, with each pre-craft rounded up to whole crafts.
- `Recipe.get_crafting_cost()` and `Recipe.total_ingredient_quantity` count whole crafts of a pre-craft too.
- `Moogle.get_suggested_price()` reports the World or DataCenter and the quality asked for.
- `Moogle.get_suggested_price()` raises `MoogleLookupError` for an item with no listings or no sale history.
- `Item.gathering` is set for gatherable items. It was `None` for every item.
- `Fishing.fishing_spots` leaves out a spot with no place name.
- `Fish.get_angler_data()` fetches the FF14 Angler maps when the build couldn't reach the site.
- Market data is no longer read from the 2 day GarlandTools cache.
- `Moogle.get_item()` accepts `match` with any `limit_results`.
- Added `py.typed`.

## Issue fixes

### moogle_intuition/modules.py
- Fixed `Recipe.get_base_materials()` returning wrong totals.
	- It ignored `count` and overwrote a material two pre-crafts share.
	- A pre-craft is totalled, then rounded up to whole crafts.
- Fixed `Recipe.get_crafting_cost()` ignoring how many a pre-craft makes.
- Changed `Recipe.total_ingredient_quantity` to total `get_base_materials()`.
- Fixed `Moogle.get_suggested_price()` reporting `UNK` and `NQ`.
	- It raises `MoogleLookupError` with no listings or no sale history.
	- It keeps every entry when `filter_results` removes them all.
- Fixed `Item.gathering` being `None` for every item.
	- `Gathering.quest` is read from `required_quest`, the `quest` column is gone.
- Removed spots with no place name from `Fishing._get_fishing_spots()`.
- Added `Moogle._get_angler_maps()`, `Fish.get_angler_data()` calls it when the maps are missing.
- Changed `Moogle()` to give `UniversalisAPI` the session it was passed.
	- It was given the GarlandTools `CachedSession`.
- Fixed `Moogle.get_item()`'s overloads.
	- An `int` for `limit_results` is typed `Item | list[Item]`.
- Removed an unneeded `# pyright: ignore`.

### moogle_intuition/ext/allagan_tools/__init__.py
- Removed three unneeded `# pyright: ignore` comments from `get_inv_item()`.

### moogle_intuition/__init__.py
- Bumped the version to `4.1.1-dev`.

### moogle_intuition/_types.py
- Added `required_quest` and `unknown0` to `GatheringData`, `quest` is optional.

### moogle_intuition/py.typed, MANIFEST.in
- Added `py.typed` and included it in the package.

### TODO.md
- Removed the fixed issues, added three open issues.

## TODO cleanup

### TODO.md
- Removed the import issue, `development` imports since `919ca2c`.

## Development files

### unit_test.py
- Added a build test script.

### NOTES.md
- Added notes on version bumps and commit structure.

### moogle_intuition/ff14angler/ff14angler_fish.json
- Added the merged FF14 Angler fish data, a response file for development.

## Moved onto neko_devkit

### local.py
- Replaced the copied helpers with the neko_devkit imports.
- Moved `csv_parse()` out of the removed `Local` class.
- Added `MoogleLauncher` for the `-dev` flag.
- Added a `build()` function for the `-build` flag.
- Moved the launch code under a `__main__` check.
- Changed the dumps folder to `.local_data/dumps`.

### pyproject.toml
- Swapped `asqlite` for `neko-devkit`, pinned to v0.5.0.
- Added Ruff's numpy docstring convention.
- Moved Ruff's rule lists under `[tool.ruff.lint]`.
	- Ruff warns about the old spelling.
- Updated Pyright's log folder exclude.
- Added the `[tool.land_check]` settings.

### uv.lock
- Updated for the new dev dependency.

### .gitignore
- Changed the ignored names to the `.` prefix.

### .responses
- Renamed from `_responses`.

### .vscode/tasks.json
- Added the docstring tasks, which run neko_devkit's commands.

## Inventory crafting and recipe lookups
- Added a space before the colon in docstring parameters and attributes.
	- Pylance shows a raw `%%REF` placeholder without it.

### moogle_intuition/modules.py
- Added `Item.material_for` and `Item.get_recipes()`.
	- Backed by a new item to recipe lookup built on `Moogle.build()`.
- Added `Recipe.get_base_materials()`.
- Added `Builder.get_items_by_ui_category()`.
- Fixed `get_history_marketboard_bulk()` returning an empty list.
- Fixed `amount_ingredient` values of 0 not being set to None.
- Fixed `_get_fishing_spots()` accepting an empty spot list.
- Fixed a bad format code in the history marketboard error log.
- Switched crafting cost and ingredient totals to `Item.recipe`.
- Defaulted `PlaceName.name` to `name_no_article`, then an empty string.
- Added the Item ID to unknown enum warnings.
- Renamed `is_untradeable` to `is_untradable`.
- Added docstrings to the private lookup helpers and dunder methods.
- Reworded the `JobRecipe` attribute docstrings.

### moogle_intuition/_types.py
- Renamed `is_untradeable` to `is_untradable`.
- Typed `RecipeData.item_result` as an `int`.
- Moved the `DataCenter` and `World` imports to `async_universalis._enums`.

### moogle_intuition/_enums.py
- Added `EquipSlotCategory.offhand_tool`.

### moogle_intuition/ext/allagan_tools/__init__.py
- Renamed `Recipe` to `InventoryRecipe` and `JobRecipe` to `InventoryJobRecipe`.
- Added `AllaganTools.get_inv_item()`.
- Added `InventoryItem.get_recipes()`.
- Added `InventoryRecipe.get_crafting_cost()`, which deducts from an inventory.
- Added `InventoryRecipe.total_ingredient_quantity`.
- Changed `inventory_crafting()` to take `inventory`, `missing` and `used` arguments.
- Made `atools_data` optional on `InventoryItem`.
	- Missing values default to NQ, a quantity of 1 and `InventoryLocation.NULL`.
- Defaulted `parse_atools_csv()` omit lists to the module globals.
	- Passing None now keeps every item.

### moogle_intuition/ext/allagan_tools/_enums.py
- Added `InventoryLocation.RETAINER`, `HOUSING` and `HOUSING_INTERIOR_APPEARANCE`.
- Renumbered the housing locations to 91 through 94.
- Added `__all__`.

### moogle_intuition/ext/allagan_tools/_types.py
- Made `RecipeCrafting.inventory` required.

### moogle_intuition/ext/makeplace/__init__.py
- Changed `MakePlace` to inherit from `AllaganTools`.
	- Uses its `parse_atools_csv()` and `InventoryItem`.
- Removed the Allagan Tools CSV parser, omit lists and `InventoryItem`.
- Fixed `_parse_makeplace_json()` always returning an empty list.
- Merged repeated MakePlace items into one entry with a quantity.
- Fixed `create_itemlist()` changing the parsed inventory quantities.
	- It now returns each missing item with the quantity still needed.
- Added `__version__` and `version_info`.
- Changed shopping `ingredients` from a list to a dict.
	- `makeplace_housing()` now fills it by Item ID.
- Updated to `fishing_spots` and `jobrecipes`.

### moogle_intuition/ext/makeplace/_enums.py
- Removed the duplicate `InventoryLocation` enum.

### moogle_intuition/ff14angler/__init__.py
- Added `Angler.build_enff14angler_json()`.
	- Merges the scraped location files into one fish keyed dict.
- Added `Angler._load_json()`.
- Switched the scraped location data to `FishingDataPartial`.
- Moved the `pathlib` import into the type checking block.

### moogle_intuition/ff14angler/_types.py
- Renamed `FishingData` to `FishingDataPartial`.
- Added `FishingData` and `LocationData` for the merged fish data.

### local.py
- Moved the file helpers into a `Local` class.
- Added an `SQLHandler` class for `asqlite`.
- Added inventory crafting and marketboard test functions.
- Removed the old tradeshop and parse test functions.
- Changed `--upgrade` to run `uv` without a shell.
- Suppressed `KeyboardInterrupt` on the `-local` and `-dev` runs.

### numpy_template/numpy.mustache
- Added a space before the parameter colon.

### .vscode/settings.json
- Enabled reStructuredText support in Pylance.

### pyproject.toml
- Added `asqlite` as a dev dependency.
- Ignored ruff `TD002`.
- Excluded hidden folders, `node_modules`, `__pycache__` and `local.py` from Pyright.
- Excluded `local.py` from Ruff and the check hook.
- Turned on Ruff's preview formatter.
	- Matches the editor, which keeps hugged brackets.

### uv.lock
- Updated `async-universalis` to 6.0.0.dev0.
- Added `asqlite`.

### CONTRIBUTING.md
- Updated the commit message structure for `neko-changelog`.
- Added a version bump section.

### TODO.md
- Removed the base ingredient breakdown feature.
- Added the known issues.

## Build without FF14 Angler

### moogle_intuition/modules.py
- Fixed `Moogle.build()` failing when FF14 Angler can't be reached.
	- The three angler maps stay `None`, and the error is logged.
- Fixed `Fish.angler_id` and `Fish.name` being unset without a fish map.
- Fixed `FishingSpot.angler_url` raising without a location ID.

### moogle_intuition/ff14angler/__init__.py
- Fixed `Angler.get_fish_id_mapping()` raising on a failed request.
	- Returns `None`, as `get_location_id_mapping()` does.

## neko_devkit 0.5.0

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.5.0.

# Version - 4.1.0-dev - [a149689](https://github.com/k8thekat/moogles_intuition/commit/a149689)
## License metadata
- *Claude AI-Assisted*

### pyproject.toml
- Updated `license` to the SPDX string `GPL-3.0-or-later`.
	- setuptools drops the table form on 2027-02-18.
- Added `license-files`.
- Removed the license classifier.
- Raised the `setuptools` minimum to `77.0`.

## neko_devkit pin
- *Claude AI-Assisted*

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.3.1.
	- It writes the subject line as the theme for a commit with no theme line.

## neko_devkit changelog
- *Claude AI-Assisted*

### .github/workflows/changelog.yml
- Replaced with the neko_devkit workflow, pinned to v0.2.0.

### .github/scripts/gen_changelog.py
- Removed, `neko-changelog` replaces it.

## Changelog workflow branch


### .github/workflows/changelog.yml
- Triggers on `development`, the branch the generator checks for; it was set to `developer`, which this repo does not have.

## Changelog generator fixes


### .github/scripts/gen_changelog.py *w/Claude
- Version lookup searches for the first `# Version -` header instead of assuming line 0, and accepts the older `## Version -`.
- Fixed the first line of every commit being dropped; `git log` was passed `'--format="%B"'`, and without a shell the quotes are literal.
	- Theme headers were lost and a `$` first line was never skipped once a release spanned more than one commit.
- Headers are one `#` deeper than the commit line and always spaced, so `# file.py` becomes `## file.py` and `## Sub` nests as `### Sub`.
- Branch check uses `git branch --show-current` instead of the first line of `git branch`, which is alphabetical.
- The branch error message reported the closed `changelog` file instead of the branch.

## Added parameter passthrough from `GarlandTools.icon()` to `get_icon()`.
- Minor lib import changes.
- Minor documentation changes.
- Added missing currency items to the `Currency` Enum.

## Updates to ff14 Angler
- Removed a duplicate property definition from Allagan Tools `Recipe` object.
- Added "fish_map" property to `Angler` objects to map fish names to ids.
- Added functionality to "parse" the enff14angler website locations into a JSON structured dict.
- Added mooch information when getting location based fish data for `Angler` data.

## Added Garlandtools URL to Fish/Fishing Spots
- Added a new property to `Fishing` classes.

## Fixed bug in Moogle.
- Found a bug due to remaining attributes attached to our `Item` class and the `_mb_current`, `_mb_history` attributes from old code. Updated attributes and fixed related functions.

## More XIVAPI updates and en.ff14angler website parsing fixes.
- Updated the data types from CSV parsing.
- Formatting changes during string conversion of objects and printing.
- Added a new attribute to `Item`, called "recipe". Simply a "0" index of `JobRecipe`.
- Updated AllaganTools classes to mimic the `Recipe` and `Item` classes respectively.
- Updated documentation for AllaganTools classes.

## XIVAPI Schme update
- Added a new function called `csv_parse_v2` to handle the new XIVDatamining schema. They removed `types` and other information from the start of the csv files.
- Added `use_v2` parameters to functions that could call `csv_parse` can now also call `csv_parse_v2`.
- Organized a few functions alphabetically.
- Fixed typo in `URL` table.

## Typo in Urls.
- F.....

## XIVDatamining fix
- Updated the file URLs for XIVAPI repo.
- Added two variables called `LANGUAGE` and `BRANCH` for possible future changes in URLs.
- Added a try/except logic check inside `Builder.file_validation` to deal with ConnectionErrors raised due to invalid URLs/requests.
- Fixed a logic bug inside `Moogle.build` that could put the library in an unusable state after rebuilding the files.

## New Features
- Moved all "externally" fetched data to a new object called `External` for easier copying of data from object to object.
- Added an `external` attribute and docstring documentation related to the change.
- Updated all references to external data to their proper attributes.
- Added a new property to `Recipe` objects called "total_ingredient_quantity"; which returns the total quantity of every ingredient in it's most base format.
- Added a new "Moogle" class called `AllaganTools`; documentation is not entirely complete as this feature is still in development.
- Added supporting data structures and files related to further development of `AllaganTools`.

## Fishing update
- Updated logic for `to_json()` function of base class `Object`.
- Added a private attribute for storing an `Item ID`-> `[Fishing Spot IDs, ...]`
	- Added logic to build ref array.
- New private function called `_reference_dict_via_key()` to create the reference dict for Fishing Spots.
- Updated `get_garlandtools_data()` docstring to match the logic to handle network request errors.
- Updated `get_icon()` docstring to match the logic to handle data errors.
- Updated `get_gathering_nodes()` docstring to match the logic to handle data errors.
- Added a new private function for our `Fishing()` object called `_get_fishing_spots()` to use our new array with.
- Renamed `_get_fishing_spot()` to `_get_fishing_spot_byid()` to better align with what it does.
- Added `iter` and `len` support for the `Fishing()` object.

## Added a version req for future releases.
- Version locked "async-garlandtools" to `>=1.4.1` to handle the issue of `get_icon` failing on newer content items.
- Version locked "async-universalis" to `>=5.0.1-dev` to handle the Enum changes for searching.

## Minor formatting and functionality changes.
- Updated async-garlandtools.
- Added a `to_json` function to convert objects back into their raw format.
- Changed the `id` attribute of `JobRecipe` to `recipe_id` to prevent attribute overlap from `Object` class.
- Updated logic for `get_angler_data` to support Parent Zone name's along with area name and IDs.
- Added a new data structure called `PartialItemData` to allow for creation of "generic" items with default JSON data values to create `Item` objects from them.
	- This was to address the item `fccredit`.
- Fixed logic error in `rebuilding_files` that was not removing old files thus causing a `FileExists` error.
- Changed the parameter in `build` named `rebuild_data` to `relocate_data` to better explain what it is doing.
- Added logic check for shop/trade shop information due to an ID value coming back non-numeric (eg. `fccredit`).

## Minor update to FF14 Angler module
- Updated Version Info and formatting changes
- Sorted functions and updated docstrings.
- Made tag functions staticmethods.

## Minor update to the FF14 Angler module.
- Added an `area_mapping` attribute to Angler to resolve a sub area's parent zone name.
- Added a function to take a `location_id` and return the parent area name and sub area name and id.
- Added attributes to `AnglerFish` related to the new zone information.

## Fixed logic for `get_crafting_cost`
- Updated the key value "ingredients" for `ShoppingItem` to "NotRequired".
- Updated existing code using the TypedDict.

## Formatting changes and class updates.
- Changed enum values to be `snake_case`.
- Updated all code to support enum changes.
- Updated doc strings.
- Fixed logic bug in `get_gathering_nodes` returning an empty array.
- Fixed recursion bug in `Fishing` class init.
- Added `item_ui_category` attribute to an `Item` to help identify currencies.

#### Converter
- Updated logic in `parse_shopping_data` and bumped sale_velocity_limit to `1`.

#### MakePlace
- Changed return type of `_parse_makeplace_json` from `list[Item]` to `list[InventoryItem]` to better track quantities/etc for partial craft calculations.
- Formatted enums to `snake_case`
- Moved `InventoryLocation` under `./ext/makeplace/_enums`.
- Moved `AllagonToolsInventoryCSV` to `./ext/makeplace/_types`.

#### FF14Angler
- Updated `__repr__` logic in base class `PartialAngler`.

# Version - 1.0.0-dev - [67db0a1](https://github.com/k8thekat/moogles_intuition/commit/67db0a1)
## First stable Dev Release
- Updated documentation and added more modules to `__all__`.
- Relocated functionality regarding file handling into the `Builder` class.
- Relocated TeamCraft List generator to our base `Object` class.
- Fixed cache item logic in `Moogle.get_item()`
- Relocated functionality regarding `Recipe`, `Gathering` and `Fishing` to their respective classes.
- Relocated MakePlace related functionality to it's own structure.
- Updated naming conventions on marketboard functionality.
-- Fixed logic handling for bulk searching.
- Added `currency_spender` function to see what sells the "fastest" over currency price per unit.
- Fixed iteration logic bug in `Moogle.currency_spender()` function.
- Added more GarlandTools data handling to an `Item`.
- Added functionality to Iterate through `JobRecipe` recipes and `Recipes` ingredients and counts.
- Changed attributes referencing item ids to now resolve to actual `Item` objects, if applicable.
- Added `get_crafting_cost` for `Recipe` crafting vs purchasing.
- Fixed logic bug in fetching ff14 angler information for a `Fish` object.
- Added functionality to get  gathering node information related to a `Gathering` object from GarlandTools.
-- Added a `GatheringNode` class to handle the information.
- Updated `SuggestedPrice` functionality to support updated `UniversalisAPI` parameters.

### Fixed FF14 Angler lookups.
- Relocated functions related to an Item such as Gathering, Fishing and Recipes to the `Item` class.
- Updated docstrings for multiple class attributes.
- Sorted functions tied to `Builder` class.
- Added support for ignoring validation and rebuilding local data for our `Moogle` class via `Moogle.build` parameters.
- Finished docstring for `teamcraft_list` function.
- Added support for Garlandtools Data parsing for Gathering Nodes related to an `Item` class.
- Changed naming convetion of FF14angler class object integration in relation to an `Item` class along with attribute updates.

### Updated Item and Pyproject.toml
- Set `Item.description` default value to `None`.
- Updated pyproject.toml configs.

### Minor data change.
- Added `icon` attribute back to `Item` to make GarlandTools Icon data fetching simpler.
- `Item.get_icon` logic changed; no longer requires GarlandTools Data.
"
"# Updated Garlandtools data parsing.
- Removed logic to fetch data from `Item.get_vendors()` and `Item.get_tradeshops()`.


### Minor bug fixes and testing of Allagon Tools and GarlandTools API.
- Added Patch enum.
- Added Housing related enum values for `InventoryLocation`.
- Added test code to local.py for working on Allagon Tools and MakePlace.
- Updated TODO.md

## New! -> MakePlace Integration
- Added types for MakePlace JSON parsing.
- Added TeamCraft list generator.
- Added overloads for `Universalis` integration methods.
- Rebuilt the `currency_spender` function. (Still testing).
- Added a `universalis_url` property to the `Item` class object.
- Added `get_vendors` and `get_tradeshops` function for GarlandTools data.
- Added an `id` property to `JobRecipe`.
- Added `get_crafting_cost` function to `JobRecipe` and `Recipe`. See docstrings~
- Removed item lookup inside `Recipes` to prevent recursion bugs.
- Added comparison dunder methods to `InventoryItem`.

## ISSUES
- Fixed more `CachedSession` issues and un-initialized supporting classes. (GarlandTools, Universalis and Angler)
- Fixed logic bug in `get_item` resulting in returning `None`.
- Fixed logic issue with `get_current_marketboard` and `get_history_marketboard` not catching `Universalis` errors.
- Fixed cached session being closed early or not being used as the default session.
- Fixed typo in data structure checking for `_get_gathering_level`.

### Missing ff14angler data.
- Added a `MANIFEST.in` for ff14angeler data.
- Updated session handling for GarlandTools using CachedSessions.

### Updated gitHub actions.
- Forgot to update project_name and dir.

### Updated imports.
- Forgot to update package name.
- Added `async_universalis`.
- Failed `universalis` version resolution.
- Added get_icon for an `Item`.

## First beta-dev commit..
- Added github workflows and scripts.
- Added issue template.
- Added TODO and CHANGELOG info.
- Added VScode extension support.
- Added en.ff14angler response json structures for development.
- Added `local.py` for development.
- Re-organized repo and files.
- Split `GarlandToolsAPI` code into a separate library called `GarlandToolsAPI_wrapper`.
- Parsing of AllaganTools CSV data.
- Suggestive pricing for an Item based upon World/DC.
- Added Currency spender function to see fetch sellable items based upon a certain currency.
- Added Cheapest price searching for an item.

### v4.0.0 - Refactor
- Switched to new package manager. `uv`.
- Fixed typo's in Legal notices throughout library.
- Changed naming conventions of classes throughout library for clarity and simplicity.
- Added error/exception classes.
- Massive re-write on all classes, modules and functions. Simplified logic throughout.

### v`3.0.0`
- Relocated FF14Angler data structures to their own folder and files.
- Added support for Spearfishing and Spearfishing spots.
- Began adding functionality for FF14Angler website data parsing.
- Added a `sanitize_values` function to deal with entries of `place_name.json` having invalid strings in the name value.

### v`2.1.1` - FF14 Angler updates.
- Added docstrings to the `bs4` Soup class overwrites to help with typing.
- Changed the inheritance of `CustomTag` to `bs4.Tag` and redefined the `.find()` function separately.

### v2.1.0
- Implemented `bs4` parsing of FF14Angler website to fetch specific fishing location information.
- New type `FishDataTyped` to handle the return of `FFXIVHandler.get_fish_data()`.

### v2.0.0
- Forgot the `__init__.py` - oops~

### v2.0.0
- Updated `__all__` for `_enums.py` to include the upcoming FishingSpot information.
-- Added additional values to `InventoryLocationEnum` to handle Allagon Tools CSV data.
-- Added a `FishingSpotCategoryEnum` to handle the "type" of fishing action needed to catch said fish.
- New entries for `_types.py` to handle AllagonTools, FF14Angler and `FFXIVHandler.get_item()` parameters.
- `FFXIVObject` implementation to house base functionality and redue redundant code.
- `FFXIVInventoryItem` class to handle Allagon Tools CSV parsing was made.
- Updated type definition for multiple ClassVars.
- Added support for Universalis on an `FFXIVItem` and added a bulk marketboard search to `FFXIVHandler`.
-- Added a mutl_field attribute to Universalis for trimming API fields.
-- Added a new type for handling bulk marketboard search results data.
- Added `FFXIVHandler.parse_atools_csv` to handle an Allagon Tools CSV file.

Co-authored-by: Lightning <LightningTH@users.noreply.github.com>

### v.1.1.0 - Marketboard Support
- Relocated `Universalis` related TypedDicts to their respective file inside the `universalis/` dir.
- Removed un-needed attributes from `FFXIVHandler` related to CSV data.
- Updated types of multiple function parameters.
- Removed `overloads` for `FFXIVHandler.get_item()` until I understand them better.
- Finished remaining docstring TODOs for `FFXIVHandler`.
- Added function `FFXIVHandler.get_mb_current_data()`  to retrieve Universalis marketboard data which supports lists of entries either by name or ids.
- Added funciton `FFXIVItem.mb_current_data()` to retrieve Universalis marketboard data for the related item.
- Added `logger.debug` logic to `UniversalisAPI.get_current_data()`.
- Updated types for class `universalis.CurrentData` and `universalis.CurrentKeys`.

### v1.0.0
- Rebuilt structure of `FFXIVHandler` to validate files on init. Will fetch relevant data if required.
- Added `FFXIVHandler.build_handler()` function to build required data for operation.
- Seperated GarlandTools and Universalis into their own directories to better facilitate file structure via imports.

- Updated TODO and .gitingore.


# Version - 0.0.0 [000000]
- Initial build of the project.
...