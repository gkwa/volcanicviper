---
name: price-products
description: "Fetch current store prices for one or more products and record them in their vault notes, skipping anything priced within the last month. Takes a product, several products, a recipe note, or any note with a list of items. Searches every store with pinepossum, one product at a time, then runs bargainbadger-price-update for each. Use when asked to price products, fetch or check prices for ingredients or a shopping list, or run the pricing routine."
---

## Input

Any mix of these:

- a product name
- several product names
- a recipe note
- any markdown note with a list of items, linked or plain text

For a recipe, use its linked ingredients.

For any other note, use the items it lists.

## Resolve items

Match each item to its product note in the vault at /Users/mtm/Documents/Obsidian Vault, following aliases, redirect stubs and accented filenames.

macOS stores accented filenames decomposed, so normalise both the link and the filename to the same Unicode form before comparing them.

Create a product note for any item that lacks one, and tag it `product`.

Give a new product note a recipe search link, as other product notes have:

```markdown
## recipes using leeks

[leeks recipes](<obsidian://search?query=tag:recipe "leeks">)
```

Price each product once, even when it appears under several names.

Skip water and ice.

## Freshness

Skip anything priced within `--max-age`, which defaults to `1mo`.

```
/price-products --max-age 1w leeks, garlic
```

`--max-age` takes a compact duration, such as `10d`, `1w` or `3mo`.

`--max-age 0d` searches everything again.

A window said in words, such as "within the last two weeks", means the same as the switch.

A date in a prices heading or in the Date column of a price table counts.

A note with neither has never been priced.

## Before searching

Say what will be searched, what is skipped and how long it will take, at about 3m per search.

Ask about all unclear items in one round.

## Search

Run one product at a time, across all stores:

```sh
uv run --no-active --project /Users/mtm/pdev/taylormonacelli/pinepossum pinepossum run --no-chime --term leeks
```

Record each term with its UTC start and end time, because the write-up selects rows by that window.

For more than one product, loop inside a single background script.

Exit status 1 means a store failed, so carry on with the next product.

Any higher status means the run could not start, so stop and report it.

Chrome has to be open with the pinepossum extension loaded.

Keep the Mac awake until the whole job is done, plus 30m, with the stay-awake skill, then release it.

If a store shows a captcha or bot check, skip that store, carry on, and say so, so it can be cleared by hand.

## Write up

Start only after every search has finished, because reading the minimoths database during a search can make stores fail.

Run the bargainbadger-price-update skill for each product, using several agents in parallel.

Give each agent the term and time window, and its own scratch folder outside the vault.

Commit each note on its own.

Do not push.

## Finish

Ding once, when everything is done:

```sh
afplay --volume 3 /System/Library/Sounds/Glass.aiff
```

Report the lowest price and store for each product, and anything doubtful, out of stock or failed.
