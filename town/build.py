"""Draws the street in the profile README.

Every project is a building on a canvas that is 320 pixels wide. The picture is drawn
twice (day and night) and cut into strips, so each building can be its own link:

    sky.svg                                         -9-50
    hotel.svg  cinema.svg  chess.svg  backpack.svg   50-162, 80 wide each
    road.svg                                         162-204

Run:  python town/build.py                       the sky and the buildings, into town/
      python town/build.py activity.json out     the road, with that GitHub activity on the truck

The second one runs on GitHub every few hours, see .github/workflows/truck.yml.
"""

import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
WEEKS = 26  # how much activity fits on the truck
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
W, H = 320, 204
CORNER = 256  # the sky right of this is its own picture, with its own link
TOP, SKY, GROUND, CUT = -9, 50, 160, 162  # top, end of the sky strip, foot of the houses, start of the road strip

# ---------------------------------------------------------------- fonts

FONT3 = {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011",
    "D": "110 101 101 101 110", "E": "111 100 110 100 111", "F": "111 100 110 100 100",
    "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "111 010 010 010 111",
    "J": "001 001 001 101 010", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "10001 11011 10101 10001 10001", "N": "1001 1101 1011 1001 1001",
    "O": "111 101 101 101 111", "P": "110 101 110 100 100", "R": "110 101 110 101 101",
    "S": "011 100 010 001 110", "T": "111 010 010 010 010", "U": "101 101 101 101 111",
    "V": "10001 10001 01010 01010 00100", "W": "10101 10101 10101 10101 01010", "Y": "101 101 010 010 010",
    "0": "111 101 101 101 111", "7": "111 001 010 010 010", "8": "111 101 111 101 111", "9": "111 101 111 001 111",
    ",": "0 0 0 1 1", ".": "0 0 0 0 1", " ": "00 00 00 00 00",
}
FONT5 = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110", "L": "10000 10000 10000 10000 10000 10000 11111",
    "O": "01110 10001 10001 10001 10001 10001 01110", "S": "01111 10000 10000 01110 00001 00001 11110",
    "V": "10001 10001 10001 10001 01010 01010 00100", "&": "01100 10010 10100 01000 10101 10010 01101",
    " ": "00 00 00 00 00 00 00",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "I": "111 010 010 010 010 010 111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "P": "11110 10001 10001 11110 10000 10000 10000", "R": "11110 10001 10001 11110 10100 10010 10001",
    "T": "11111 00100 00100 00100 00100 00100 00100",
}

# the logo of 13 Days
DAYS = {
    "D": "111110 111111" + " 110011" * 8 + " 111111 111110", "A": "011110 111111" + " 110011" * 3 + " 111111" * 2 + " 110011" * 5,
    "Y": "110011 " * 4 + "111111 011110" + " 001100" * 6,
    "S": "011111 111111" + " 110000" * 3 + " 111110 011111" + " 000011" * 3 + " 111111 111110",
}
DATES = {
    "0": "011110 111111 110011 110011 110011 110011 110011 110011 111111 011110",
    "1": "001100 011100 111100 001100 001100 001100 001100 001100 111111 111111",
    "2": "111110 111111 000011 000011 011111 111110 110000 110000 111111 111111",
    "3": "111110 111111 000011 000011 011110 011111 000011 000011 111111 111110",
    "4": "110011 110011 110011 110011 111111 111111 000011 000011 000011 000011",
    "5": "111111 111111 110000 110000 111110 111111 000011 000011 111111 111110",
    "6": "011111 111111 110000 110000 111110 111111 110011 110011 111111 011110",
    "7": "111111 111111 000011 000011 000110 000110 001100 001100 001100 001100",
    "8": "011110 111111 110011 110011 011110 111111 110011 110011 111111 011110",
    "9": "011110 111111 110011 110011 111111 011111 000011 000011 111111 111110",
}

# ---------------------------------------------------------------- pixels


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


class Layer:
    """A transparent pixel canvas that turns into compact SVG paths."""

    def __init__(self):
        self.px = {}

    def dot(self, x, y, c):
        self.px[(int(x), int(y))] = c

    def rect(self, x, y, w, h, c):
        for j in range(h):
            for i in range(w):
                self.px[(x + i, y + j)] = c

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c), self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c), self.rect(x + w - 1, y, 1, h, c)

    def sprite(self, x, y, rows, colors, flip=False):
        for j, row in enumerate(rows):
            for i, ch in enumerate(reversed(row) if flip else row):
                if ch in colors:
                    self.dot(x + i, y + j, colors[ch])

    def text(self, x, y, s, c, font=FONT3, scale=1):
        for ch in s:
            rows = font[ch].split()
            for j, row in enumerate(rows):
                for i, bit in enumerate(row):
                    if bit == "1":
                        self.rect(x + i * scale, y + j * scale, scale, scale, c)
            x += (len(rows[0]) + 1) * scale
        return self

    def outline(self, c):
        edge = {(x + dx, y + dy) for x, y in self.px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        for p in edge - self.px.keys():
            self.px[p] = c
        return self

    def paste(self, other):
        self.px.update(other.px)

    def svg(self, x0=-999, y0=-999, x1=999, y1=999):
        colors = {}
        for (x, y), c in self.px.items():
            if x0 <= x < x1 and y0 <= y < y1:
                colors.setdefault(c, set()).add((x, y))
        out = []
        for c, todo in sorted(colors.items()):
            path, at = "", None
            for x, y in sorted(todo, key=lambda p: (p[1], p[0])):
                if (x, y) not in todo:
                    continue
                w = h = 1
                while (x + w, y) in todo:
                    w += 1
                while all((x + i, y + h) in todo for i in range(w)):
                    h += 1
                todo -= {(x + i, y + j) for i in range(w) for j in range(h)}
                path += f"M{x} {y}" if at is None else f"m{x - at[0]} {y - at[1]}".replace(" -", "-")
                path += f"h{w}v{h}h-{w}z"
                at = (x, y)
            out.append(f'<path fill="{c}" d="{path}"/>')
        return "".join(out)


def text_width(s, font=FONT3, scale=1):
    return (sum(len(font[c].split()[0]) + 1 for c in s) - 1) * scale


# ---------------------------------------------------------------- sprites

# The knight from the White Knight logo, pixel for pixel.
LOGO = """
..............ddd.d...........
.............ddeedeed.........
.............deeeeeddd........
............deeehegggddd......
............deeeeheggggkkd....
............deeeeheeegkkggd...
...........deeeeeeeeeeggggd...
...........deeeeeeeeeeeeggggd.
..........deeeeeeeeeeeeeggkkkd
.........deeeddeeeeeeeegkkgggd
........deeedddeeeeeeheggggggd
........deeeeeeeeeeeehhgghggggd
.......deeeeeeeeeeegghhgghggggd
......deeeeeeeeeeeegghhgghkkkkkd
.....ddeeeeeeeeeeegghhhgghhggggd
.....deeeeeeeeeeegggghhhghhggggd
....deeeeeeeeeeggggghhhhhghhkkkkd
...deeeeeeeegggggghhhhhghhhgggggd
...deedeeegggggdhhhhhhhghhhkggggd
...deeeeggggedddhhhhhhgghhhkkkkkd
....deeggdgdd.dhhhhhhggghhhhggggd
.....deeddged..dhhhhhhggghhhkggggd
......degeed..dhhhhhhgggghhhkkkkkd
.......dddd...dhhheeegggghhhgggggd
..............deeeeeeggggghhhggggd
..............deeeeeeeggggghhhkkggd
..............deeeeeeeggggghhhgkkkd
.............deeeeeeeegggghhhhggggd
.............deeeeeeeegggghhhhgggd
.............deeeeeeeggggghhhhkkgd
............deeeeeeeeggggghhhhgkkd
............deeeeeeeeggggghhhhgggd
............deeeeeeeeggggghhhhggd
............deeeeeeegggggghhhhhd
............dgkkkkkkkkkkkkkkkkhd
""".split()
LOGO_COLORS = {"d": "#141c2b", "e": "#fffaf0", "g": "#f0e6d2", "h": "#c9c2b8", "k": "#8c93a3"}

PIECE = ["...##...", "..#WW#..", ".#W#WW#.", "#WWWWW#.", "#WW#WW#.", ".##WWW#.", "..#WWWW#", "..######"]
PAWN = ["..###..", ".#PP#..", ".#PPP#.", ".#PPP#.", "..#P#..", ".#PPP#.", "..#P#..", "..#P#..", ".#PPP#.", "#PPPPP#",
        "#######"]
# The little Claude Code: o skin, k sunglasses, g glint, j jacket, l lapels, w shirt, t tie.
CLAUDE = ["..oooooooooooo..", "..oooooooooooo..", "..kkgkkkkkgkkk..", "..okkkkookkkko..", "..oooooooooooo..",
          "ojjjjlwttwljjjjo", "ojjjjlwttwljjjjo", "..jjjjlttljjjj..", "..jjjjjttjjjjj..", "...o.o....o.o..."]
STEPS = "...o......o.....", ".....o......o..."


def closed_tour(cols, rows):
    """A knight's tour that visits every square once and ends a move away from where it began."""
    start = (0, 0)
    jumps = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]

    def near(p):
        return [(p[0] + a, p[1] + b) for a, b in jumps if 0 <= p[0] + a < cols and 0 <= p[1] + b < rows]

    def go(path, seen):
        if len(path) == cols * rows:
            return path if start in near(path[-1]) else None
        free = [p for p in near(path[-1]) if p not in seen]
        for p in sorted(free, key=lambda p: sum(q not in seen for q in near(p))):
            found = go(path + [p], seen | {p})
            if found:
                return found

    return go([start], {start})


# ---------------------------------------------------------------- the street


class Street:
    def __init__(self, night, weeks=()):
        self.night = night
        self.weeks = weeks
        self.base = Layer()
        self.moving = {k: [] for k in ("sky", "days", "hotel", "cinema", "chess", "backpack", "road")}
        self.css = {k: [] for k in self.moving}
        self.rnd = random.Random(7)
        for draw in (self.sky, self.bell_curve, self.far_houses, self.pavement, self.lamps, self.hotel, self.cinema, self.chess,
                     self.backpack, self.light, self.title, self.days, self.traffic):
            draw()

    def c(self, color):
        """A surface: gets darker and bluer at night. Lights are drawn with their plain colour."""
        return mix(color, "#0e1636", 0.42) if self.night else color

    def pick(self, day, night):
        return night if self.night else day

    def move(self, strip, layer, cls="", css="", style="", wrap="{}"):
        attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        self.moving[strip].append(wrap.format(f"<g{attrs}>{layer.svg()}</g>"))
        if css:
            self.css[strip].append(css)

    # -- background

    def sky(self):
        b = self.base
        bands = self.pick(["#5b9ae0", "#6fa8e8", "#86b8ef", "#a0c9f5", "#bfdcfa"],
                          ["#121a33", "#18233f", "#1f2f50", "#284063", "#335178"])
        edges = [TOP, 26, 58, 92, 124, CUT]
        for i, col in enumerate(bands):
            b.rect(0, edges[i], W, edges[i + 1] - edges[i], col)
            if i:  # soft edge: every second, then every fourth pixel
                for x in range(0, W, 2):
                    b.dot(x, edges[i], bands[i - 1])
                    b.dot(x + 1, edges[i] - 1, col)
                for x in range(0, W, 4):
                    b.dot(x + 1, edges[i] + 1, bands[i - 1])
                    b.dot(x + 2, edges[i] - 2, col)

        # moon or sun, right behind the knight like in the logo
        cx, cy, r = 200, 73, 20
        disc, rim, spot = self.pick(("#fff3b8", "#ffe48a", "#ffe48a"), ("#f3dfa6", "#e6c581", "#d3a963"))
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) < r - .2:
                    b.dot(x, y, rim if math.hypot(x - cx + 4, y - cy + 4) > r - 1 else disc)
        if self.night:
            for x, y, w, h in ((184, 68, 4, 3), (187, 66, 3, 3), (214, 78, 3, 3), (188, 84, 4, 2)):
                b.rect(x, y, w, h, spot)
            def hidden(x, y):
                return x > 255 and y < 29

            twinkle = {"sky": (Layer(), Layer()), "days": (Layer(), Layer())}
            for _ in range(110):
                x, y = self.rnd.randrange(W), int(self.rnd.random() ** 1.3 * (112 - TOP)) + TOP
                if 60 < x < 260 and TOP + 3 < y < 48 or x < 72 and y < 37 or math.hypot(x - cx, y - cy) < r + 3:
                    continue
                big = self.rnd.random() < 0.12 and y < SKY - 3
                if big:
                    star = Layer()
                    star.sprite(x - 1, y - 1, [".a.", "aba", ".a."], {"a": "#8fa9cf", "b": "#ffffff"})
                    if TOP + 1 < y:
                        k = self.rnd.randrange(2)
                        if not hidden(x, y):
                            twinkle["days" if x >= CORNER else "sky"][k].paste(star)
                else:
                    col = self.rnd.choice(["#ffffff", "#c8d6ee", "#8fa9cf", "#f3dfa6"])
                    if not hidden(x, y):
                        b.dot(x, y, col)
            for strip, halves in twinkle.items():
                self.move(strip, halves[0], "tw", "@keyframes tw{50%{opacity:.25}}.tw{animation:tw 4s steps(3) infinite}")
                self.move(strip, halves[1], "tw", style="animation-delay:-2s")
            # a shooting star over the cinema
            comet = Layer()
            for i in range(14):
                comet.rect(132 + i * 2, 64 - i, 2, 1, mix("#ffffff", "#1f2f50", i / 15))
            # 12 beats of 4 x 2 px, so it stays on the pixel grid; the fade keeps the same beat
            self.move("cinema", comet, "comet", "@keyframes comet{0%{transform:none}4%,100%{transform:translate(-48px,24px)}}"
                      "@keyframes trail{0%,4%,100%{opacity:0}1%,3%{opacity:1}}"
                      ".comet{opacity:0;animation:comet 13s steps(12) infinite,trail 13s steps(3) infinite}")
        else:
            for strip, x, y, w, s in (("cinema", 84, 53, 38, 75), ("backpack", 244, 52, 24, 50)):
                cloud = Layer()
                cloud.rect(x, y + 5, w, 5, "#ffffff")
                cloud.rect(x + 5, y + 2, w - 14, 3, "#ffffff")
                cloud.rect(x + w // 4, y, w // 3, 2, "#ffffff")
                cloud.rect(x + 3, y + 9, w - 3, 2, "#dcebfb")
                self.move(strip, cloud, "cloud", "@keyframes cloud{50%{transform:translateX(16px)}}"
                          f".cloud{{animation:cloud {s}s steps(16) infinite}}")

    def days(self):
        """The logo of 13 Days. Like on its loading screen, the calendar counts up to the 13th."""
        b, ink, paper = self.base, "#1e2038", "#ece6d8"
        x, y = 259, -5
        b.rect(x + 1, y + 2, 23, 28, ink), b.rect(x, y + 3, 25, 26, ink)
        b.rect(x + 1, y + 3, 23, 1, "#a99ab6"), b.rect(x + 1, y + 4, 23, 6, "#8f7f9f"), b.rect(x + 1, y + 10, 23, 1, "#6f6180")
        b.text(x + 6, y + 5, "MAY", "#f7f3e8")
        b.rect(x + 1, y + 11, 23, 15, paper), b.rect(x + 1, y + 27, 23, 2, "#a9a3a8")
        for i in range(3):
            b.rect(x + 23 - i, y + 23 + i, 1 + i, 1, "#a9a3a8")
        for cx in (x + 3, x + 19):
            b.rect(cx, y, 3, 5, ink), b.rect(cx + 1, y + 1, 1, 3, "#b9b4b8")

        def date(layer, n):
            layer.text(x + 1 + (24 - text_width(str(n), DATES)) // 2, y + 13, str(n), ink, DATES)

        date(b, 13)
        for n in range(1, 13):
            page = Layer()
            page.rect(x + 5, y + 13, 15, 10, paper)
            date(page, n)
            self.move("days", page, "page", "@keyframes page{0%{opacity:1}1.25%,100%{opacity:0}}"
                      ".page{opacity:0;animation:page 16s steps(1) infinite}" if n == 1 else "",
                      f"animation-delay:{(n - 1) / 5 - 16 if n > 1 else 0:g}s")
        word = Layer()
        word.text(x + 28, y + 12, "DAYS", paper, DAYS)
        for px, py in word.px:
            if py == y + 12 or py == y + 23:
                word.px[px, py] = "#f7f3e8" if py == y + 12 else "#b9b4b8"
        word.outline(ink)
        for px, py in list(word.px):
            word.px.setdefault((px, py + 1), ink)
        b.paste(word)

    def bell_curve(self):
        """A normal distribution: a constellation at night, a flock of birds by day."""
        points = [(9 + 7 * i, round(31 - 29 * math.exp(-((i - 4) * .62) ** 2 / 2))) for i in range(9)]
        if self.night:
            for (x0, y0), (x1, y1) in zip(points, points[1:]):
                n = max(abs(x1 - x0), abs(y1 - y0))
                for k in range(3, n - 1, 2):
                    self.base.dot(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), "#54709e")
            for x, y in points:
                self.base.sprite(x - 1, y - 1, [".a.", "aba", ".a."], {"a": "#8fa9cf", "b": "#ffffff"})
            return
        wings = ["a...a", ".a.a.", "..a.."], [".....", "aa.aa", "..a.."]
        for k in (0, 1):
            flock = Layer(), Layer()
            for i, (x, y) in enumerate(points):
                flock[i % 2].sprite(x - 2, y - 1, wings[k], {"a": "#1f4a80"})
            for half in (0, 1):
                self.move("sky", flock[half], f"wing{k}", f"@keyframes wing{k}{{0%,49.9%{{opacity:{1 - k}}}50%,100%{{opacity:{k}}}}}"
                          f".wing{k}{{opacity:{1 - k};animation:wing{k} 1.2s steps(1) infinite}}" if half == 0 else "",
                          f"animation-delay:-{half * .4}s")

    def far_houses(self):
        b, x = self.base, 0
        wall = self.pick("#93bbe6", "#22365a")
        while x < W:
            w, top = self.rnd.randrange(9, 19), self.rnd.randrange(106, 130)
            b.rect(x, top, min(w, W - x), GROUND - top, wall)
            for wy in range(top + 3, 150, 5):
                for wx in range(x + 2, min(x + w - 2, W), 4):
                    if self.rnd.random() < 0.35:
                        b.rect(wx, wy, 1, 2, self.pick("#b5d3f2", "#e6c581"))
            x += w

    def pavement(self):
        b = self.base
        slab, joint = self.c("#a9adb8"), self.c("#8f94a1")
        b.rect(0, GROUND, W, 15, slab)
        for y in (GROUND, 165, 170):
            b.rect(0, y, W, 1, joint)
        for row, y in enumerate((161, 166, 171)):
            for x in range(row % 2 * 6, W, 12):
                b.rect(x, y, 1, 4, joint)
        b.rect(0, 175, W, 2, self.c("#c9ccd4"))
        b.rect(0, 177, W, H - 177, self.c("#4a4e5c"))
        b.rect(0, 177, W, 1, self.c("#363a47"))
        for _ in range(90):
            b.dot(self.rnd.randrange(W), self.rnd.randrange(179, H), self.c("#575b6a"))
        for x in range(4, W, 20):
            b.rect(x, 200, 10, 1, self.c("#e8e4d4"))

    def lamps(self):
        for x in (77, 158, 239):
            pole = self.c("#2b3040")
            self.base.rect(x, 128, 1, 33, pole)
            self.base.rect(x - 1, 157, 3, 4, pole)
            self.base.rect(x - 2, 122, 5, 1, pole)
            self.base.rect(x - 1, 121, 3, 1, pole)
            self.base.rect(x - 1, 123, 3, 5, self.pick("#e9eef5", "#ffe9a8"))

    # -- buildings

    def hotel(self):
        b, c = self.base, self.c
        ink = c("#14192b")
        brick, dark, base = c("#b5503c"), c("#8f3a2c"), c("#7c2d22")
        b.rect(15, 70, 50, 70, ink)
        b.rect(16, 71, 48, 68, brick)
        for i, y in enumerate(range(71, 139, 3)):
            b.rect(16, y + 2, 48, 1, dark)
            for x in range(16 + i % 2 * 4, 64, 8):
                b.rect(x, y, 1, 2, dark)
        b.rect(13, 67, 54, 4, ink)
        b.rect(14, 68, 52, 2, base)
        for x in (22, 56):
            b.rect(x, 64, 2, 3, ink)
        # roof sign
        b.rect(12, 53, 56, 12, ink)
        b.rect(13, 54, 54, 10, "#ffd43b")
        b.rect(13, 63, 54, 1, "#d9a520")
        sign = "PYTHON HOTEL"
        b.text(40 - text_width(sign) // 2, 56, sign, "#14192b")

        def window(layer, x, y, lit):
            a, s, h = ("#ffd43b", "#e0a800", "#fff2b0") if lit else (c("#4a6fa5"), c("#38588a"), c("#7fa3d4"))
            layer.rect(x, y, 10, 11, ink)
            for px in (x + 1, x + 6):
                layer.rect(px, y + 1, 3, 9, a)
                layer.rect(px, y + 8, 3, 2, s)
                layer.rect(px, y + 1, 1, 6, h)

        off = {(1, 0), (3, 2)} if self.night else set()
        for floor in range(4):
            y = 74 + floor * 17
            b.rect(16, y + 13, 48, 1, ink) if floor < 3 else None
            for i, x in enumerate((20, 35, 50)):
                window(b, x, y, (floor, i) not in off)
        if self.night:  # a guest who can't decide
            blink = Layer()
            window(blink, 20, 74 + 51, False)
            self.move("hotel", blink, "guest", "@keyframes guest{0%,49%{opacity:0}50%,100%{opacity:1}}"
                      ".guest{opacity:0;animation:guest 9s steps(1) infinite}")
        # ground floor
        b.rect(10, 139, 60, 21, ink)
        b.rect(11, 142, 58, 18, base)
        b.rect(11, 140, 58, 1, dark)
        b.rect(33, 143, 14, 17, "#ffd43b")
        b.rect(35, 145, 10, 15, ink)
        b.rect(36, 146, 8, 14, c("#2f5597"))
        b.rect(42, 152, 1, 2, "#ffd43b")
        # the two suitcases from the game
        for x, body, trim in ((15, "#9a6a3c", "#d9a520"), (53, "#2f7fb0", "#d9a520")):
            b.rect(x + 4, 149, 5, 1, ink), b.rect(x + 4, 150, 1, 2, ink), b.rect(x + 8, 150, 1, 2, ink)
            b.rect(x, 152, 13, 9, ink)
            b.rect(x + 1, 153, 11, 7, c(body))
            b.rect(x + 3, 154, 7, 4, c("#f4ead2"))
            for px, py in ((x + 1, 153), (x + 11, 153), (x + 1, 159), (x + 11, 159)):
                b.dot(px, py, c(trim))
        self.python()

    def python(self):
        """The python wrapped around the hotel."""
        blue, deep, yellow, ink = "#4b8bbe", "#306998", "#ffd43b", "#14192b"
        if self.night:
            blue, deep, yellow = mix(blue, "#0e1636", .12), mix(deep, "#0e1636", .2), mix(yellow, "#0e1636", .06)

        def body(points, r0, r1, clip=lambda x, y: True, phase=0.0):
            line, s = [], phase
            for (x0, y0), (x1, y1) in zip(points, points[1:]):
                n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 3))
                for k in range(n):
                    line.append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, s))
                    s += math.hypot(x1 - x0, y1 - y0) / n
            layer = Layer()
            for y in range(48, 164):
                for x in range(2, 80):
                    if not clip(x, y):
                        continue
                    d, i = min((math.hypot(x + .5 - px, y + .5 - py), i) for i, (px, py, _) in enumerate(line))
                    r = r0 + (r1 - r0) * i / len(line)
                    if d > r:
                        continue
                    low = y + .5 > line[i][1] + r * .35
                    spot = (line[i][2] % 9) < 4.5 and d < r * .5
                    layer.dot(x, y, yellow if spot else deep if low else blue)
            return layer.outline(ink), s

        def bend(x0, y0, x1, y1, n=12):
            ease = lambda t: t * t * (3 - 2 * t)
            return [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * ease(t / n)) for t in range(n + 1)]

        tail = [(73, 158), (73, 150), (73, 143), (71, 137), (66, 133)] + bend(66, 133, 13, 117)
        low, s = body(tail, .8, 4, lambda x, y: x > 11)
        high, s = body(bend(67, 103, 13, 86), 4, 4, lambda x, y: 11 < x < 69, s)
        self.base.paste(low), self.base.paste(high)
        head, _ = body([(63, 86), (67, 83), (69, 78), (68, 73)], 4, 3.4, lambda x, y: x > 63 or y > 78, s)
        self.base.paste(head)
        face = Layer()
        face.sprite(64, 62, ["..BBBBBB...", ".BBBBBBBBB.", "BBBBBwkBBBB", "BBBBBkkBBBB", "BBBBBBBBBBB", "BBBBBDDDDD.",
                             "BBBBDYYYY..", "BBBBBYY....", "BBBBBB....."],
                    {"B": blue, "D": deep, "Y": yellow, "w": "#ffffff", "k": ink})
        face.outline(ink)
        self.move("hotel", face, "head", "@keyframes head{50%{transform:translateY(-1px)}}"
                  ".head{animation:head 3s steps(1) infinite}")
        tongue = Layer()
        tongue.sprite(76, 67, ["..r", "rr.", "..r"], {"r": "#ff5a6e"})
        self.move("hotel", tongue, "tongue", "@keyframes tongue{0%,70%,80%,90%{opacity:0}72%,82%,92%{opacity:1}}"
                  ".tongue{animation:tongue 3s steps(1) infinite}")

    def cinema(self):
        b, c = self.base, self.c
        ink, wall, panel = c("#0c1f1d"), c("#17564a"), c("#0f4038")
        gold, bright = c("#c9973f"), self.pick("#e8bf62", "#e0b252")
        # side wings
        for x in (88, 140):
            b.rect(x, 96, 12, 64, ink)
            b.rect(x + 1, 97, 10, 63, wall)
            b.rect(x - 1, 94, 14, 3, ink)
            b.rect(x, 95, 12, 1, bright)
            for px in (x + 3, x + 8):
                b.rect(px, 98, 1, 60, panel)
        b.rect(99, 104, 42, 56, wall)
        # sunburst
        cx, cy, r = 120, 107, 30
        for y in range(cy - r - 1, cy):
            for x in range(cx - r - 1, cx + r + 2):
                d, a = math.hypot(x - cx, y - cy), math.atan2(cy - y, x - cx)
                if d > r + .6:
                    continue
                ray = abs((a / math.pi * 12) % 1 - .5) * math.pi / 12 * d < .55
                b.dot(x, y, ink if d > r - .4 else bright if d > r - 1.7 else gold if ray and d > 10 else panel)
        b.rect(118, 74, 5, 3, ink), b.rect(119, 73, 3, 4, bright)
        # neon
        x, y = cx - text_width("CINEMA", FONT5) // 2, 91
        b.rect(x - 3, y - 3, 38 + 2, 13, ink)
        b.text(x, y, "CINEMA", self.pick("#d8402f", "#ff6a55"), FONT5)
        if self.night:
            self.move("cinema", Layer().text(x, y, "CINEMA", "#ffd9cf", FONT5), "neon",
                      "@keyframes neon{0%,86%,90%,94%{opacity:1}88%,92%{opacity:0}}.neon{animation:neon 7s steps(1) infinite}")
        # marquee
        b.rect(85, 105, 70, 17, ink)
        b.rect(86, 106, 68, 15, c("#c02b27") if not self.night else "#b0282a")
        b.rect(89, 109, 62, 9, "#fff6df")
        b.rect(89, 117, 62, 1, "#e3d3a8")
        bulbs = Layer(), Layer()
        ring = [(x, 107) for x in range(87, 153, 3)] + [(152, y) for y in range(110, 119, 3)] + \
               [(x, 119) for x in range(152, 86, -3)] + [(87, y) for y in range(116, 108, -3)]
        for i, (x, y) in enumerate(ring):
            b.dot(x, y, "#8a1c1c")
            bulbs[i % 2].dot(x, y, "#fff2b0")
        self.move("cinema", bulbs[0], "bulb", "@keyframes bulb{50%{opacity:0}}.bulb{animation:bulb 1.6s steps(1) infinite}")
        self.move("cinema", bulbs[1], "bulb", style="animation-delay:-.8s")
        for i, line in enumerate(("9,890 MOVIES", "NOW SHOWING")):
            text = Layer().text(120 - text_width(line) // 2, 111, line, "#2a1512")
            self.move("cinema", text, f"line{i}", f"@keyframes line{i}{{0%,49.9%{{opacity:{1 - i}}}50%,100%{{opacity:{i}}}}}"
                      f".line{i}{{opacity:{1 - i};animation:line{i} 8s steps(1) infinite}}")
        # entrance: warm foyer, curtains, doors
        b.rect(102, 124, 36, 36, ink)
        b.rect(103, 125, 34, 35, self.pick("#f0c878", "#ffcf7a"))
        for i, dx in enumerate((103, 129)):
            for k in range(8):
                b.rect(dx + k, 125, 1, 35, c(("#a81f24", "#c9302f", "#8a161d", "#c9302f")[k % 4]))
            b.rect(dx, 145, 8, 2, bright)
        for x in range(103, 137):
            b.rect(x, 125, 1, 4 + (x % 6 in (2, 3)), c("#c9302f" if x % 3 else "#8a161d"))
        for x in (112, 121):
            b.frame(x, 134, 8, 26, c("#6b3f1d"))
            b.rect(x + 1, 135, 6, 24, self.pick("#ffe6ad", "#ffe19a"))
            b.rect(x + 2, 136, 1, 10, "#fff8e2")
            b.rect(x + (5 if x == 112 else 1), 147, 1, 3, c("#6b3f1d"))
        # posters
        for x, sky, floor in ((90, "#4b3fa8", "#1c2a6b"), (141, "#b3222b", "#3a0d12")):
            b.rect(x, 126, 9, 14, gold)
            b.rect(x + 1, 127, 7, 12, c(sky))
            b.rect(x + 1, 134, 7, 5, c(floor))
        b.rect(95, 128, 2, 2, "#fff6da")  # two dancers under the moon
        b.sprite(92, 131, ["y..w.", "yyww.", "y..w.", "yy.w."], {"y": "#f7e27a", "w": "#ffffff"})
        b.text(144, 130, "7", "#f2d3c0")
        for x in (88, 140):
            b.rect(x + 1, 147, 10, 13, c("#4a2c18"))
            b.rect(x + 1, 147, 10, 1, gold)
        # red carpet
        for y in range(160, 175):
            b.rect(111, y, 19, 1, c("#b3222b")), b.dot(111, y, gold), b.dot(129, y, gold)
        # popcorn cart
        b.rect(141, 143, 13, 18, ink)
        for x in range(142, 153):
            b.rect(x, 152, 1, 7, c("#d8332f" if (x // 2) % 2 else "#fff6df"))
            b.rect(x, 144, 1, 2, c("#d8332f" if (x // 2) % 2 == 0 else "#fff6df"))
        b.rect(142, 146, 11, 6, self.pick("#cfe6ef", "#5a4a33"))
        b.rect(142, 149, 11, 3, "#ffe58f")
        for x in range(142, 153, 2):
            b.dot(x, 149, "#fff8dc"), b.dot(x + 1 if x < 152 else x, 150, "#fff8dc")
        for i, (x, y) in enumerate(((144, 148), (147, 147), (150, 148))):
            pop = Layer()
            pop.dot(x, y, "#fff8dc")
            self.move("cinema", pop, "pop", "@keyframes pop{50%{transform:translateY(-1px)}}"
                      ".pop{animation:pop .9s steps(1) infinite}" if i == 0 else "", f"animation-delay:-{i * .3:.1f}s")

    def chess(self):
        b, c = self.base, self.c
        ink, stone, shade, light = c("#241a14"), c("#d6c19a"), c("#b59a6e"), c("#efe0bf")
        # tower with battlements
        b.rect(169, 91, 62, 69, ink)
        b.rect(170, 92, 60, 68, stone)
        for x in range(170, 230, 9):
            b.rect(x - 1, 85, 8, 8, ink)
            b.rect(x, 86, 6, 7, stone)
            b.rect(x, 86, 6, 1, light)
        b.rect(170, 92, 60, 1, shade)
        for y in range(98, 158, 6):
            b.rect(170, y, 4, 1, shade), b.rect(226, y + 3, 4, 1, shade)
        # the knight from the logo
        b.rect(188, 86, 24, 6, ink)
        b.rect(189, 87, 22, 4, light)
        b.rect(189, 90, 22, 1, shade)
        statue = Layer()
        statue.sprite(182, 51, LOGO, LOGO_COLORS)
        b.paste(statue)
        # the front is a real board: a1 is dark and the knight sets off from g1
        x0, y0, s = 176, 94, 6
        b.rect(x0 - 1, y0 - 1, 50, 50, ink)
        lit, unlit = self.pick("#f0d9b5", "#f6dc9f"), self.pick("#b58863", "#7d5a43")
        tour = closed_tour(8, 8)
        g1 = tour.index((6, 7))
        tour = tour[g1:] + tour[:g1]
        for x, y in tour:
            b.rect(x0 + x * s, y0 + y * s, s, s, unlit if (x + y) % 2 else lit)
        n = len(tour)
        for i, (x, y) in enumerate(tour):
            mark = Layer()
            mark.rect(x0 + x * s, y0 + y * s, s, s, "#1baca6")
            self.move("chess", mark, "mark", f"@keyframes mark{{0%{{opacity:.95}}5%{{opacity:.6}}10%,100%{{opacity:0}}}}"
                      f".mark{{opacity:0;animation:mark {n}s steps(16) infinite}}" if i == 0 else "",
                      f"animation-delay:{(i - n) % -n}s")
        stops = ""
        for i, (x, y) in enumerate(tour + tour[:1]):
            at = f"transform:translate({(x - 6) * s}px,{(y - 7) * s}px)"
            stops += f"{i / n * 100:.2f}%{{{at}}}" if i == n else \
                f"{i / n * 100:.2f}%,{(i + .65) / n * 100:.2f}%{{{at}}}"
        piece = Layer()
        piece.sprite(x0 + 6 * s - 1, y0 + 7 * s - 2, PIECE, {"#": "#141c2b", "W": "#fffaf0"})
        self.move("chess", piece, "piece", f"@keyframes piece{{{stops}}}.piece{{animation:piece {n}s steps(10) infinite}}")
        # sign and door
        b.rect(170, 143, 60, 7, ink)
        sign = "WHITE KNIGHT"
        b.text(200 - text_width(sign) // 2, 144, sign, self.pick("#fffaf0", "#ffe9b8"))
        b.rect(192, 150, 16, 10, ink)
        b.rect(193, 151, 14, 9, c("#7a4a2a"))
        b.rect(200, 151, 1, 9, ink)
        b.dot(198, 155, "#e6c581"), b.dot(202, 155, "#e6c581")
        for x in (175, 213):
            b.rect(x, 151, 12, 7, ink)
            b.rect(x + 1, 152, 10, 5, self.pick("#8fb8d8", "#ffd98a"))
            b.rect(x + 6, 152, 1, 5, ink)
        for x, col in ((184, "#fffaf0"), (209, "#5a4334")):
            b.sprite(x, 151, PAWN, {"#": "#141c2b", "P": c(col) if self.night else col})

    def backpack(self):
        b, c, rnd = self.base, self.c, random.Random(26)
        ink = c("#2a1b10")

        def block(x, y, tones, w=8, h=8):
            for j in range(0, h, 2):
                for i in range(0, w, 2):
                    b.rect(x + i, y + j, 2, 2, c(rnd.choice(tones)))

        planks, logs = ["#b58c55", "#ad844f", "#b98f58"], ["#6a4c2c", "#5f4427", "#735432"]
        b.rect(247, 111, 66, 49, ink)
        for x in range(248, 312, 8):
            for y in range(112, 160, 8):
                block(x, y, ["#8d8d8d", "#7a7a7a", "#9c9c9c", "#6e6e6e"] if y == 152 else planks)
        for y in range(115, 152, 4):
            b.rect(256, y, 48, 1, c("#8a673a"))
        for i, y in enumerate(range(112, 152, 4)):
            b.rect(256 + (i * 13) % 46, y, 1, 3, c("#8a673a"))
        for x in (248, 304):
            block(x, 112, logs, 8, 40)
            b.rect(x, 112, 1, 40, c("#4a3420")), b.rect(x + 4, 114, 1, 36, c("#4a3420"))
        # grass roof
        b.rect(243, 103, 74, 9, ink)
        for x in range(244, 316, 8):
            block(x, 104, ["#8a6040", "#7b5537", "#966a48"], 8, 7)
        for x in range(244, 316, 2):
            b.rect(x, 104, 2, 2 + 2 * (rnd.random() < .45), c(rnd.choice(["#6fb444", "#62a63b", "#7cc250"])))
        for x, col in ((249, "#f0d34a"), (257, "#e0524a"), (303, "#f0d34a"), (309, "#f5f5f5")):
            b.rect(x, 101, 1, 3, c("#4f8a30")), b.rect(x - 1, 100, 3, 1, c(col)), b.dot(x, 99, c(col))
        # sign
        sign = "BACKPACKS"
        b.rect(259, 114, 42, 10, ink)
        b.rect(260, 115, 40, 8, c("#caa069"))
        b.text(280 - text_width(sign) // 2, 117, sign, c("#2a1b10"))
        # window: the real recipe
        b.rect(259, 126, 26, 26, ink)
        b.rect(260, 127, 24, 24, self.pick("#c6c6c6", "#c9b98f"))
        leather = ["lll...", "llllll", ".llll.", ".llll.", "llllll", "ll..ll"]
        iron = ["......", "..iiiI", ".iiiII", "iiiIII", "IIIII.", "......"]
        string = [".ss...", "s..s..", "...s..", "..s...", ".s..s.", "..ss.."]
        tones = {"l": "#b5643c", "i": "#f2f2f2", "I": "#a9adb5", "s": "#ffffff"}
        for row, line in enumerate(("LIL", "LSL", "LLL")):
            for col, item in enumerate(line):
                x, y = 260 + col * 8, 127 + row * 8
                b.rect(x + 1, y + 1, 7, 7, self.pick("#8b8b8b", "#7d705a"))
                b.rect(x + 1, y + 1, 7, 1, "#4d463b"), b.rect(x + 1, y + 1, 1, 7, "#4d463b")
                b.sprite(x + 2, y + 2, {"L": leather, "I": iron, "S": string}[item], tones)
        # door
        b.rect(290, 135, 13, 25, ink)
        b.rect(291, 136, 11, 24, c("#9b7040"))
        for x in (292, 297):
            for y in (138, 143):
                b.rect(x, y, 4, 4, self.pick("#a9d0ea", "#ffd98a"))
            b.rect(x, 149, 4, 9, c("#7f5a31"))
        b.rect(300, 148, 1, 2, c("#e8e8e8"))
        # torches
        for i, x in enumerate((251, 307)):
            b.rect(x, 131, 2, 7, "#8a6236")
            flame = Layer(), Layer()
            flame[0].sprite(x - 1, 126, [".oo.", ".yo.", "oyyo", "oyyo", ".yy."], {"o": "#ff9a2e", "y": "#fff2a0"})
            flame[1].sprite(x - 1, 126, ["....", ".oo.", ".oyo", "oyyo", ".yy."], {"o": "#ff9a2e", "y": "#fff2a0"})
            for k in (0, 1):
                self.move("backpack", flame[k], f"flame{k}", f"@keyframes flame{k}{{0%,49.9%{{opacity:{1 - k}}}"
                          f"50%,100%{{opacity:{k}}}}}.flame{k}{{opacity:{1 - k};animation:flame{k} .7s steps(1) infinite}}"
                          if i == 0 else "", f"animation-delay:-{i * .3:.1f}s")
        # the backpack, floating like a dropped item
        p, d = Layer(), {"m": "#7a4526", "M": "#93562f", "h": "#b06d3f", "s": "#5c3219", "g": "#d9dce2", "G": "#9aa0ab"}
        x, y = 266, 64
        p.rect(x + 9, y, 10, 2, d["s"]), p.rect(x + 9, y, 2, 5, d["s"]), p.rect(x + 17, y, 2, 5, d["s"])
        p.rect(x + 3, y + 4, 22, 26, d["m"]), p.rect(x + 5, y + 3, 18, 1, d["m"])
        p.rect(x, y + 16, 3, 13, d["s"]), p.rect(x + 25, y + 16, 3, 13, d["s"])
        p.rect(x + 1, y + 17, 2, 4, d["m"]), p.rect(x + 25, y + 17, 2, 4, d["m"])
        p.rect(x + 3, y + 4, 22, 11, d["M"]), p.rect(x + 5, y + 4, 18, 2, d["h"]), p.rect(x + 3, y + 15, 22, 1, d["s"])
        for bx in (x + 7, x + 18):
            p.rect(bx, y + 6, 3, 13, d["s"]), p.rect(bx, y + 16, 3, 3, d["g"]), p.dot(bx + 1, y + 17, d["G"])
        p.rect(x + 7, y + 20, 14, 9, d["M"]), p.rect(x + 7, y + 20, 14, 2, d["h"]), p.rect(x + 7, y + 28, 14, 1, d["s"])
        p.rect(x + 13, y + 22, 2, 2, d["g"])
        p.rect(x + 3, y + 29, 22, 1, d["s"])
        p.outline("#24130a")
        self.move("backpack", p, "bag", "@keyframes bag{50%{transform:translateY(4px)}}"
                  ".bag{animation:bag 4s steps(4) infinite}")

    # -- on top of everything

    def light(self):
        if not self.night:
            return
        glow = [(77, 160, 17, "#ffd98a"), (158, 160, 17, "#ffd98a"), (239, 160, 17, "#ffd98a"), (120, 162, 22, "#ffcf7a"),
                (252, 129, 9, "#ffb04a"), (308, 129, 9, "#ffb04a"), (40, 162, 14, "#ffd43b")]
        for cx, cy, r, col in glow:
            flat = 1 if cy < 150 else 2.2  # pools of light on the ground are flat
            for y in range(cy - r, min(cy + r, H)):
                for x in range(max(cx - r, 0), min(cx + r, W)):
                    if cy > 150 and y < GROUND or cy < 150 and not 247 < x < 313:
                        continue
                    d = math.hypot(x - cx, (y - cy) * flat) / r
                    if d < .55 or d < 1 and (x + y) % 2 == 0:
                        self.base.dot(x, y, mix(self.base.px[(x, y)], col, .3 if d < .55 else .16))

    def title(self):
        name, s = "PETARJEF", 3
        x, y = (W - text_width(name, FONT5, s)) // 2, 0
        shadow = self.pick("#2b5f9e", "#0a1024")
        self.base.text(x + 2, y + 2, name, shadow, FONT5, s)
        self.base.text(x, y, name, self.pick("#ffffff", "#f3dfa6"), FONT5, s)
        top = Layer().text(x, y, name, self.pick("#ffffff", "#fff6da"), FONT5, s)
        for (px, py), col in top.px.items():
            if py < y + 9:
                self.base.dot(px, py, col)
        job = "AI DEVELOPER & STATISTICIAN"
        self.base.text((W - text_width(job, FONT5)) // 2, 27, job, self.pick("#ffffff", "#f3dfa6"), FONT5)
        line = "EVERY BUILDING IS A PROJECT. CLICK ONE TO GO IN."
        lx = (W - text_width(line)) // 2
        self.base.text(lx, 40, line, self.pick("#173f73", "#c8d6ee"))

    def traffic(self):
        c, ink = self.c, "#10131c"
        # Claude Code in a black suit and sunglasses, walking the other way
        colors = {"o": "#d77757", "k": "#14161f", "g": "#6f84aa", "j": "#262831", "l": "#454956", "w": "#ffffff",
                  "t": "#c8322d"}
        for k, feet in enumerate(STEPS):
            claude = Layer()
            claude.sprite(232, 163, CLAUDE + [feet], colors)
            claude.outline("#0b0d14")
            self.move("road", claude, f"step{k}", f"@keyframes step{k}{{0%,49.9%{{opacity:{1 - k}}}50%,100%{{opacity:{k}}}}}"
                      f".step{k}{{opacity:{1 - k};animation:step{k} .5s steps(1) infinite}}")
        self.css["road"].append("@keyframes walk{from{transform:translateX(90px)}to{transform:translateX(-250px)}}"
                                ".walk{animation:walk 51s steps(340) infinite}")
        walker = "".join(self.moving["road"][-2:])
        self.moving["road"][-2:] = [f'<g class="walk">{walker}</g>']
        # a truck with the last weeks of GitHub activity, in GitHub's own colours
        w = WEEKS * 3 + 3
        t, x, y = Layer(), (W - w - 20) // 2, 169
        side, edge = self.pick(("#ffffff", "#8b949e"), ("#0d1117", "#30363d"))
        greens = self.pick(["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
                           ["#1b222b", "#0e4429", "#006d32", "#26a641", "#39d353"])
        t.rect(x, y, w, 24, edge), t.rect(x + 1, y + 1, w - 2, 22, side)
        for i, week in enumerate(self.weeks[-WEEKS:]):
            for day in week["contributionDays"]:
                t.rect(x + 2 + i * 3, y + 2 + day["weekday"] * 3, 2, 2, greens[LEVELS.index(day["contributionLevel"])])
        t.rect(x, y + 24, w + 20, 2, "#23262f")
        red, deep, cab = c("#e0483a"), c("#a92f27"), x + w + 2
        t.rect(cab, y + 7, 12, 17, red), t.rect(cab + 12, y + 14, 6, 10, red), t.rect(cab, y + 20, 18, 4, deep)
        t.rect(cab + 5, y + 9, 7, 6, self.pick("#cfe6ef", "#ffe6ad")), t.rect(cab + 3, y + 9, 1, 11, deep)
        t.rect(cab + 17, y + 17, 1, 3, "#fff2b0"), t.rect(x, y + 20, 1, 3, "#ff5a4a")
        for wx in (x + 5, x + 12, x + 19, x + w - 9, cab + 9):
            t.sprite(wx, y + 23, [".kkkk.", "kkkkkk", "kkggkk", "kkggkk", "kkkkkk", ".kkkk."], {"k": ink, "g": "#8f95a3"})
        if self.night:
            road = c("#4a4e5c")
            for i in range(30):
                for j in range(-(i // 7), i // 6 + 2):
                    t.dot(cab + 18 + i, y + 18 + j + i // 8, mix(road, "#ffe6ad", .42 if i < 10 else .26 if i < 20 else .13))
        start, end = -(x + w + 50), W - x + 5  # from just off the left edge to just off the right one
        self.move("road", t, "truck", f"@keyframes truck{{from{{transform:translateX({start}px)}}to{{transform:translateX({end}px)}}}}"
                  f".truck{{animation:truck {(end - start) / 20:.1f}s steps({end - start}) infinite}}")


    # -- output

    def save(self, folder, names):
        strips = {
            "sky": (0, TOP, CORNER, SKY - TOP, "PETARJEF, AI developer and statistician"),
            "days": (CORNER, TOP, W - CORNER, SKY - TOP, "13 Days"),
            "hotel": (0, SKY, 80, CUT - SKY, "Python Hotel"),
            "cinema": (80, SKY, 80, CUT - SKY, "Movie Recommendation"),
            "chess": (160, SKY, 80, CUT - SKY, "White Knight"),
            "backpack": (240, SKY, 80, CUT - SKY, "Backpack Mod"),
            "road": (0, CUT, W, H - CUT, "A truck carrying my latest GitHub activity and a little Claude Code in a black suit and sunglasses"),
        }
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            x, y, w, h, title = strips[name]
            css = "".join(self.css[name]) + "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
            (folder / f"{name}.svg").write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w * 4}" height="{h * 4}" '
                f'shape-rendering="crispEdges"><title>{title}</title><style>{css}</style>'
                f'{self.base.svg(x, y, x + w, y + h)}{"".join(self.moving[name])}</svg>\n', encoding="utf-8")


if __name__ == "__main__":
    out, names, weeks = HERE, ["sky", "days", "hotel", "cinema", "chess", "backpack"], []
    if len(sys.argv) == 3:
        out, names = Path(sys.argv[2]), ["road"]
        user = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["data"]["user"]
        weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
        days = [d for week in weeks[-WEEKS:] for d in week["contributionDays"]]
        print(f"{sum(d['contributionCount'] for d in days)} contributions in {len(days)} days")
    for theme, night in (("day", False), ("night", True)):
        Street(night, weeks).save(out / theme, names)
        print(theme, {n: f"{(out / theme / f'{n}.svg').stat().st_size // 1024} KB" for n in names})
