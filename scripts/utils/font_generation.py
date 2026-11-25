#!/usr/bin/env python3
# Copyright (c) 2026 Dawid Kurek <hello@dawikur.dev>

import os
import textwrap
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from PIL import Image, ImageDraw  # pylint: disable=import-error

from data import fonts
from scripts.utils.args_parse import Folders
from scripts.utils.burn_in import generate_burn_in
from scripts.utils.mc_document import McDocument, McScope
from scripts.utils.xml_document import XmlDocument

FONT_STYLES = {
    "mip": {
        "normal": fonts.STYLE_3,
        "normal_thin": fonts.STYLE_3_THIN,
        "small": fonts.STYLE_2,
        "tiny": fonts.STYLE_1,
    },
    "amoled": {
        "normal": fonts.STYLE_4,
        "normal_thin": fonts.STYLE_4_THIN,
        "small": fonts.STYLE_3,
        "tiny": fonts.STYLE_2_BOLD,
    },
}


class Atlas:
    img: Image.Image
    draw: ImageDraw.ImageDraw

    pos_x: int
    pos_y: int

    def __init__(self, width: int, height: int):
        self.img = Image.new("1", (width, height), 0)
        self.draw = ImageDraw.Draw(self.img)

        self.pos_x = 0
        self.pos_y = 0

    def add(
        self,
        glyph: fonts.Glyph,
        style: fonts.Style,
        dx: int = 0,
        dy: int = 0,
    ) -> None:
        for y in range(0, glyph.height):
            for x in range(0, glyph.width):
                if glyph.pixel(glyph.xoffset + x, glyph.yoffset + y):
                    pos_x = self.pos_x + x * style.size
                    pos_y = self.pos_y + y * style.size

                    self.draw.rectangle(
                        [
                            dx + pos_x,
                            dy + pos_y,
                            dx + pos_x + style.weight - 1,
                            dy + pos_y + style.weight - 1,
                        ],
                        fill=1,
                    )

    def advance(self, dx: int) -> None:
        self.pos_x += dx


@dataclass
class Glyph:
    id: int
    x: int
    y: int
    width: int
    height: int
    xoffset: int
    yoffset: int
    xadvance: int

    def __str__(self) -> str:
        return (
            f"char id={self.id} "
            f"x={self.x} y={self.y} "
            f"width={self.width} height={self.height} "
            f"xoffset={self.xoffset} yoffset={self.yoffset} "
            f"xadvance={self.xadvance} page=0 chnl=0"
        )


class Fnt:
    name: str
    atlas_w: int
    atlas_h: int
    line_h: int

    glyphs: list[Glyph]

    def __init__(self, name: str, atlas_w: int, atlas_h: int, line_h: int) -> None:
        self.name = name
        self.atlas_w = atlas_w
        self.atlas_h = atlas_h
        self.line_h = line_h

        self.glyphs = []

    def __str__(self) -> str:
        return textwrap.dedent(f"""\
            info face="{self.name}" size={self.line_h}
            common lineHeight={self.line_h} base={self.line_h} \
            scaleW={self.atlas_w} scaleH={self.atlas_h} pages=1
            page id=0 file="{self.name}.png"
            chars count={len(self.glyphs)}
        """) + "\n".join(str(glyph) for glyph in self.glyphs)

    def add(  # pylint: disable=too-many-arguments, too-many-positional-arguments
        self,
        name: str,
        atlas_x: int,
        atlas_y: int,
        width: int,
        height: int,
        xoffset: int,
        yoffset: int,
        xadvance: int,
    ) -> None:
        self.glyphs.append(
            Glyph(
                id=ord(name[0]),
                x=atlas_x,
                y=atlas_y,
                width=width if (width and height) else 0,
                height=height if (width and height) else 0,
                xoffset=xoffset if (width and height) else 0,
                yoffset=yoffset if (width and height) else 0,
                xadvance=xadvance,
            )
        )


def get_required_glyphs(folders: Folders) -> str:
    unique_glyphs = {glyph.name for glyph in fonts.TYPEFACE_DOT.glyphs}
    all_unique_chars: set[str] = set()
    all_unique_chars.update(" ")  # whitespace
    all_unique_chars.update("0123456789")  # numbers
    all_unique_chars.update("-CF")  # temperature
    all_unique_chars.update(".kMGTPEZY")  # value suffixes
    all_unique_chars.update(":%?!")  # extra

    for dirpath, _, filenames in os.walk(  # pylint:disable=too-many-nested-blocks
        folders.resources()
    ):
        for filename in filenames:
            if filename == "strings.xml":
                try:
                    unique_chars: set[str] = set()

                    file_path = os.path.join(dirpath, filename)
                    tree = ET.parse(file_path)
                    root = tree.getroot()

                    for elem in root.iter("string"):
                        elem_id = elem.attrib.get("id", "")
                        if elem_id and elem.text:
                            unique_chars.update(elem.text)
                            all_unique_chars.update(elem.text)

                    diff = unique_chars - unique_glyphs
                    if diff:
                        print(
                            f"WARNING: Missing glyphs for '{dirpath}': {sorted(list(diff))}"
                        )

                except ET.ParseError as e:
                    print(f"XML parse error in {file_path}: {e}")
                except Exception as e:  # pylint: disable=broad-exception-caught
                    print(f"Error reading {file_path}: {e}")

    return str(all_unique_chars)


def parse_typeface_and_style(  # pylint:disable=too-many-locals, too-many-branches, too-many-statements
    typefaces: fonts.Typeface | list[fonts.Typeface],
    styles: fonts.Style | list[fonts.Style],
    name: str | None = None,
    required_glyphs: str | None = None,
) -> tuple[str, Image.Image, str, dict[str, str]]:
    if not isinstance(typefaces, list):
        typefaces = [typefaces]
    if not isinstance(styles, list):
        styles = [styles]

    assert len(typefaces) == len(styles)

    if name is None:
        if 1 == len(typefaces):
            name = (
                name
                or f"{typefaces[0].name} {styles[0].name}".replace(" ", "_").lower()
            )
        else:
            assert False, "Name is required if there isn't exactly one typeface"

    if not typefaces:
        fnt = Fnt(name=name.lower(), atlas_w=0, atlas_h=0, line_h=0)
        atlas = Atlas(width=0, height=0)
        return fnt.name, atlas.img, str(fnt), {}

    glyph_lists = [sorted(tf.glyphs, key=lambda g: g.name) for tf in typefaces]

    glyph_count = len(glyph_lists[0])
    for gl in glyph_lists:
        assert len(gl) == glyph_count

    atlas_w = 0
    atlas_h = 0
    line_h = 0

    # ---- first pass: atlas metrics ----
    for idx in range(glyph_count):
        glyph_names = {glyph_lists[i][idx].name[0] for i in range(len(glyph_lists))}
        assert len(glyph_names) == 1

        glyph_name = list(glyph_names)[0]

        if required_glyphs is None or glyph_name in required_glyphs:
            widths = []
            heights = []
            yadvances = []

            for glyphs, style in zip(glyph_lists, styles):
                glyph = glyphs[idx]

                widths.append(glyph.width * style.size)
                heights.append(glyph.height * style.size)
                yadvances.append(glyph.yadvance * style.size)

            atlas_w += max(widths)
            atlas_h = max(atlas_h, *heights)
            line_h = max(line_h, *yadvances)

    fnt = Fnt(
        name=name.lower(),
        atlas_w=atlas_w,
        atlas_h=atlas_h,
        line_h=line_h,
    )

    atlas = Atlas(width=fnt.atlas_w, height=fnt.atlas_h)
    names_comments = {}

    # ---- second pass: glyph placement ----
    for idx in range(glyph_count):
        glyphs_at_idx = [gl[idx] for gl in glyph_lists]
        glyph_name = glyphs_at_idx[0].name[0]
        glyph_comment = glyphs_at_idx[0].name[1:]

        if glyph_name == "#" and glyph_comment != "":
            glyph_name = chr(ord(" ") + idx)

        if required_glyphs is None or glyph_name in required_glyphs:
            widths = []
            heights = []
            xoffsets = []
            yoffsets = []
            xadvances = []

            for glyph, style in zip(glyphs_at_idx, styles):
                widths.append(glyph.width * style.size)
                heights.append(glyph.height * style.size)
                xoffsets.append(glyph.xoffset * style.size)
                yoffsets.append(glyph.yoffset * style.size)
                xadvances.append(glyph.xadvance * style.size + 1)

            max_width = max(widths)
            max_height = max(heights)

            fnt.add(
                name=glyph_name,
                atlas_x=atlas.pos_x,
                atlas_y=atlas.pos_y,
                width=max_width,
                height=max_height,
                xoffset=min(xoffsets),
                yoffset=min(yoffsets),
                xadvance=max(xadvances),
            )

            # Draw all glyphs centered on top of each other
            for glyph, style, w, h in zip(glyphs_at_idx, styles, widths, heights):
                dx = int((max_width - w) / 2)
                dy = int((max_height - h) / 2)
                atlas.add(glyph, style, dx, dy)

            atlas.advance(max_width)

            names_comments[glyph_name] = glyph_comment

    return fnt.name, atlas.img, str(fnt), names_comments


def _generate_font_profile(  # pylint: disable=too-many-locals
    folders: Folders, required_glyphs: str, profile: str
) -> None:
    fonts_xml = XmlDocument.resource("fonts")
    fonts_mc = McDocument.create()

    def parse_font(
        typeface: fonts.Typeface,
        role: str,
        name: str,
        required_glyphs: str | None = None,
    ) -> tuple[str, Image.Image, str, dict[str, str]]:
        return parse_typeface_and_style(
            typeface, FONT_STYLES[profile][role], name, required_glyphs
        )

    def __store_font(
        font_name: str,
        atlas: Image.Image,
        fnt: str,
        resource_folder: str | None = None,
        definitions: XmlDocument | None = None,
    ) -> None:
        resource_folder = resource_folder or f"fonts/{profile}/generated"
        definitions = definitions or fonts_xml
        font_png = folders.resources(resource_folder, f"{font_name}.png")
        atlas.save(font_png)

        font_fnt = folders.resources(resource_folder, f"{font_name}.fnt")
        font_fnt.write_text(fnt)

        font_name = font_name.upper()

        definitions.subelement(
            definitions.root,
            "font",
            id=font_name,
            filename=font_fnt.name,
            antialias="false",
        )

    # #########################################################################
    # Header

    fonts_mc.line("import Toybox.Application;")
    fonts_mc.line("import Toybox.Lang;")
    fonts_mc.line("import Toybox.WatchUi;")

    with McScope(fonts_mc, "module Fonts {") as _module:
        # #########################################################################
        # Digits

        for digits_meta_data in [
            (
                fonts.TYPEFACE_DIGITS_LARGE,
                "normal",
                "digits_large",
                ":0123456789",
            ),
            (
                fonts.TYPEFACE_DIGITS_LARGE,
                "normal_thin",
                "digits_large_thin",
                ":8",
            ),
            (
                fonts.TYPEFACE_DIGITS_NORMAL,
                "normal",
                "digits_normal",
                ":0123456789",
            ),
            (
                fonts.TYPEFACE_DIGITS_NORMAL,
                "normal_thin",
                "digits_normal_thin",
                ":8",
            ),
            (
                fonts.TYPEFACE_DIGITS_SMALL,
                "normal",
                "digits_small",
                ":0123456789",
            ),
            (
                fonts.TYPEFACE_DIGITS_SMALL,
                "normal_thin",
                "digits_small_thin",
                ":8",
            ),
        ]:
            name, atlas, fnt, names_comments = parse_font(*digits_meta_data)
            __store_font(name, atlas, fnt)

        # #########################################################################
        # Dots

        for dot_meta_data in [
            (fonts.TYPEFACE_DOT, "normal", "dot_normal"),
            (fonts.TYPEFACE_DOT, "normal_thin", "dot_normal_thin"),
            (fonts.TYPEFACE_DOT, "small", "dot_small"),
            (fonts.TYPEFACE_DOT, "tiny", "dot_tiny"),
        ]:
            name, atlas, fnt, names_comments = parse_font(
                *dot_meta_data, required_glyphs=required_glyphs
            )
            __store_font(name, atlas, fnt)

        # #########################################################################
        # Icons

        fonts_mc.line()
        fonts_mc.line("// Icons")
        fonts_mc.line()
        for icon_meta_data in [
            (fonts.TYPEFACE_ICONS, "small", "icons"),
        ]:
            name, atlas, fnt, names_comments = parse_font(*icon_meta_data)
            for memory in ("low", "medium", "high"):
                icon_xml = XmlDocument.resource("fonts")
                resource_folder = f"memory/{memory}/generated/fonts/{profile}"
                if memory == "low":
                    _, icon_atlas, icon_fnt, _ = parse_font(
                        fonts.TYPEFACE_ICONS_GENERAL, "small", "icons"
                    )
                else:
                    icon_atlas, icon_fnt = atlas, fnt
                __store_font(name, icon_atlas, icon_fnt, resource_folder, icon_xml)
                folders.resources(resource_folder, "fonts.xml").write_text(
                    icon_xml.render()
                )

            fonts_mc.line()
            fonts_mc.line('const ICON_NONE = "";')
            fonts_mc.line()

            for elem_id, comment in names_comments.items():
                name = "_".join(comment.replace("-", "_").split()).upper()

                if elem_id in ('"', "\\"):
                    elem_id = f"\\{elem_id}"

                if comment in fonts.EXTRA_NAMES:
                    fonts_mc.line("(:memory_not_low)")
                fonts_mc.line(f'const ICON_{name} = "{elem_id}";')

        # #########################################################################
        # Styles

        fonts_mc.line()
        fonts_mc.line("// Styles")
        fonts_mc.line()
        for role in ("normal", "small", "tiny"):
            for spacing_profile, styles in FONT_STYLES.items():
                fonts_mc.line(f"(:display_{spacing_profile})")
                fonts_mc.line(f"const SPACING_{role.upper()} = {styles[role].size};")

    # #########################################################################
    # Write

    if profile == "mip":
        folders.source("generated", "fonts.mc").write_text(fonts_mc.render())
    folders.resources(f"fonts/{profile}/generated", "fonts.xml").write_text(
        fonts_xml.render()
    )


def generate_fonts(folders: Folders, required_glyphs: str) -> None:
    for profile in ("mip", "amoled"):
        _generate_font_profile(folders, required_glyphs, profile)
        for suffix in ("png", "fnt"):
            folders.resources(f"fonts/{profile}/generated", f"icons.{suffix}").unlink(
                missing_ok=True
            )

    display_mc = McDocument.create()
    display_mc.line("import Toybox.Lang;")
    with McScope(display_mc, "module Display {"):
        for profile in FONT_STYLES:
            display_mc.line(f"(:display_{profile})")
            is_amoled = "true" if profile == "amoled" else "false"
            display_mc.line(f"const IS_AMOLED as Lang.Boolean = {is_amoled};")
    folders.source("generated", "display.mc").write_text(display_mc.render())

    generate_burn_in(
        folders.resources("fonts/amoled/generated"),
        folders.source("generated", "burn_in.mc"),
        FONT_STYLES["amoled"]["tiny"].size // 2,
        icons_folder=folders.resources("memory/high/generated/fonts/amoled"),
    )

    # Retire only the old font outputs; other shared resources stay in place.
    old_fonts = folders.resources("base/generated")
    for suffix in ("png", "fnt"):
        (old_fonts / f"icons.{suffix}").unlink(missing_ok=True)
    for output in folders.resources("fonts/mip/generated").iterdir():
        (old_fonts / output.name).unlink(missing_ok=True)
