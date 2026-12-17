# When a diagram looks different on another machine

draw.io fills in any color a cell leaves out from the viewer's theme, and recent versions store theme-dependent colors
in the file. So a page that looked right on one machine can show dark fills, boxes behind labels, or grid lines on
another.

In its dark mode, draw.io also recolors a page whose colors are all set: light fills turn dark and black text turns
white. That is the viewer's own choice and stays readable. `render --theme dark` shows it.

`validate --style` names each cell at risk. The causes it looks for:

- `light-dark(...)` or `var(--ge-dark-color, ...)`, in the style or inside the HTML label
- inline `background-color:` in an HTML label, which shows as a box behind the text
- `imageBackground=default` on an image or icon
- an arrow with text, or its label, with no `labelBackgroundColor=none`
- a text cell with no `fontColor`, or a shape with neither a `fillColor` nor a `strokeColor`
- the grid left on, which a dark theme draws in black over the page

`normalize-light <in> <out>` fixes all of these except a shape's missing fill or line color, which `set-cells` sets. It
also makes the page background white. Render before and after, because a label box someone chose on purpose goes too.

If the person still sees the problem once `validate --style` is clean, ask for a screenshot and look at the cell it
shows. It may be a setting in their own draw.io, such as the grid (**View > Grid**).
