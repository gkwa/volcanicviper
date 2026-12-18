# recipe-cleanup eval

Does the skill leave every wikilink in its new recipe notes pointing at a note, and link the ingredients each case requires?

Each run gets a throwaway vault built from git, and cannot read or write the real one.

<!-- run three times -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/run.py --repeat 3
```

<!-- compare another model -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/run.py --repeat 3 --model haiku
```

<!-- check notes by hand, silent when every link resolves -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/check_links.py --vault "/Users/mtm/Documents/Obsidian Vault" "/Users/mtm/Documents/Obsidian Vault/emilyrnunn creamy cauliflower leek soup with havarti.md"
```

- `case.json` holds the prompt, the vault commit to start from, and the number of recipe notes expected
- `results-matched.csv` gets one row per run
- `results.csv` holds the baseline runs made without memory or a subagent fetch
- each trial gets a copy of the vault memory, and at most 4 run at a time
- scratch vaults and transcripts stay under `/Users/mtm/.cache/recipe-cleanup-eval`

The run uses the deployed skill in `/Users/mtm/.claude/skills`, so deploy an edit before measuring it.

<!-- score saved runs again, printing only the failures -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/rescore.py /Users/mtm/.cache/recipe-cleanup-eval/20261217-195855-sonnet
```

## cut-down test

It cleans up only the soup, from saved text, with no outline pass.

The saved text is someone else's writing, so it stays out of git and is fetched once.

<!-- save the recipe text -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/fetch_fixture.py
```

<!-- run the cut-down test -->
```
uv run --no-active --no-project /Users/mtm/pdev/taylormonacelli/volcanicviper/evals/recipe-cleanup/run.py --case case-small.json --repeat 5 --model sonnet
```
