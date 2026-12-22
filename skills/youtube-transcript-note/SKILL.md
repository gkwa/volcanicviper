---
name: youtube-transcript-note
description: Create a structured Obsidian vault note from a YouTube video transcript — fetches captions with timestamps, cleans the text, divides into sections, adds per-section video links and a hero image from the video for each section, takes the thumbnail URL directly, and commits. Use when the user shares a YouTube URL and wants a full transcript note in the vault.
---

## YouTube Transcript Note Workflow

Given a YouTube URL, run the following steps in order.
Carry outputs forward — do not prompt the user between steps unless a step fails.

### Step 1: Fetch the timestamped transcript

Run `benevolentbadger` with SRT format to get captions with timestamps:

```
uv run --no-active --project /Users/mtm/pdev/taylormonacelli/benevolentbadger benevolentbadger --format srt "<youtube_url>"
```

Save the full SRT output — you will need the timestamps in step 3.

Also run with plain text to get the raw transcript for cleaning:

```
uv run --no-active --project /Users/mtm/pdev/taylormonacelli/benevolentbadger benevolentbadger "<youtube_url>"
```

### Step 2: Clean the transcript

This is a transcription task, NOT a summarization task.
Every piece of spoken content must appear in the output — do not skip, condense, or summarize any portion of the transcript.
If the transcript is long, output all of it.

Apply these rules to the plain-text transcript:

- Correct all spelling errors
- Fix grammatical mistakes (subject-verb agreement, tense consistency, etc.)
- Add proper punctuation (periods, commas, apostrophes, contractions)
- Capitalize proper nouns and sentence beginnings
- Place each complete sentence on its own line
- Separate each sentence with a blank line
- Combine fragmented phrases into complete, coherent sentences
- Remove filler words (um, uh, like, you know, so, kinda, gonna, wanna — replace contractions like "gonna" with "going to")
- Remove false starts and repeated words
- Remove narrator labels like `[Narrator]`, stage directions like `(laughing)`, and any trailing URLs

### Step 3: Divide into sections

Read the cleaned transcript and identify 4–7 natural topic breaks.

Every sentence from the cleaned transcript must appear under exactly one section — nothing may be dropped or omitted.

For each section:
- Write a `##` heading that names the topic (title case, concise)
- Place ALL cleaned sentences for that topic under the heading

Using the SRT output from step 1, find the `start` time (in seconds) for the first caption that falls under each section.
Add the video timestamp URL as a bare link on the line immediately after the `##` heading:

```
## Section name

https://youtu.be/<VIDEO_ID>?t=<seconds>s

First sentence of section.
```

### Step 4: Take the thumbnail URL directly

YouTube already hosts the thumbnail at a stable URL, so do not run the `social-to-imgur` skill here.

Build the URL from the video id: `https://i.ytimg.com/vi/<VIDEO_ID>/maxresdefault.jpg`

The Imgur round trip adds nothing for YouTube and runs into the egress-IP 429. Instagram and other platforms with expiring CDN URLs still need the upload.

### Step 5: Grab a hero image for each section

Every section gets its own image, taken from the video during that section.

This needs the upload that the thumbnail does not, because a video frame has no hosted URL.

Create a new directory for the video, and use the path it prints as `<video_dir>`:

```
mktemp -d
```

Download the video into it, keeping the quotes because zsh globs the brackets and parentheses:

```
uvx --from 'yt-dlp[default]' yt-dlp --js-runtimes node --no-progress --paths <video_dir> --output 'video.%(ext)s' --format 'bv*[height<=1080][ext=mp4]' '<youtube_url>'
```

Build contact sheets with one frame every 8s:

```
ffmpeg -loglevel error -i <video_dir>/video.mp4 -vf 'fps=1/8,scale=320:-1,tile=5x6' -fps_mode passthrough <tmp>/sheet%d.jpg
```

Read each sheet.

Tiles run left to right, then top to bottom, and tile number k, counting from 0 across all sheets, shows the video at about 8k+4 seconds.

For each section pick one frame between its start time and the next section's start time.

Prefer a frame that shows what the section talks about, such as food, equipment or a diagram, over one showing only the presenter, and avoid half-faded transitions and half-typed captions.

Extract each pick at full resolution:

```
ffmpeg -loglevel error -ss <seconds> -i <video_dir>/video.mp4 -frames:v 1 -q:v 2 <tmp>/section<n>.jpg
```

Read the extracted frames to confirm each one is the intended picture.

As soon as they are confirmed, delete the video, because it runs to hundreds of megabytes and temp directories are not cleared promptly:

```
rm -f <video_dir>/video.mp4 <video_dir>/video.mp4.part
```

Delete only those named files, never with a wildcard or a recursive delete, so that a wrong path cannot take other files with it.

Do this even when a later step fails.

Upload them all in one call, which prints each path with its Imgur link:

```
uv run --no-active --no-project /Users/mtm/.claude/skills/youtube-transcript-note/scripts/upload_images.py <tmp>/section1.jpg <tmp>/section2.jpg
```

In the note, each image goes under its section's timestamp link, with a few words of alt text describing the picture.

### Step 6: Derive the vault filename

Convert the video title to a vault-safe filename:

- All lowercase
- Words separated by spaces (no hyphens or underscores)
- Strip special characters (pipes, colons, slashes, etc.)

Prefix with the channel/creator name when it helps distinguish the note.
Example: `tasty kitchen cast iron skillet care and cooking.md`

### Step 7: Write the vault note

Write the note to `/Users/mtm/Documents/Obsidian Vault/<filename>.md` with this structure:

```
---
tags:
  - <relevant-tag>
pic: https://i.ytimg.com/vi/<VIDEO_ID>/maxresdefault.jpg
---

![<filename without .md>](https://i.ytimg.com/vi/<VIDEO_ID>/maxresdefault.jpg)

https://youtu.be/<VIDEO_ID>

<intro sentences — any content before the first natural section break>

## Section one

https://youtu.be/<VIDEO_ID>?t=<seconds>s

![<what the picture shows>](<imgur_link>)

<sentences>

## Section two

https://youtu.be/<VIDEO_ID>?t=<seconds>s

![<what the picture shows>](<imgur_link>)

<sentences>
```

Rules:
- No `# Title` heading — the filename is the title in Obsidian
- No table of contents — Obsidian's outline sidebar already lists the `##` sections
- Tags: use only pre-existing vault tags; do not mint new ones without user approval
- One sentence per line, blank line between sentences throughout
- No italics or bold anywhere in the file
- Link named products to their local vault page (e.g. `[[flaxseed oil]]`) if one exists, or to a Google Image Search URL otherwise

### Step 8: Commit

Stage and commit the new file:

```
git add "<filename>.md"
git commit -m "Add <short topic> note from YouTube transcript"
```

Run each git command as a separate Bash call (no chaining with &&).

### Step 9: Apply recipe cleanup (cooking/recipe content only)

Assess whether the video content is recipe or cooking-focused by examining any of the following signals:

- The video title contains words like: recipe, sauce, how to make, cooking, bake, roast, stir-fry, marinade, dipping, dumpling, noodle, soup, fry, etc.
- The channel name is associated with food or cooking
- The transcript contains ingredient measurements, quantities, or cooking technique vocabulary

If any signal indicates recipe/cooking content, invoke the `recipe-cleanup` skill, passing the path to the vault note just written:

```
/recipe-cleanup <absolute path to vault note>
```

The skill will fetch the printable recipe from the YouTube description (if one exists), add structured `### Ingredients` checklists and `### Instructions` blocks, update frontmatter with a `creator` field, and resolve ingredient wikilinks.

After the skill completes, commit the updated file:

```
git add "<filename>.md"
git commit -m "Apply recipe cleanup to <short topic> note"
```

If the content is not recipe or cooking-focused, skip this step entirely — do not invoke `recipe-cleanup`.

### Final report

After all steps complete, report:
- The vault note filename
- The i.ytimg.com thumbnail URL
- The section breakdown with their video timestamps and the frame time of each image
- Whether recipe cleanup was applied
