"""Build a review sheet solely from matched, verified PNG frames. Requires Pillow."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin

VIEWS = {"front": "正面", "left38": "人物左 38°", "right38": "人物右 38°",
         "left90": "人物左 90°", "right90": "人物右 90°", "rear": "背面"}
STAGES = [("before", "修前", "#c6d1d7"), ("after", "修后", "#77e2d3")]
GOLD, FG, BG = "#f0c27c", "#f1f5f4", "#0d1e29"


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def verify(folder, ref):
    with (folder / "manifest.json").open(encoding="utf8") as f:
        m = json.load(f)
    if m["schema"] != 1 or sha(ref) != m["sha256"]["concept"]:
        raise ValueError("Reference or manifest mismatch")
    views = [k for k in VIEWS if k != "rear" or k in m["poses"]]
    expected = {f"{s}_{mode}_{v}.png" for s, *_ in STAGES for mode in ("lit", "clay") for v in views}
    if set(m["poses"]) != set(views) or set(m["frames"]) != expected:
        raise ValueError("Incomplete or unexpected set of views")
    for name in sorted(expected):
        file = folder / name
        if sha(file) != m["frames"][name]:
            raise ValueError(f"Frame hash mismatch: {name}")
        with Image.open(file) as im:
            if im.format != "PNG" or im.size != (m["size"], m["size"]):
                raise ValueError(f"Frame size or type mismatch: {name}")
            im.verify()
    return m, views


def crop(img, coords):
    a, b, c, d = map(float, coords)
    if not (0 <= a < c <= 1 and 0 <= b < d <= 1):
        raise ValueError(f"Expected normalized left top right bottom: {coords}")
    box = tuple(round(t * s) for t, s in zip((a, b, c, d), img.size * 2))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError("Empty crop")
    return img.crop(box)


def build(args):
    m, views = verify(args.frames, args.concept)
    n = len(views) + 1
    if not 1 <= len(args.detail) <= n or any(row[1] not in views for row in args.detail):
        raise ValueError(f"Provide 1–{n} details using these view names: {', '.join(views)}")
    ref = Image.open(args.concept).convert("RGB")
    cell, gap, edge = 928, 20, 52
    span = n * (cell + gap) - gap
    sheet = Image.new("RGB", (span + 2 * edge, 4470), BG)
    draw = ImageDraw.Draw(sheet)

    def label(x, y, text, size=40, color=FG, width=cell):
        while size >= 22:
            font = ImageFont.truetype(str(args.font), size)
            if draw.textlength(text, font=font) <= width:
                draw.text((x, y), text, fill=color, font=font, anchor="lm")
                return
            size -= 2
        raise ValueError(f"Label too long: {text}")

    def place(im, x, y, w=cell, h=cell):
        tile = ImageOps.contain(im, (w, h), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x + (w - tile.width) // 2, y + (h - tile.height) // 2))

    def frame(stage, mode, view):
        with Image.open(args.frames / f"{stage}_{mode}_{view}.png") as im:
            return im.convert("RGB")

    def col(j):
        return edge + (cell + gap) * j

    draw.rectangle((edge, 44, edge + 11, 126), fill=GOLD)
    label(edge + 44, 82, args.title, 64, FG, span - 1790)
    label(edge + span - 1670, 85, "角色局部精修     /     同光正交对照     ·     左右按人物自身方向", 43, "#9bc7d0", 1670)
    for y in (159, 2236, 3687, 4340):
        draw.line((edge, y, edge + span, y), fill="#3c5969", width=3)
    label(edge, 220, "确认稿局部" if args.focus else "确认稿", color=GOLD)
    place(crop(ref, args.focus) if args.focus else ref, edge, 270)
    label(edge, 1244, "完整确认稿" if args.focus else "对照条件", color=GOLD)
    if args.focus:
        place(ref, edge, 1294, cell, 540)
    cfg = m["studio"]
    meta = m["sha256"]
    lines = [f"修前    {meta['before'][:12]}       修后    {meta['after'][:12]}",
             f"视宽    {cfg['span'] * cfg['unit_m'] * 1000:.2f} mm       曝光    {cfg['exposure']:+.2f}",
             f"同组灯光    {len(cfg['lights'])} 盏      /      {cfg['view']}",
             f"Blender   {m['blender']}     ·     Cycles   {m['size']} px"]
    for i, line in enumerate(lines):
        label(edge, (1896 if args.focus else 1410) + 82 * i, line, 36, "#b4c8d0")
    for i, view in enumerate(views, 1):
        for j, (stage, caption, color) in enumerate(STAGES):
            y = 270 + j * 1024
            label(col(i), y - 50, caption + "     /     " + VIEWS[view], color=color)
            place(frame(stage, "lit", view), col(i), y)
    label(edge, 2308, "局部放大     /     上排修前，下排修后", 46, FG, span)
    w = (span + gap) // len(args.detail) - gap
    for i, (title, view, *coords) in enumerate(args.detail):
        x = edge + i * (w + gap)
        label(x, 2397, title + "     ·     " + VIEWS[view], 39, "#77e2d3", w)
        for j, (stage, *_) in enumerate(STAGES):
            im = crop(frame(stage, "lit", view), coords)
            place(im, x, 2450 + 608 * j, w, 590)
    label(edge, 3751, "灰模核形     /     每组左图修前，右图修后     ·     保留网格和顶点法线，关闭材质贴图", 43, FG, span)
    for i, view in enumerate([args.detail[-1][1]] + views):
        label(col(i), 3827, VIEWS[view] if i else args.detail[-1][0] + "   ·   局部", 38)
        for j, (stage, *_) in enumerate(STAGES):
            im = frame(stage, "clay", view)
            place(im if i else crop(im, args.detail[-1][2:]), col(i) + j * 470, 3872, 458, 458)
    label(edge, 4401, f"确认稿   {meta['concept'][:12]}       /       画面取自同批原帧，局部按相同坐标等比裁切", 37, "#aac4ce", span)
    info = PngImagePlugin.PngInfo()
    info.add_text("sha256", json.dumps(meta))
    info.add_itxt("crops", json.dumps({"focus": args.focus, "detail": args.detail}, ensure_ascii=False))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as stream:
        sheet.save(stream, format="PNG", pnginfo=info, compress_level=4)
    print(f"{sheet.size}, {sha(args.out)}  {args.out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("frames", "concept", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"))
    p.add_argument("--title", required=True)
    p.add_argument("--focus", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"))
    p.add_argument("--detail", nargs=6, required=True, action="append", metavar=("LABEL", "VIEW", "X0", "Y0", "X1", "Y1"))
    args = p.parse_args()
    if args.out.suffix.lower() != ".png" or args.out.exists():
        p.error("Provide a new .png path")
    build(args)
