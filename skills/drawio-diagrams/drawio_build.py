"""Build a new draw.io file from code: pages of shapes and connectors placed by coordinates.

Shapes get explicit colors and every page a white background with the grid off, so nothing is left to the viewer's theme.
See SKILL.md for an example and how to lay a page out.
"""

import base64
import hashlib
import mimetypes
import os
import re
from xml.sax.saxutils import quoteattr

FONT = "fontFamily=Helvetica;fontColor=#000000;"
SHAPES = {
    "system": "rounded=0;",
    "process": "shape=process;size=0.06;spacingLeft=14;spacingRight=14;",
    "file": "shape=document;boundedLbl=1;size=0.16;",
    "store": "shape=cylinder3;boundedLbl=1;size=10;spacingLeft=6;spacingRight=6;",
    "person": "rounded=1;arcSize=50;",
    "decision": "rhombus;",
}
SIDES = {"left": (0, None), "right": (1, None), "top": (None, 0), "bottom": (None, 1)}
HASH = re.compile(r' buildHash="(\w*)"')


def _digest(xml: str) -> str:
    return hashlib.sha256(HASH.sub("", xml).encode()).hexdigest()[:16]


class Page:
    def __init__(self, name: str, width: int, height: int):
        self.name, self.width, self.height = name, width, height
        self._cells: list = []
        self._kinds: dict = {}
        self._boxes: dict = {}
        self._label_heights: dict = {}

    def _vertex(self, cid, value, x, y, w, h, style, kind):
        if str(cid) in ("0", "1"):
            raise ValueError("draw.io keeps the ids 0 and 1 for itself; use another")
        if cid in self._kinds:
            raise ValueError(f"duplicate id {cid!r} on page {self.name!r}")
        self._kinds[cid], self._boxes[cid] = kind, (x, y, w, h)
        self._cells.append((cid, value, style))

    def _vertex_xml(self, cid, value, style):
        x, y, w, h = self._boxes[cid]
        panel = self._panel_around(cid)
        if panel:
            x, y = x - self._boxes[panel][0], y - self._boxes[panel][1]
        return (
            f'<mxCell id={quoteattr(cid)} value={quoteattr(value)} style={quoteattr(style)} vertex="1" '
            f'parent={quoteattr(panel or "1")}><mxGeometry x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'as="geometry"/></mxCell>'
        )

    def _panel_around(self, cid):
        """The smallest panel that holds a shape, so that dragging the panel in draw.io brings the shape along."""
        x, y, w, h = self._boxes[cid]
        around = []
        for other, (px, py, pw, ph) in self._boxes.items():
            if other == cid:
                break  # only panels added before the shape, which are behind it
            if self._kinds[other] == "panel" and x >= px and y >= py and x + w <= px + pw and y + h <= py + ph:
                around.append((pw * ph, other))
        return min(around)[1] if around else None

    def box(self, cid, title, detail, x, y, w, h, kind="system", fill="#FFFFFF", line="#666666", line_width=1):
        """A shape with a bold title and smaller detail lines. Both are HTML: break lines with <br>, escape & and <."""
        value = (f"<b>{title}</b>" if title else "") + (
            f'<br><font style="font-size:12px">{detail}</font>' if detail else ""
        )
        style = (
            f"{SHAPES[kind]}whiteSpace=wrap;html=1;{FONT}fontSize=13;"
            f"fillColor={fill};strokeColor={line};strokeWidth={line_width};"
        )
        self._vertex(cid, value, x, y, w, h, style, kind)

    def icon(self, cid, label, x, y, image, size=60):
        """A picture with its label below; x and y are its top left corner. `image` is a built-in path that
        `script icons <word>` prints, such as "img/lib/azure2/security/Key_Vaults.svg", or an image file to embed."""
        if os.path.isfile(image):
            kind = mimetypes.guess_type(image)[0] or "image/png"
            with open(image, "rb") as file:  # draw.io leaves out ";base64", because ";" ends a style entry
                image = f"data:{kind},{base64.b64encode(file.read()).decode()}"
        style = (
            f"image;aspect=fixed;html=1;align=center;verticalLabelPosition=bottom;verticalAlign=top;"
            f"labelBackgroundColor=none;fillColor=none;strokeColor=none;{FONT}fontSize=13;image={image};"
        )
        self._vertex(cid, label, x, y, size, size, style, "icon")
        self._label_heights[cid] = 4 + 16 * (1 + len(re.findall(r"<br\s*/?>", label))) if label else 0

    def panel(self, cid, html, x, y, w, h, fill="#F5F5F5", line="#BBBBBB", size=14, dashed=False):
        """A region that holds other shapes, or a block of text with a border: its text starts at the top left. Add it
        before the shapes inside it; they become its contents and move with it in draw.io."""
        style = (
            f"rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;{FONT}"
            f"fontSize={size};fillColor={fill};strokeColor={line};container=1;collapsible=0;recursiveResize=0;"
            + ("dashed=1;strokeWidth=1.5;" if dashed else "")
        )
        self._vertex(cid, html, x, y, w, h, style, "panel")

    def title_block(self, lines, x=30, y=20, width=400):
        """Stacked rows for the title, the subtitle, and the status, date and author."""
        for n, line in enumerate(lines):
            style = (
                f"rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=middle;spacingLeft=6;{FONT}fontSize=13;"
                f"fillColor=#FFFFFF;strokeColor=#000000;"
            )
            self._vertex(f"title-{n}", line, x, y + 24 * n, width, 24, style, "text")

    def text(self, cid, html, x, y, w, h, size=13):
        style = (
            f"text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fillColor=none;strokeColor=none;{FONT}"
            f"fontSize={size};"
        )
        self._vertex(cid, html, x, y, w, h, style, "text")

    def key(self, x, y, entries, width=200, columns=1):
        """A legend of (label, options) entries: box() options for a shape, such as dict(kind="file"), or edge() options
        with line=True for an arrow, such as dict(line=True, color="#0078D4", dashed=True)."""
        for n, (label, options) in enumerate(entries):
            left, top = x + (n % columns) * width, y + (n // columns) * 34
            cid, options = f"key-{len(self._cells)}", dict(options)
            if options.pop("line", False):
                self._cells.append(
                    f'<mxCell id={quoteattr(cid)} style={quoteattr(_line_style(**options))} edge="1" parent="1">'
                    f'<mxGeometry relative="1" as="geometry"><mxPoint x="{left:g}" y="{top + 13:g}" as="sourcePoint"/>'
                    f'<mxPoint x="{left + 40:g}" y="{top + 13:g}" as="targetPoint"/></mxGeometry></mxCell>'
                )
            else:
                self.box(cid, "", "", left, top, 40, 26, **options)
            self.text(f"{cid}-text", label, left + 48, top - 1, width - 52, 22)

    def edge(
        self, source, target, label="", leave=("right", 0.5), enter=("left", 0.5), via=(), label_on=None, label_at=0.5,
        color="#333333", dashed=False, width=1.5, arrow="block",
    ):  # fmt: skip
        """An arrow from a side of `source` to a side of `target`, each side with its position along it (0 to 1).

        `via` lists the (x, y) corners of a bent line. The label goes on the middle of the longest horizontal stretch,
        above the line, or beside the line when every stretch is vertical. `label_on` picks another stretch by number,
        0 being the one at the source, and `label_at` slides the label along it (0 to 1), such as off a panel's border.
        An arrow at the bottom of an icon starts or ends below its label. `arrow="none"` draws a plain line.
        """
        for cid in (source, target):
            if cid not in self._kinds:
                raise ValueError(f"edge {source!r} -> {target!r}: no shape {cid!r} on page {self.name!r} yet")
        style = _line_style(color, dashed, width, arrow) + f"fontSize=12;{FONT}labelBackgroundColor=none;"
        path = self._path(source, target, leave, enter, via)
        offset, vertical = _label_spot(path, label_on, label_at)
        style += "align=left;verticalAlign=middle;spacingLeft=6;" if vertical else "align=center;verticalAlign=bottom;"
        for end, cid, (side, position) in (("exit", source, leave), ("entry", target, enter)):
            x, y = SIDES[side]
            x, y = (position if x is None else x), (position if y is None else y)
            if side == "bottom" and self._kinds[cid] == "file":
                y = _wave(position)
                style += f"{end}Perimeter=0;"
            if side == "bottom" and self._label_heights.get(cid):
                style += f"{end}Perimeter=0;{end}Dx=0;{end}Dy={self._label_heights[cid]};"
            style += f"{end}X={x:g};{end}Y={y:g};"
        points = "".join(f'<mxPoint x="{px:g}" y="{py:g}"/>' for px, py in via)
        points = f'<Array as="points">{points}</Array>' if points else ""
        self._cells.append(
            f'<mxCell id={quoteattr(f"edge-{len(self._cells)}")} value={quoteattr(label)} style={quoteattr(style)} '
            f'edge="1" parent="1" source={quoteattr(source)} target={quoteattr(target)}>'
            f'<mxGeometry x="{offset:.4g}" relative="1" as="geometry">{points}</mxGeometry></mxCell>'
        )

    def _path(self, source, target, leave, enter, via):
        """The corners draw.io's orthogonal router gives the line, worked out here to place the label on it."""
        points = []
        for cid, (side, position) in ((source, leave), (target, enter)):
            x, y, w, h = self._boxes[cid]
            fx, fy = SIDES[side]
            below = self._label_heights.get(cid, 0) if side == "bottom" else 0
            points.append((x + w * (position if fx is None else fx), y + h * (position if fy is None else fy) + below))
        (x1, y1), (x2, y2) = points
        corners = list(via)
        if not corners and abs(x1 - x2) > 1 and abs(y1 - y2) > 1:
            out_flat, in_flat = leave[0] in ("left", "right"), enter[0] in ("left", "right")
            if out_flat and in_flat:
                corners = [((x1 + x2) / 2, y1), ((x1 + x2) / 2, y2)]
            elif not out_flat and not in_flat:
                corners = [(x1, (y1 + y2) / 2), (x2, (y1 + y2) / 2)]
            else:
                corners = [(x2, y1) if out_flat else (x1, y2)]
        return [(x1, y1), *corners, (x2, y2)]

    def _xml(self, number):
        cells = "".join(c if isinstance(c, str) else self._vertex_xml(*c) for c in self._cells)
        return (
            f'<diagram id="page-{number}" name={quoteattr(self.name)}><mxGraphModel grid="0" gridSize="10" guides="1" '
            f'page="1" pageScale="1" pageWidth="{self.width}" pageHeight="{self.height}" background="#ffffff">'
            f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{cells}</root></mxGraphModel></diagram>'
        )


def _line_style(color="#333333", dashed=False, width=1.5, arrow="block"):
    return (
        f"edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow={arrow};endFill=1;strokeColor={color};"
        f"strokeWidth={width};" + ("dashed=1;" if dashed else "")
    )


def _label_spot(path, label_on, label_at):
    """Where the label goes: its place along the line from -1 to 1, and whether the line is vertical there."""
    stretches = []
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        stretches.append((abs(x2 - x1) + abs(y2 - y1), abs(y2 - y1) > abs(x2 - x1)))
    if label_on is None:
        label_on = max(range(len(stretches)), key=lambda n: (not stretches[n][1], stretches[n][0]))
    total = sum(length for length, _ in stretches) or 1
    middle = sum(length for length, _ in stretches[:label_on]) + stretches[label_on][0] * label_at
    return 2 * middle / total - 1, stretches[label_on][1]


def _wave(t: float) -> float:
    """Height, as a fraction, of a "file" shape's wavy bottom edge at `t` across. A line that aims at the bounding
    box stops short of the wave."""
    size, s = 0.16, 2 * (1 - t) if t >= 0.5 else 2 * (0.5 - t)
    control = 1 - 1.4 * size if t >= 0.5 else 1 + 0.4 * size
    return round((1 - 2 * s * (1 - s)) * (1 - size / 2) + 2 * s * (1 - s) * control, 4)


class Diagram:
    def __init__(self):
        self.pages: list = []

    def page(self, name: str, width: int, height: int) -> Page:
        self.pages.append(Page(name, width, height))
        return self.pages[-1]

    def save(self, path: str, overwrite: bool = False) -> None:
        """Write the file. A file someone has changed since the last save is left alone and raises FileExistsError."""
        if os.path.exists(path) and not overwrite:
            with open(path, encoding="utf-8") as file:
                old = file.read()
            stamp = HASH.search(old)
            if not stamp or stamp.group(1) != _digest(old):
                raise FileExistsError(f"{path} was changed outside this build; edit it in place or save elsewhere")
        body = "".join(page._xml(number) for number, page in enumerate(self.pages, start=1))
        xml = f'<mxfile host="app.diagrams.net">{body}</mxfile>'
        with open(path, "w", encoding="utf-8") as file:
            file.write(xml.replace("<mxfile", f'<mxfile buildHash="{_digest(xml)}"', 1))
