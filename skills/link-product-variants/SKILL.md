---
name: link-product-variants
description: "Link a product note's variants to their parent in the Obsidian vault: the plain-name note links to every variant and every variant links back, followed by an outline-headings pass on each touched note. Takes one product, several, or all products. Use when asked to link product variants, link variants to a parent note, connect the parsley notes together, add parent and variant links, or run the variant linking on the vault."
---

## Linking product variants

Vault path: `/Users/mtm/Documents/Obsidian Vault`

The plain-name note is the parent, for example `parsley.md`.

The parent links to every variant, and every variant links back to the parent.

### Step 1 — set the scope

A named product means only that product's family.

A named variant means the family it belongs to.

"All products", or no product named together with a request to sweep the vault, means every family in the vault.

If neither a product nor a sweep was asked for, ask which.

### Step 2 — find the candidates

Candidates are root notes carrying the `product` tag whose filename contains the parent name, or a synonym the family's notes state, such as "another name for".

For a sweep, list all `product` notes with the islandiguana skill, passing `--max-depth 1`, and group them by the plain name they share.

### Step 3 — keep only true variants

A variant is a product note about that product itself in another form, type or cultivar, such as `dried parsley` or `flat leaf parsley`.

Recipes that use the product are not variants.

A different product that merely has the word in its name is not a variant, for example `cream cheese` for `cream`, or `peanut butter` for `butter`.

Read the note when the filename does not settle it.

If there is no plain-name parent note, do not create one; report the family instead.

### Step 4 — review a sweep in batches

For a sweep, show a batch of proposed families, parent and variants, and edit only after the user approves that batch.

Include the doubtful cases with each batch.

A single named family needs no approval: edit the clear variants and report the doubtful ones.

### Step 5 — edit the notes

In the parent, under `## <parent> variants`, keep one bulleted wikilink per variant.

In each variant, under `## <parent> parent note`, put `[[<parent>]]`.

Add only what is missing.

An existing link to the other note under another heading already counts, so do not add a second one.

Do not use wikilink aliases, and do not reformat other content.

Never rewrite a whole note from a copy held in context; insert the lines in place.

### Step 6 — outline and commit

Apply the outline-headings skill to every note touched, parent and variants alike.

Background processes commit to the vault too, so commit only the touched notes by path:

```sh
git commit --message "Link <parent> variants to their parent" -- "<parent>.md" "<variant>.md"
```

### Step 7 — report

Name each family linked, how many links were added, and any note left out as doubtful.

A family that was already fully linked is reported as unchanged.
