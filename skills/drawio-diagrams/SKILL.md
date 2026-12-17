---
name: drawio-diagrams
description: "Create, read, edit and fix draw.io diagrams (.drawio), and read or convert Visio files (.vsdx). Use to draw a new architecture, data flow or process diagram in draw.io, to explain or compare what an existing diagram shows, to change one without disturbing its layout, or when a diagram shows grid lines, dark fills or boxed labels on someone's machine."
---

# draw.io diagrams

Work in a loop: **render** the page, **look** at the image, fix what you see, render again. The XML can be valid while a
label sits on a line or an arrow runs through a box, and only the image shows it.

`python3 <this skill's folder>/script --help` lists the commands used below, and each has its own `--help`. `render`,
`icons` and `convert-visio` need the draw.io desktop app. On a Mac it is
`/Applications/draw.io.app/Contents/MacOS/draw.io`; set `DRAWIO_APP` if it is somewhere else. When you run the app
yourself, trust the output file, not its exit code or its log lines.

## Read a diagram

`render <file> <temporary folder>` for the picture, and `outline <file>` for the exact text and what connects to what. Use both:
the picture shows grouping and emphasis, and the outline catches small text and arrows that aren't attached to anything.
For a Visio file, run `convert-visio` first (below).

A file that fails to open with "Resource deadlock avoided" is a OneDrive or iCloud placeholder. Copy it with Finder
(`osascript`, `duplicate`), which downloads it.

## Draw a new diagram

1. **Settle the content.** One page answers one question; a second question is a second page. Check each name, time and
   path against its source. If the person has related diagrams, render one and keep its title block, icons, key, and
   what its colors and arrows mean. Otherwise an arrow points the way data moves, or from caller to service when the
   page is about requests.
2. **Plan a grid.** Give the main flow one straight row, left to right. Put inputs in a row above the step that uses
   them and side outputs in a row below. Equal box sizes, and about 120 px between columns, which fits a label of two or
   three words a line.
3. **Build it with `drawio_build.py`**, in a script kept in a temporary folder, with positions computed from the grid so
   a change moves everything together. Box kinds are `system`, `process`, `file`, `store`, `person` and `decision`.
   `icon` draws a product's icon, with a path from `script icons azure2 vault`. `title_block` and `key` draw those, and
   `edge` takes a color and `dashed`. The methods' docstrings cover the rest:

   ```python
   import sys
   sys.path.insert(0, "<this skill's folder>")
   from drawio_build import Diagram

   W, H, GAP = 200, 110, 120
   col = lambda n: 60 + n * (W + GAP)

   d = Diagram()
   p = d.page("Data flow", 1020, 480)
   p.text("title", '<b style="font-size:22px">Orders to the warehouse</b>', 30, 20, 700, 40)
   p.panel("band", "<b>Every hour</b>", 30, 80, 960, 370, fill="#EAF3FC")
   p.box("vault", "Key Vault", "API credential", col(1), 120, W, 80)
   p.box("shop", "Web shop", "order system", col(0), 280, W, H)
   p.box("sync", "OrderSync", "hourly at :05", col(1), 280, W, H, kind="process", line="#00A82D", line_width=2)
   p.box("csv", "Orders file", "orders.csv", col(2), 280, W, H, kind="file")
   p.edge("shop", "sync", "REST API")
   p.edge("sync", "csv", "writes")
   p.edge("vault", "sync", "signs in with", leave=("bottom", .5), enter=("top", .5))
   d.save("orders.drawio")
   ```

4. **Run the loop** until a render shows nothing to fix: every label clear of lines, edges and panel borders, all text
   inside its shape, no line through a box or across another line that a move would avoid, no large empty area.
5. Run `validate --style`. It finds broken references, risky colors, hidden text and overlapping shapes, never a badly
   placed label or tight text, so it adds to the look and can't replace it.
6. **Open the image or the file on the person's screen** and say in a sentence what it shows. A path in a reply is easy
   to miss.

Where several arrows enter one side, spread them along it, such as `enter=("top", .2)` and `("top", .8)`. Turn the outer
ones closer to the target than the inner ones, with `via`, and they never cross.

For a large graph where exact placement doesn't matter, give every box a size and no position, and let the app place
them: `draw.io -x -f xml -u --layout horizontalFlow -o out.drawio in.drawio`. The result is correct but plain, and runs
wide. Give each arrow `verticalAlign=bottom;` in its style, or its label sits on the line. The same command turns a
Mermaid `.mmd` file into an editable diagram.

## Change an existing diagram

A person's layout is theirs: change what they asked about and leave the rest. Ask them to close the file in draw.io
before you write to it and to reopen it after, because saving the old window would undo your change.

Every command below reads one file and writes another. Write to a new file until the change is proven, or keep the
original with `--in-place --backup`, since `diff` needs a before and an after.

`outline` gives the ids, and `list-cells --page N --json` the positions. Then:

- **Reword, restyle, resize, reattach:** `set-cells`. Pass `--page`, because ids can repeat across pages. Use
  `--replace-text` for a label, because `--set-value` drops its formatting.
- **Add a step:** `make-room` shifts everything past a line and stretches the regions around it; `--within` keeps the
  shift inside one region, so an unrelated flow below it stays put. Then `copy-cell` a neighbor, which keeps its look,
  and reword it. A copied arrow brings its label, and keeps its old ends and attachment points: delete or reword the
  label, set `--source` and `--target`, and change or remove the `exitX`/`exitY` and `entryX`/`entryY` style keys.
- **Remove a step:** `delete-cells`, which also takes the arrows attached to it, then `make-room` with a negative `--by`.
  To shrink a region whose end is now empty, name it with `--within`.
- **Add a version of a page:** `copy-page`, then update the copy's title and date.
- **Move a label off its line:** set `y=0` with `--set-geom` on the label's own cell, or on the arrow when it holds the
  text itself. For a horizontal line, add `verticalAlign=bottom` and `--label-offset 0 -4`. For a vertical one, add
  `align=left` and `--label-offset 8 0`.

For anything else, edit the XML, after `convert-storage --storage uncompressed` if the pages are compressed.

Then prove it: `diff <before> <after>` lists every difference, which should be only what was asked for, and a render
shows that the new text fits. Use `diff --page 1 2` on one file to compare a page with its copy. Tell the person about
anything else the change makes untrue, such as a color whose meaning no longer fits, and about mistakes you noticed and
left alone.

If you built the file, rerun your script only while the file is as you left it. `save` refuses when someone has changed
it since; from then on, edit it in place.

## Convert a Visio file

`convert-visio in.vsdx out.drawio` converts every page, repairs the faults draw.io's importer is known for (fonts,
margins, label positions, repeated icons, stacking order), and compares the text and arrow attachments with the Visio file. Fix every
`MISMATCH` line by hand. Text reported "behind" a shape may be hidden in Visio too, so check it.

Then look at each page for what it can't repair, such as text that wraps differently or a garbled icon. For an icon, copy
a good one from elsewhere in the file, or put a built-in one in its place: `set-cells --set-style shape=image
--set-style image=<path>` with a path from `icons`. A render of the `.vsdx` goes through the same importer, so it can't show you a conversion fault. Only a PDF
or image exported from Visio can; ask for one when the exact look matters.

Keep the original's own flaws, such as an arrow through a caption or a misspelled name, and list them for the person.

That gives the same diagram in an editable form. When the person wants a better or current one, treat the Visio file as
a source and draw a new diagram. Carry over every shape, label and arrow or say why one is left out, and report an arrow
with no label or a box nothing leaves as a question, since it may be a mistake in the original.

## When it looks wrong on someone's machine

Grid lines, dark fills or boxes behind labels: read [references/theme-drift.md](references/theme-drift.md).
