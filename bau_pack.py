# Baut das Server-Texturepaket "Hofa-Server" (Minecraft 26.3, Paketformat 97).
# Inhalt (eigenes Design, keine Mod-Grafiken):
#  - Wegstein-Modell hofa:wegstein: Sockel aus Tiefenschiefer/Steinziegeln, Säule mit Runen, Kappe mit Kristall.
#    Runen und Kristall sind Graustufen und werden im Spiel über die Farbe aus custom_model_data eingefärbt
#    (tintindex 0) und leuchten selbst (light_emission 15).
#  - Schwebender Kristall hofa:wegstein_kristall (ebenfalls einfärbbar).
#  - Wegstein-Menü: eigene Schrift hofa:gui mit Hintergrund, Akzent (eingefärbt), leuchtenden Slot-Rahmen und
#    Abstandszeichen; das Plugin setzt sie im Fenstertitel zusammen.
#  - Tooltip-Stile hofa:wegstein_<farbe> mit Rahmen in der Wegstein-Farbe.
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


def item_definition(modell_id):
    return {"model": {"type": "minecraft:model", "model": modell_id,
                      "tints": [{"type": "minecraft:custom_model_data", "index": 0, "default": argb(STANDARD)}]}}


# --- Wegstein-Menü (Schrift hofa:gui) -----------------------------------------------------------------------------
# Kisten-Fenster mit 6 Reihen: Titel bei (8, 6), Slot (Reihe r, Spalte c) mit Rahmen ab (7 + 18c, 17 + 18r).
# Bitmap-Zeichen: Oberkante = Titel-y + 7 - ascent; ascent darf nie größer als height sein, sonst lädt die Schrift nicht.
# Schriftatlas ist 256x256 -> jedes Bild kleiner als 256 px. Breite eines Zeichens = letzte nicht transparente Spalte,
# deshalb steht in der letzten Spalte immer ein (fast unsichtbares) Pixel; Vorschub = Breite + 1.
GUI_B, GUI_H = 176, 125  # oberer Teil des Kistenfensters (Titelzeile + 6 Slot-Reihen), darunter bleibt das Inventar Vanilla


def gui_hintergrund():
    maske = vanilla("gui/container/generic_54").crop((0, 0, GUI_B, GUI_H)).getchannel("A")
    rng = random.Random(11)
    bild = Image.new("RGBA", (GUI_B, GUI_H))
    px = bild.load()
    for y in range(GUI_H):
        t = y / (GUI_H - 1)
        r, g, b = 34 - 12 * t, 28 - 10 * t, 50 - 18 * t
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
    d.rectangle([3, 106, GUI_B - 4, GUI_H - 1], fill=(15, 12, 23, 255))         # Knopfleiste
    d.line([(3, 105), (GUI_B - 4, 105)], fill=(10, 8, 15, 255))
    # Rand: dunkle Außenlinie entlang der Vanilla-Form, innen Lichtkante oben/links, Schatten rechts
    m = maske.load()
    for y in range(GUI_H):
        for x in range(GUI_B):
            if not m[x, y]:
                continue
            aussen = any(not (0 <= x + dx < GUI_B) or (0 <= y + dy < GUI_H and not m[x + dx, y + dy]) or y + dy < 0
                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if aussen:
                px[x, y] = (6, 5, 10, 255)
    d.line([(1, 2), (1, GUI_H - 1)], fill=(60, 50, 86, 255))
    d.line([(2, 1), (GUI_B - 3, 1)], fill=(60, 50, 86, 255))
    d.line([(GUI_B - 2, 2), (GUI_B - 2, GUI_H - 1)], fill=(10, 8, 15, 255))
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


# Abstände: .. nach links (1, 2, 4, ... 256 px), .. nach rechts
ABSTAENDE = {}
for i in range(9):
    ABSTAENDE[chr(0xF801 + i)] = -(1 << i)
    ABSTAENDE[chr(0xF821 + i)] = 1 << i
schrift = {"providers": [
    {"type": "space", "advances": ABSTAENDE},
    {"type": "bitmap", "file": "hofa:font/gui_hintergrund.png", "height": GUI_H, "ascent": 13, "chars": [""]},
    {"type": "bitmap", "file": "hofa:font/gui_akzent.png", "height": GUI_H, "ascent": 13, "chars": [""]},
] + [
    # Slot-Rahmen für Reihe r: Oberkante 17 + 18r, also ascent 7 - (17 + 18r - 6)
    {"type": "bitmap", "file": "hofa:font/gui_platz.png", "height": 18, "ascent": -4 - 18 * r, "chars": [chr(0xE010 + r)]}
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


dateien = {
    "pack.mcmeta": json.dumps({"pack": {"description": "Hofa-Server: Wegsteine", "min_format": 97, "max_format": 97}},
                              ensure_ascii=False, indent=1).encode(),
    "assets/hofa/items/wegstein.json": json.dumps(item_definition("hofa:item/wegstein")).encode(),
    "assets/hofa/items/wegstein_kristall.json": json.dumps(item_definition("hofa:item/wegstein_kristall")).encode(),
    "assets/hofa/models/item/wegstein.json": json.dumps(modell, indent=1).encode(),
    "assets/hofa/models/item/wegstein_kristall.json": json.dumps(kristall_modell, indent=1).encode(),
    "assets/hofa/textures/block/wegstein_runen.png": png(stein_textur()),
    "assets/hofa/textures/block/wegstein_glyphen.png": png(glyphen_textur()),
    "assets/hofa/textures/block/wegstein_kristall.png": png(kristall_textur()),
    "assets/hofa/font/gui.json": json.dumps(schrift, indent=1).encode(),
    "assets/hofa/textures/font/gui_hintergrund.png": png(gui_hintergrund()),
    "assets/hofa/textures/font/gui_akzent.png": png(gui_akzent()),
    "assets/hofa/textures/font/gui_platz.png": png(gui_platz()),
}
tooltip = "assets/hofa/textures/gui/sprites/tooltip/"
for name, rahmen in [(k, tooltip_rahmen(v)) for k, v in FARBEN.items()] + [("regenbogen", tooltip_regenbogen())]:
    dateien[f"{tooltip}wegstein_{name}_frame.png"] = png(rahmen)
    dateien[f"{tooltip}wegstein_{name}_frame.png.mcmeta"] = vanilla_roh("gui/sprites/tooltip/frame.png.mcmeta")
    dateien[f"{tooltip}wegstein_{name}_background.png"] = vanilla_roh("gui/sprites/tooltip/background.png")
    dateien[f"{tooltip}wegstein_{name}_background.png.mcmeta"] = vanilla_roh("gui/sprites/tooltip/background.png.mcmeta")


def vorschau():
    """Menü wie im Spiel zusammengesetzt (Hintergrund, Akzent türkis, einige Slots in Farben), 4-fach vergrößert."""
    fenster = vanilla("gui/container/generic_54").crop((0, 0, GUI_B, 222))
    unten = vanilla("gui/container/generic_54").crop((0, 126, GUI_B, 222))
    fenster.paste(unten, (0, GUI_H))
    fenster.alpha_composite(gui_hintergrund())

    def gefaerbt(bild, rgb):
        r0, g0, b0 = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
        r, g, b, a = bild.split()
        return Image.merge("RGBA", (r.point(lambda v: v * r0 // 255), g.point(lambda v: v * g0 // 255),
                                    b.point(lambda v: v * b0 // 255), a))
    fenster.alpha_composite(gefaerbt(gui_akzent(), FARBEN["tuerkis"]))
    platz = gui_platz().resize((18, 18), Image.LANCZOS)
    belegt = [(0, 4, FARBEN["tuerkis"])] + [(1 + i // 7, 1 + i % 7, list(FARBEN.values())[i]) for i in range(11)] \
        + [(5, c, 0x8C86A6) for c in (0, 2, 4, 6, 8)]
    for r, c, rgb in belegt:
        fenster.alpha_composite(gefaerbt(platz, rgb), (7 + 18 * c, 17 + 18 * r))
    return fenster.resize((GUI_B * 4, 222 * 4), Image.NEAREST)


vorschau().save(os.path.join(ZIEL, "vorschau_menue.png"))
glyphen_textur().resize((256, 256), Image.NEAREST).save(os.path.join(ZIEL, "vorschau_runen.png"))

ziel = os.path.join(ZIEL, "HofaServerPack.zip")
with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(dateien):
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # feste Zeit -> reproduzierbarer Hash
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, dateien[name])
sha1 = hashlib.sha1(open(ziel, "rb").read()).hexdigest()
open(os.path.join(ZIEL, "HofaServerPack.sha1"), "w").write(sha1 + "\n")
print(ziel, os.path.getsize(ziel), "Bytes, SHA-1", sha1)
