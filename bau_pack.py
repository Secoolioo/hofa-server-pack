# Baut das Server-Texturepaket "Hofa-Server" (Minecraft 26.3, Paketformat 97).
# Inhalt (eigenes Design, keine Mod-Grafiken):
#  - Wegstein-Modell hofa:wegstein: Sockel aus Tiefenschiefer/Steinziegeln, Säule mit Runen, Kappe mit Kristall.
#    Runen und Kristall sind Graustufen und werden im Spiel über die Farbe aus custom_model_data eingefärbt
#    (tintindex 0) und leuchten selbst (light_emission 15).
#  - Schwebender Kristall hofa:wegstein_kristall (ebenfalls einfärbbar).
#  - Wegstein-Menü: eigene Schrift hofa:gui mit Hintergrund, Akzent (eingefärbt), leuchtenden Slot-Rahmen und
#    Abstandszeichen; das Plugin setzt sie im Fenstertitel zusammen.
#  - Tooltip-Stile hofa:wegstein_<farbe> mit Rahmen in der Wegstein-Farbe.
#  - Runenring hofa:wegstein_ring (kreist um die Säule), Lichtschein hofa:wegstein_schein (hinter dem Kristall),
#    einfarbiger Reise-Schleier \ue100 (seit HofaBots 1.13.1 unbenutzt).
#  - Wolkenbank \ue110/\ue111 (Paket v6): HofaBots 1.14.1 schiebt sie als Titel über den Bildschirm, während die Kamera
#    beim Reisen zum Ziel springt (Wolken-Wisch).
#  - Bildfilter der Kamerafahrt (HofaBots 1.14.0, wie der Charakterwechsel in GTA V): ersetzt post_effect/creeper, den der
#    Client anlegt, solange man als Zuschauer durch einen Creeper schaut, durch einen entsättigten, leicht kühlen Look.
# Aufruf: python3 bau_pack.py <client-jar> <zielordner>   -> <zielordner>/HofaServerPack.zip und SHA-1
import hashlib, io, json, math, os, random, sys, zipfile
from PIL import Image, ImageDraw, ImageFilter

JAR, ZIEL = sys.argv[1], sys.argv[2]
os.makedirs(ZIEL, exist_ok=True)

# Gleiche Schlüssel und Farben wie WegsteinFarbe.java im Plugin HofaBots.
FARBEN = {
    "tuerkis": 0x40E8FF, "himmelblau": 0x5AB4FF, "blau": 0x4A66FF, "indigo": 0x7C5CFF, "lila": 0xB05CFF,
    "magenta": 0xF050FF, "pink": 0xFF6EC7, "rot": 0xFF4848, "orange": 0xFF8C1A, "gold": 0xFFC21A,
    "gelb": 0xFFF04D, "limette": 0xA6FF3D, "gruen": 0x2EE06A, "mint": 0x4DFFC0, "weiss": 0xF4F8FF,
    "silber": 0xA9B4C2,
}
STANDARD = 0x78F5FF  # Runenfarbe von Paket v1/v2, für Wegstein-Items ohne eigene Farbe


def vanilla(pfad):
    with zipfile.ZipFile(JAR) as z:
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/{pfad}.png"))).convert("RGBA")


def vanilla_roh(pfad):
    with zipfile.ZipFile(JAR) as z:
        return z.read(f"assets/minecraft/textures/{pfad}")


def argb(rgb):
    """Farbe als vorzeichenbehaftete ARGB-Zahl mit voller Deckkraft (so stehen Tint-Standardwerte in Vanilla)."""
    wert = 0xFF000000 | rgb
    return wert - (1 << 32)


def png(bild):
    puffer = io.BytesIO()
    bild.save(puffer, "PNG")
    return puffer.getvalue()


def rune(zeichnen, x, y, rng, farbe, breite=4, hoehe=5):
    """Eine Rune aus drei Strichen in einem Kasten breite x hoehe ab (x, y)."""
    b, h = breite, hoehe
    striche = rng.sample([((0, 0), (b, 0)), ((0, 0), (0, h)), ((b, 0), (b, h)), ((0, h), (b, h)),
                          ((0, h // 2), (b, h // 2)), ((b // 2, 0), (b // 2, h)), ((0, 0), (b, h)), ((b, 0), (0, h))], 3)
    for (a, c), (e, f) in striche:
        zeichnen.line([(x + a, y + c), (x + e, y + f)], fill=farbe, width=1)


def runen_raster(farbe):
    """32x32, transparent: die Runen des Wegsteins in einer Farbe (Positionen wie in Paket v1/v2)."""
    rng = random.Random(7)
    bild = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    g = ImageDraw.Draw(bild)
    for zeile, y in enumerate((5, 13, 21)):
        for spalte, x in enumerate((6, 14, 22)):
            if (zeile + spalte) % 4 == 3:
                continue
            rune(g, x, y, rng, farbe)
    return bild


def stein_textur():
    """32x32: dunkle Steinplatte mit Rahmen und eingeritzten (dunklen) Runen; das Leuchten liegt in einer eigenen Ebene."""
    basis = vanilla("block/polished_deepslate").resize((32, 32), Image.NEAREST)
    basis = Image.blend(basis, Image.new("RGBA", (32, 32), (70, 72, 80, 255)), 0.25)
    rand = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(rand)
    d.rectangle([0, 0, 31, 31], outline=(40, 40, 46, 255))
    d.rectangle([1, 1, 30, 30], outline=(95, 97, 106, 255))
    basis.alpha_composite(rand)
    basis.alpha_composite(runen_raster((22, 22, 28, 255)))
    return basis


def glyphen_textur():
    """32x32, transparent: weiße Runen mit weichem Schein; wird im Spiel eingefärbt."""
    glyphen = runen_raster((255, 255, 255, 255))
    schein = glyphen.filter(ImageFilter.GaussianBlur(1.2))
    schein.putalpha(schein.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
    bild = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    bild.alpha_composite(schein)
    bild.alpha_composite(glyphen)
    return bild


def kristall_textur():
    """16x16: Amethyst in hellen Graustufen, damit die Farbe beim Einfärben kräftig bleibt."""
    grau = vanilla("block/amethyst_block").convert("L")
    grau = grau.point(lambda v: 150 + int(v * 105 / 255))
    return Image.merge("RGBA", (grau, grau, grau, Image.new("L", grau.size, 255)))


def quader(von, bis, textur, oben=None, unten=None, uv_seite=None):
    flaechen = {}
    for seite in ("north", "south", "east", "west"):
        flaechen[seite] = {"texture": f"#{textur}", **({"uv": uv_seite} if uv_seite else {})}
    flaechen["up"] = {"texture": f"#{oben or textur}"}
    flaechen["down"] = {"texture": f"#{unten or textur}"}
    return {"from": von, "to": bis, "faces": flaechen}


def leuchtend(element):
    """Element wird eingefärbt (tintindex 0), leuchtet selbst und bekommt keine Seitenschattierung."""
    for flaeche in element["faces"].values():
        flaeche["tintindex"] = 0
    element["light_emission"] = 15
    element["shade"] = False
    return element


def runen_band(von, bis):
    """Leuchtende Runen als eigene Hülle 0,25 px vor den Seiten eines Runen-Quaders (nur die vier Seiten)."""
    return leuchtend({"from": von, "to": bis,
                      "faces": {s: {"texture": "#glyphen", "uv": [0, 0, 16, 16]} for s in ("north", "south", "east", "west")}})


# --- Wegstein-Modell ---------------------------------------------------------------------------------------------
# Koordinaten in 1/16 Block; y 0..32 = zwei Blöcke (Minecraft erlaubt höchstens 32). Unterer Block umschließt das
# Leuchtfeuer mit mindestens 0,5 px Abstand: deckungsgleiche oder fast deckungsgleiche Flächen flackern (Z-Fighting).
elemente = [
    quader([-1.8, 0, -1.8], [17.8, 1.5, 17.8], "dunkel"),                      # Fußplatte (breiteste Stufe)
    quader([-1.2, 1.5, -1.2], [17.2, 3.5, 17.2], "ziegel"),                    # zweite Stufe
    quader([-0.5, 3.5, -0.5], [16.5, 13.5, 16.5], "runen", oben="glatt", uv_seite=[0, 0, 16, 16]),  # Sockel mit Runen
    runen_band([-0.75, 3.5, -0.75], [16.75, 13.5, 16.75]),                     # Leuchtende Runen am Sockel
    quader([-0.9, 13.5, -0.9], [16.9, 16.5, 16.9], "gemeisselt", oben="glatt"),  # Sockelkante (über der Leuchtfeuer-Oberseite)
    quader([1.5, 16.5, 1.5], [14.5, 18.5, 14.5], "dunkel"),                    # Säulenfuß
    quader([2.5, 18.5, 2.5], [13.5, 27, 13.5], "runen", oben="glatt", unten="glatt", uv_seite=[0, 0, 16, 16]),  # Runensäule
    runen_band([2.25, 18.5, 2.25], [13.75, 27, 13.75]),                        # Leuchtende Runen an der Säule
    quader([1, 27, 1], [15, 29, 15], "dunkel"),                                # Kappe
    quader([2.5, 29, 2.5], [13.5, 30.5, 13.5], "gemeisselt", oben="glatt"),    # Kappenstufe
    quader([5, 30.5, 5], [11, 31.5, 11], "dunkel"),                            # Krone
    leuchtend(quader([6.5, 31.5, 6.5], [9.5, 32, 9.5], "kristall")),           # Kristall
]
modell = {
    "textures": {"particle": "minecraft:block/stone_bricks", "dunkel": "minecraft:block/polished_deepslate",
                 "ziegel": "minecraft:block/stone_bricks", "gemeisselt": "minecraft:block/chiseled_stone_bricks",
                 "glatt": "minecraft:block/smooth_stone", "kristall": "hofa:block/wegstein_kristall",
                 "runen": "hofa:block/wegstein_runen", "glyphen": "hofa:block/wegstein_glyphen"},
    "elements": elemente,
    "display": {
        "gui": {"rotation": [30, 225, 0], "translation": [0, -3.5, 0], "scale": [0.42, 0.42, 0.42]},
        "ground": {"translation": [0, 1, 0], "scale": [0.3, 0.3, 0.3]},
        "fixed": {"translation": [0, -4, 0], "scale": [0.5, 0.5, 0.5]},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, -1, 2], "scale": [0.3, 0.3, 0.3]},
        "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, -2, 0], "scale": [0.3, 0.3, 0.3]},
        "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, -2, 0], "scale": [0.3, 0.3, 0.3]},
    },
}

# --- Schwebender Kristall: gestufter Doppelkegel, um 45 Grad gedreht ---------------------------------------------
kristall_elemente = []
for von, bis in (([7, 1, 7], [9, 3, 9]), ([6, 3, 6], [10, 5, 10]), ([5, 5, 5], [11, 10, 11]),
                 ([6, 10, 6], [10, 12, 10]), ([7, 12, 7], [9, 14, 9])):
    element = leuchtend(quader(von, bis, "k"))
    element["rotation"] = {"origin": [8, 8, 8], "axis": "y", "angle": 45}
    kristall_elemente.append(element)
kristall_modell = {
    "textures": {"particle": "hofa:block/wegstein_kristall", "k": "hofa:block/wegstein_kristall"},
    "elements": kristall_elemente,
    "display": {
        "gui": {"rotation": [20, 0, 0], "translation": [0, 0.5, 0], "scale": [1, 1, 1]},
        "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
        "fixed": {"scale": [0.8, 0.8, 0.8]},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2, 1], "scale": [0.4, 0.4, 0.4]},
        "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
        "firstperson_lefthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
    },
}


def ring_textur():
    """16x16, transparent: vier weiße Runen mit Schein (je ein 8x8-Viertel) für den Runenring."""
    rng = random.Random(23)
    glyphen = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    g = ImageDraw.Draw(glyphen)
    for qx in (0, 8):
        for qy in (0, 8):
            rune(g, qx + 2, qy + 1, rng, (255, 255, 255, 255), 4, 4)
    schein = glyphen.filter(ImageFilter.GaussianBlur(0.8))
    schein.putalpha(schein.getchannel("A").point(lambda v: min(200, int(v * 2))))
    bild = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    bild.alpha_composite(schein)
    bild.alpha_composite(glyphen)
    return bild


BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def schein_textur(n=64):
    """n x n: weicher, runder Lichtschein (weiß, nach außen durchsichtig); wird eingefärbt.
    Der Client verwirft Texel mit Alpha < 0,1 (item.fsh, ALPHA_CUTOUT 0.1). Deshalb ist der schwache Rand
    ein Punktmuster aus Alpha 26, dessen Mittelwert dem Verlauf folgt."""
    bild = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = bild.load()
    m = n / 2
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - (m - 0.5), y - (m - 0.5)) / m
            if r < 1:
                a = 120 * (1 - r) ** 2
                if a < 26:
                    a = 26 if a / 26 * 16 > BAYER4[y % 4][x % 4] + 0.5 else 0
                if a:
                    px[x, y] = (255, 255, 255, int(a))
    return bild


# --- Runenring: acht leuchtende Runenplatten im Kreis (Radius 11 px), kreist um die Säule ---------------------------
def platte(von, bis, uv, drehen):
    element = leuchtend({"from": von, "to": bis, "faces": {
        s: {"texture": "#r", "uv": uv if s in ("north", "south", "east", "west") else [uv[0], uv[1], uv[0] + 1, uv[1] + 1]}
        for s in ("north", "south", "east", "west", "up", "down")}})
    if drehen:
        element["rotation"] = {"origin": [8, 8, 8], "axis": "y", "angle": 45}
    return element


ring_elemente = []
for i, (von, bis) in enumerate((([6, 6.5, -3.25], [10, 9.5, -2.75]), ([6, 6.5, 18.75], [10, 9.5, 19.25]),
                                ([18.75, 6.5, 6], [19.25, 9.5, 10]), ([-3.25, 6.5, 6], [-2.75, 9.5, 10]))):
    for drehen in (False, True):
        q = (i * 2 + drehen) % 4
        ring_elemente.append(platte(von, bis, [8 * (q % 2), 8 * (q // 2), 8 * (q % 2) + 8, 8 * (q // 2) + 6], drehen))
ring_modell = {"textures": {"particle": "hofa:block/wegstein_ring", "r": "hofa:block/wegstein_ring"},
               "elements": ring_elemente}

# --- Lichtschein hinter dem Kristall: eine Fläche, die sich per Billboard zur Kamera dreht ---------------------------
schein_modell = {"textures": {"particle": "hofa:block/wegstein_schein", "s": "hofa:block/wegstein_schein"},
                 "elements": [leuchtend({"from": [0, 0, 8], "to": [16, 16, 8], "faces": {
                     "north": {"texture": "#s", "uv": [0, 0, 16, 16]}, "south": {"texture": "#s", "uv": [0, 0, 16, 16]}}})]}


def item_definition(modell_id):
    return {"model": {"type": "minecraft:model", "model": modell_id,
                      "tints": [{"type": "minecraft:custom_model_data", "index": 0, "default": argb(STANDARD)}]}}


# --- Wegstein-Menü (Schrift hofa:gui) -----------------------------------------------------------------------------
# Kisten-Fenster mit 6 Reihen: Titel bei (8, 6), Slot (Reihe r, Spalte c) mit Rahmen ab (7 + 18c, 17 + 18r); darunter
# das Spieler-Inventar (Rahmen ab (7 + 18c, 138 + 18k), Schnellleiste ab y 196) und die Beschriftung "Inventar" bei (8, 128).
# Bitmap-Zeichen: Oberkante = Titel-y + 7 - ascent; ascent darf nie größer als height sein, sonst lädt die Schrift nicht.
# Schriftatlas ist 256x256 -> jedes Bild kleiner als 256 px. Breite eines Zeichens = letzte nicht transparente Spalte,
# deshalb steht in der letzten Spalte immer ein (fast unsichtbares) Pixel; Vorschub = Breite + 1.
GUI_B, GUI_H, OBEN = 176, 221, 125  # ganzes Fenster; OBEN = Titelzeile + 6 Slot-Reihen


def vanilla_fenster():
    """Das Kistenfenster so, wie Vanilla es aus generic_54 zusammensetzt (oben 125 Zeilen, unten ab Zeile 126)."""
    g = vanilla("gui/container/generic_54")
    f = Image.new("RGBA", (GUI_B, GUI_H), (0, 0, 0, 0))
    f.paste(g.crop((0, 0, GUI_B, OBEN)), (0, 0))
    f.paste(g.crop((0, 126, GUI_B, 222)), (0, OBEN))
    assert f.getpixel((7, 138))[:3] == (55, 55, 55) and f.getpixel((7, 196))[:3] == (55, 55, 55), "Inventar-Slots verschoben"
    return f


def mulde(d, x, y, fuellung):
    """Eingelassener Slot 18x18 ab (x, y): dunkle Kante oben/links, helle unten/rechts."""
    d.rectangle([x, y, x + 17, y + 17], fill=fuellung)
    d.line([(x, y), (x + 17, y)], fill=(8, 6, 12, 255))
    d.line([(x, y), (x, y + 17)], fill=(8, 6, 12, 255))
    d.line([(x + 1, y + 17), (x + 17, y + 17)], fill=(52, 45, 74, 255))
    d.line([(x + 17, y + 1), (x + 17, y + 17)], fill=(52, 45, 74, 255))


def gui_hintergrund():
    maske = vanilla_fenster().getchannel("A")
    rng = random.Random(11)
    bild = Image.new("RGBA", (GUI_B, GUI_H))
    px = bild.load()
    for y in range(GUI_H):
        if y < OBEN:
            t = y / (OBEN - 1)
            r, g, b = 34 - 12 * t, 28 - 10 * t, 50 - 18 * t
        else:
            t = (y - OBEN) / (GUI_H - OBEN)
            r, g, b = 27 - 8 * t, 23 - 7 * t, 40 - 12 * t
        for x in range(GUI_B):
            n = rng.randint(-2, 2)
            px[x, y] = (int(r) + n, int(g) + n, int(b) + n, 255)
    d = ImageDraw.Draw(bild)
    d.rectangle([3, 3, GUI_B - 4, 15], fill=(42, 35, 62, 255))                  # Titelleiste
    d.line([(3, 16), (GUI_B - 4, 16)], fill=(12, 10, 18, 255))
    for x0 in (7, 151):                                                          # Runensäulen in Spalte 0 und 8
        d.rectangle([x0, 35, x0 + 17, 106], fill=(22, 18, 34, 255), outline=(9, 7, 14, 255))
        d.line([(x0 + 1, 36), (x0 + 16, 36)], fill=(54, 46, 78, 255))
        rng2 = random.Random(x0)
        for y in (40, 57, 74, 91):
            rune(d, x0 + 6, y, rng2, (12, 10, 18, 255), 5, 7)
    for r in range(1, 5):                                                        # leere Ziel-Plätze (7x4)
        for c in range(1, 8):
            mulde(d, 7 + 18 * c, 17 + 18 * r, (25, 21, 37, 255))
    d.rectangle([3, 106, GUI_B - 4, OBEN - 1], fill=(15, 12, 23, 255))         # Knopfleiste
    d.line([(3, 105), (GUI_B - 4, 105)], fill=(10, 8, 15, 255))
    d.line([(2, OBEN - 1), (GUI_B - 3, OBEN - 1)], fill=(7, 6, 11, 255))      # Fuge zum Inventar
    # Messingschild hinter der Vanilla-Beschriftung "Inventar" (dunkelgrau bei (8, 128), auf dunklem Grund unlesbar)
    for y in range(126, 138):
        t = (y - 126) / 11
        d.line([(5, y), (66, y)], fill=(int(214 - 66 * t), int(176 - 62 * t), int(94 - 46 * t), 255))
    d.rectangle([5, 126, 66, 137], outline=(58, 40, 14, 255))
    d.line([(6, 127), (65, 127)], fill=(246, 218, 150, 255))
    for x, y in ((7, 129), (64, 129), (7, 135), (64, 135)):
        d.point((x, y), fill=(96, 70, 26, 255))
    for k in range(3):                                                           # Spieler-Inventar
        for c in range(9):
            mulde(d, 7 + 18 * c, 138 + 18 * k, (33, 28, 47, 255))
    for c in range(9):                                                           # Schnellleiste
        mulde(d, 7 + 18 * c, 196, (36, 30, 52, 255))
    # Rand: dunkle Außenlinie entlang der Vanilla-Form, innen Lichtkante oben/links, Schatten rechts/unten
    m = maske.load()
    for y in range(GUI_H):
        for x in range(GUI_B):
            if not m[x, y]:
                continue
            if any(not (0 <= x + dx < GUI_B and 0 <= y + dy < GUI_H) or not m[x + dx, y + dy]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (6, 5, 10, 255)
    d.line([(1, 2), (1, GUI_H - 4)], fill=(60, 50, 86, 255))
    d.line([(2, 1), (GUI_B - 3, 1)], fill=(60, 50, 86, 255))
    d.line([(GUI_B - 2, 2), (GUI_B - 2, GUI_H - 3)], fill=(10, 8, 15, 255))
    d.line([(3, GUI_H - 2), (GUI_B - 3, GUI_H - 2)], fill=(10, 8, 15, 255))
    bild.putalpha(maske)
    return bild


def raute(d, cx, cy, r, farbe):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=farbe)


def gui_akzent():
    """Weiß auf transparent; das Plugin färbt es in der Farbe des Wegsteins, an dem man steht."""
    linien = Image.new("RGBA", (GUI_B, GUI_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(linien)
    w = (255, 255, 255)
    d.line([(4, 16), (GUI_B - 5, 16)], fill=w + (210,))                        # unter der Titelleiste
    d.line([(4, 105), (GUI_B - 5, 105)], fill=w + (150,))                      # über der Knopfleiste
    d.line([(3, 3), (3, 104)], fill=w + (60,))
    d.line([(GUI_B - 4, 3), (GUI_B - 4, 104)], fill=w + (60,))
    raute(d, 88, 16, 2, w + (255,))
    raute(d, 6, 9, 2, w + (230,))
    raute(d, GUI_B - 7, 9, 2, w + (230,))
    for x0 in (7, 151):
        d.line([(x0 + 2, 38), (x0 + 2, 103)], fill=w + (70,))
        d.line([(x0 + 15, 38), (x0 + 15, 103)], fill=w + (70,))
        rng2 = random.Random(x0)
        for y in (40, 57, 74, 91):
            rune(d, x0 + 6, y, rng2, w + (255,), 5, 7)
    # Flügel links und rechts vom Wegstein, an dem man steht (Reihe 0, Slot 4 = x 79..96, Mitte y 26)
    for spiegel in (False, True):
        def x(v):
            return GUI_B - 1 - v if spiegel else v
        d.line([(x(18), 26), (x(74), 26)], fill=w + (200,))
        d.line([(x(38), 23), (x(70), 23)], fill=w + (110,))
        d.line([(x(38), 29), (x(70), 29)], fill=w + (110,))
        raute(d, x(18), 26, 2, w + (255,))
        raute(d, x(36), 26, 2, w + (255,))
        d.polygon([(x(71), 22), (x(75), 26), (x(71), 30)], fill=w + (235,))
    d.line([(4, OBEN), (GUI_B - 5, OBEN)], fill=w + (150,))                    # Kante zum Inventar
    raute(d, 88, OBEN, 2, w + (230,))
    schein = linien.filter(ImageFilter.GaussianBlur(1.4))
    schein.putalpha(schein.getchannel("A").point(lambda v: min(150, int(v * 1.3))))
    bild = Image.new("RGBA", (GUI_B, GUI_H), (0, 0, 0, 0))
    bild.alpha_composite(schein)
    bild.alpha_composite(linien)
    bild.putpixel((GUI_B - 1, 60), (255, 255, 255, 8))  # Breitenmarke (unter der Sichtbarkeitsgrenze 0,1)
    return bild


def gui_platz():
    """Slot-Rahmen 18x18 in doppelter Auflösung: heller Rand, nach innen abklingendes Leuchten, dunkle Mitte."""
    bild = Image.new("RGBA", (36, 36), (0, 0, 0, 0))
    px = bild.load()
    for y in range(36):
        for x in range(36):
            rand = min(x, y, 35 - x, 35 - y)
            if rand < 2:
                if (x < 2 or x > 33) and (y < 2 or y > 33):
                    continue  # abgerundete Ecke
                px[x, y] = (255, 255, 255, 255)
            else:
                schein = max(0.0, 1 - (rand - 2) / 7)
                v = int(30 + 200 * schein * schein)
                px[x, y] = (v, v, v, int(220 + 35 * schein))
    return bild


def gui_stern():
    """Favoriten-Stern 7x7 in doppelter Auflösung, sitzt auf der oberen rechten Ecke des Slot-Rahmens (ragt nur wenig
    unter das Item, das über dem Titel gezeichnet wird); weiß mit dunkler Kante, wird gold gefärbt."""
    gross = Image.new("RGBA", (112, 112), (0, 0, 0, 0))
    d = ImageDraw.Draw(gross)
    punkte = []
    for i in range(10):
        r = 52 if i % 2 == 0 else 22
        a = -math.pi / 2 + i * math.pi / 5
        punkte.append((56 + r * math.cos(a), 60 + r * math.sin(a)))
    d.polygon(punkte, fill=(255, 255, 255, 255), outline=(40, 30, 10, 255), width=8)
    bild = gross.resize((14, 14), Image.LANCZOS)
    bild.putpixel((13, 13), (255, 255, 255, max(8, bild.getpixel((13, 13))[3])))  # Breite sicher 14
    return bild


def gui_zier():
    """Raute 7x7 als Zierzeichen links und rechts vom Titel (Breite bekannt, anders als bei ✦ aus der Unifont)."""
    bild = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
    d = ImageDraw.Draw(bild)
    raute(d, 3, 3, 3, (255, 255, 255, 255))
    d.point((3, 3), fill=(255, 255, 255, 255))
    return bild


def schleier():
    """Reise-Übergang: einfarbige Fläche (wird in der Zielfarbe eingefärbt), als Titel über den ganzen Bildschirm.
    Eine Fläche ohne Verlauf, weil die Schrift ohne Glättung vergrößert wird (ein Verlauf würde grob gerastert)."""
    return Image.new("RGBA", (16, 9), (150, 150, 150, 255))


WOLKE_H = 300  # Wolkenbank-Hälfte 256x128 -> 600 breit; zusammen 1200x300 Titel-Einheiten (deckt auch 4K bei GUI-Größe 2)


def wolkenbank():
    """Wolkenwand für den Wisch der Kamerafahrt (HofaBots schiebt sie als Titel über den Bildschirm, während die Kamera
    zum Ziel springt): Minecraft-artige Blockwolke, in der Mitte geschlossen (deckt den Sprung ganz ab), linke und rechte
    Kante aus runden Bäuschen mit losen Fetzen davor; oben Licht, unten Schatten. Ober- und Unterkante liegen bei üblichen
    GUI-Größen außerhalb des Bildschirms. Liefert die linke und rechte Hälfte (je 256x128)."""
    rng = random.Random(26)
    sp, ze, zelle = 64, 16, 8  # 64x16 Zellen à 8x8 px = 512x128
    # Jede Zeile von der äußersten linken bis zur äußersten rechten Bausch-Kante füllen: so gibt es im Inneren keine
    # Löcher oder Spalten, durch die beim Sprung die Welt durchscheinen könnte
    links_kante = [18.0] * ze
    rechts_kante = [sp - 18.0] * ze

    def bausch(cx, cy, r, seite):
        for y in range(ze):
            dy = (y + 0.5 - cy) * 1.15
            if dy * dy < r * r:
                breite = math.sqrt(r * r - dy * dy)
                if seite == 1:
                    links_kante[y] = min(links_kante[y], cx - breite)
                else:
                    rechts_kante[y] = max(rechts_kante[y], cx + breite)

    fetzen = []
    for seite in (1, -1):  # linke Kante (1) und gespiegelt die rechte (-1)
        def spalte(c):
            return c if seite == 1 else sp - c
        for i in range(6):  # große, runde Bäusche übereinander bilden die gewellte Vorderkante
            bausch(spalte(rng.uniform(10.0, 15.0)), 1.0 + i * 2.8 + rng.uniform(-0.6, 0.6), rng.uniform(4.2, 6.2), seite)
        for _ in range(3):  # kleinere Bäusche davor
            bausch(spalte(rng.uniform(6.0, 9.5)), rng.uniform(3.0, 13.0), rng.uniform(2.2, 3.4), seite)
        for _ in range(3):  # lose Fetzen vor der Kante
            fetzen.append((spalte(rng.uniform(1.5, 4.0)), rng.uniform(3.0, 13.0), rng.uniform(1.0, 1.7)))
    voll = [[links_kante[y] <= x + 0.5 <= rechts_kante[y] for x in range(sp)] for y in range(ze)]
    for cx, cy, r in fetzen:
        for y in range(ze):
            for x in range(sp):
                if (x + 0.5 - cx) ** 2 + ((y + 0.5 - cy) * 1.15) ** 2 <= r * r:
                    voll[y][x] = True
    bild = Image.new("RGBA", (sp * zelle, ze * zelle), (0, 0, 0, 0))
    d = ImageDraw.Draw(bild)
    for y in range(ze):
        for x in range(sp):
            if not voll[y][x]:
                continue
            oben = y > 0 and not voll[y - 1][x]
            unten = y < ze - 1 and not voll[y + 1][x]
            rand = (x > 0 and not voll[y][x - 1]) or (x < sp - 1 and not voll[y][x + 1])
            hell = 252 - int(26 * y / (ze - 1))  # oben weiß, unten grauer
            if oben:
                hell = 255
            elif unten:
                hell -= 30
            elif rand:
                hell -= 10
            deckung = 236 if rand or oben or unten else 255
            d.rectangle([x * zelle, y * zelle, x * zelle + zelle - 1, y * zelle + zelle - 1],
                        fill=(hell, hell, min(255, hell + 6), deckung))
    links, rechts = bild.crop((0, 0, 256, 128)), bild.crop((256, 0, 512, 128))
    for haelfte in (links, rechts):
        haelfte.putpixel((255, 127), (255, 255, 255, 8))  # Breite = letzte nicht transparente Spalte
    return links, rechts


# Abstände: .. nach links (1, 2, 4, ... 256 px), .. nach rechts
ABSTAENDE = {}
for i in range(9):
    ABSTAENDE[chr(0xF801 + i)] = -(1 << i)
    ABSTAENDE[chr(0xF821 + i)] = 1 << i
SCHLEIER_H = 640  # Titel werden 4-fach gezeichnet, Text bei y = -10: 640 hoch deckt ±1280 GUI-Pixel um die Bildmitte
schrift = {"providers": [
    {"type": "space", "advances": ABSTAENDE},
    {"type": "bitmap", "file": "hofa:font/gui_hintergrund.png", "height": GUI_H, "ascent": 13, "chars": [""]},
    {"type": "bitmap", "file": "hofa:font/gui_akzent.png", "height": GUI_H, "ascent": 13, "chars": [""]},
    {"type": "bitmap", "file": "hofa:font/gui_zier.png", "height": 7, "ascent": 7, "chars": [""]},
    {"type": "bitmap", "file": "hofa:font/schleier.png", "height": SCHLEIER_H, "ascent": SCHLEIER_H // 2 - 3, "chars": [""]},
    # Wolkenbank (links \ue110, rechts \ue111), senkrecht mittig: Oberkante = -10 + 7 - ascent = -WOLKE_H / 2
    {"type": "bitmap", "file": "hofa:font/wolke_links.png", "height": WOLKE_H, "ascent": WOLKE_H // 2 - 3, "chars": ["\ue110"]},
    {"type": "bitmap", "file": "hofa:font/wolke_rechts.png", "height": WOLKE_H, "ascent": WOLKE_H // 2 - 3, "chars": ["\ue111"]},
] + [
    # Slot-Rahmen für Reihe r: Oberkante 17 + 18r, also ascent 7 - (17 + 18r - 6)
    {"type": "bitmap", "file": "hofa:font/gui_platz.png", "height": 18, "ascent": -4 - 18 * r, "chars": [chr(0xE010 + r)]}
    for r in range(6)
] + [
    # Favoriten-Stern für Reihe r: Oberkante 14 + 18r (3 px über der Slot-Oberkante), x = Rahmen + 14
    {"type": "bitmap", "file": "hofa:font/gui_stern.png", "height": 7, "ascent": -1 - 18 * r, "chars": [chr(0xE020 + r)]}
    for r in range(6)
]}


def tooltip_rahmen(rgb):
    """Vanilla-Rahmen (lila Verlauf) in die Wegstein-Farbe umgefärbt; Helligkeit aus dem Blaukanal."""
    rahmen = vanilla("gui/sprites/tooltip/frame")
    px = rahmen.load()
    r0, g0, b0 = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
    for y in range(rahmen.height):
        for x in range(rahmen.width):
            r, g, b, a = px[x, y]
            if a:
                f = b / 255
                px[x, y] = (int(r0 * f), int(g0 * f), int(b0 * f), a)
    return rahmen


def tooltip_regenbogen():
    rahmen = vanilla("gui/sprites/tooltip/frame")
    px = rahmen.load()
    for y in range(rahmen.height):
        for x in range(rahmen.width):
            r, g, b, a = px[x, y]
            if a:
                f = b / 255
                h = ((x + y) / (rahmen.width + rahmen.height)) * 6
                k = lambda n: max(0.0, min(1.0, abs((h + n) % 6 - 3) - 1))
                px[x, y] = (int(255 * k(0) * f), int(255 * k(4) * f), int(255 * k(2) * f), a)
    return rahmen


def kamera_filter():
    """post_effect/creeper als Graufilter. color_convolve rechnet erst die Matrix, dann Sättigung x1,8 (fest im Shader):
    Matrix mit Sättigung s/1,8 ergibt am Ende s. Graugewichte wie im Shader (0,3 / 0,59 / 0,11)."""
    s = 0.2 / 1.8
    grau = (0.3, 0.59, 0.11)
    zeilen = [[round((1 - s) * grau[j] + (s if i == j else 0), 4) for j in range(3)] for i in range(3)]
    return {"targets": {"swap": {}}, "passes": [
        {"vertex_shader": "minecraft:core/screenquad", "fragment_shader": "minecraft:post/color_convolve",
         "inputs": [{"sampler_name": "In", "target": "minecraft:main"}], "output": "swap",
         "uniforms": {"ColorConfig": [{"name": n, "type": "vec3", "value": z}
                                      for n, z in zip(("RedMatrix", "GreenMatrix", "BlueMatrix"), zeilen)]}},
        {"vertex_shader": "minecraft:core/screenquad", "fragment_shader": "minecraft:post/blit",
         "inputs": [{"sampler_name": "In", "target": "swap"}], "output": "minecraft:main",
         "uniforms": {"BlitConfig": [{"name": "ColorModulate", "type": "vec4", "value": [0.97, 0.99, 1.04, 1.0]}]}},
    ]}


dateien = {
    "assets/minecraft/post_effect/creeper.json": json.dumps(kamera_filter(), indent=1).encode(),
    "pack.mcmeta": json.dumps({"pack": {"description": "Hofa-Server: Wegsteine", "min_format": 97, "max_format": 97}},
                              ensure_ascii=False, indent=1).encode(),
    "assets/hofa/items/wegstein.json": json.dumps(item_definition("hofa:item/wegstein")).encode(),
    "assets/hofa/items/wegstein_kristall.json": json.dumps(item_definition("hofa:item/wegstein_kristall")).encode(),
    "assets/hofa/models/item/wegstein.json": json.dumps(modell, indent=1).encode(),
    "assets/hofa/models/item/wegstein_kristall.json": json.dumps(kristall_modell, indent=1).encode(),
    "assets/hofa/textures/block/wegstein_runen.png": png(stein_textur()),
    "assets/hofa/textures/block/wegstein_glyphen.png": png(glyphen_textur()),
    "assets/hofa/textures/block/wegstein_kristall.png": png(kristall_textur()),
    "assets/hofa/items/wegstein_ring.json": json.dumps(item_definition("hofa:item/wegstein_ring")).encode(),
    "assets/hofa/items/wegstein_schein.json": json.dumps(item_definition("hofa:item/wegstein_schein")).encode(),
    "assets/hofa/models/item/wegstein_ring.json": json.dumps(ring_modell, indent=1).encode(),
    "assets/hofa/models/item/wegstein_schein.json": json.dumps(schein_modell, indent=1).encode(),
    "assets/hofa/textures/block/wegstein_ring.png": png(ring_textur()),
    "assets/hofa/textures/block/wegstein_schein.png": png(schein_textur()),
    "assets/hofa/font/gui.json": json.dumps(schrift, indent=1).encode(),
    "assets/hofa/textures/font/gui_hintergrund.png": png(gui_hintergrund()),
    "assets/hofa/textures/font/gui_akzent.png": png(gui_akzent()),
    "assets/hofa/textures/font/gui_platz.png": png(gui_platz()),
    "assets/hofa/textures/font/gui_stern.png": png(gui_stern()),
    "assets/hofa/textures/font/gui_zier.png": png(gui_zier()),
    "assets/hofa/textures/font/schleier.png": png(schleier()),
    "assets/hofa/textures/font/wolke_links.png": png(wolkenbank()[0]),
    "assets/hofa/textures/font/wolke_rechts.png": png(wolkenbank()[1]),
}
tooltip = "assets/hofa/textures/gui/sprites/tooltip/"
for name, rahmen in [(k, tooltip_rahmen(v)) for k, v in FARBEN.items()] + [("regenbogen", tooltip_regenbogen())]:
    dateien[f"{tooltip}wegstein_{name}_frame.png"] = png(rahmen)
    dateien[f"{tooltip}wegstein_{name}_frame.png.mcmeta"] = vanilla_roh("gui/sprites/tooltip/frame.png.mcmeta")
    dateien[f"{tooltip}wegstein_{name}_background.png"] = vanilla_roh("gui/sprites/tooltip/background.png")
    dateien[f"{tooltip}wegstein_{name}_background.png.mcmeta"] = vanilla_roh("gui/sprites/tooltip/background.png.mcmeta")


def vorschau():
    """Menü wie im Spiel zusammengesetzt (Hintergrund, Akzent gold, Slots in Farben, Sterne), 4-fach vergrößert."""
    fenster = vanilla_fenster()
    fenster.alpha_composite(gui_hintergrund())

    def gefaerbt(bild, rgb):
        r0, g0, b0 = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
        r, g, b, a = bild.split()
        return Image.merge("RGBA", (r.point(lambda v: v * r0 // 255), g.point(lambda v: v * g0 // 255),
                                    b.point(lambda v: v * b0 // 255), a))
    fenster.alpha_composite(gefaerbt(gui_akzent(), FARBEN["gold"]))
    platz = gui_platz().resize((18, 18), Image.LANCZOS)
    stern = gui_stern().resize((7, 7), Image.LANCZOS)
    belegt = [(0, 4, FARBEN["gold"])] + [(1 + i // 7, 1 + i % 7, list(FARBEN.values())[i]) for i in range(9)] \
        + [(5, c, 0x8C86A6) for c in (1, 3, 5, 7)]
    for r, c, rgb in belegt:
        fenster.alpha_composite(gefaerbt(platz, rgb), (7 + 18 * c, 17 + 18 * r))
    for r, c in ((1, 1), (1, 3)):
        fenster.alpha_composite(gefaerbt(stern, 0xFFD34D), (7 + 18 * c + 14, 14 + 18 * r))
    zier = gefaerbt(gui_zier(), FARBEN["gold"])
    fenster.alpha_composite(zier, (60, 6))
    fenster.alpha_composite(zier, (110, 6))
    return fenster.resize((GUI_B * 4, GUI_H * 4), Image.NEAREST)


vorschau().save(os.path.join(ZIEL, "vorschau_menue.png"))
glyphen_textur().resize((256, 256), Image.NEAREST).save(os.path.join(ZIEL, "vorschau_runen.png"))
ring_textur().resize((256, 256), Image.NEAREST).save(os.path.join(ZIEL, "vorschau_ring.png"))
l, r = wolkenbank()
wisch = Image.new("RGBA", (512, 128), (70, 110, 160, 255))
wisch.alpha_composite(l, (0, 0))
wisch.alpha_composite(r, (256, 0))
wisch.resize((1024, 256), Image.NEAREST).save(os.path.join(ZIEL, "vorschau_wolke.png"))

ziel = os.path.join(ZIEL, "HofaServerPack.zip")
with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(dateien):
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # feste Zeit -> reproduzierbarer Hash
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, dateien[name])
sha1 = hashlib.sha1(open(ziel, "rb").read()).hexdigest()
open(os.path.join(ZIEL, "HofaServerPack.sha1"), "w").write(sha1 + "\n")
print(ziel, os.path.getsize(ziel), "Bytes, SHA-1", sha1)
