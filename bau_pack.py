# Baut das Server-Texturepaket "Hofa-Server" (Minecraft 26.3, Paketformat 97) mit dem eigenen Wegstein-Modell.
# Eigenes Design (keine Mod-Grafiken): Sockel aus Tiefenschiefer/Steinziegeln, Säule mit leuchtenden Runen, Kappe mit Amethyst.
# Aufruf: python3 bau_pack.py <client-jar> <zielordner>   -> <zielordner>/HofaServerPack.zip und SHA-1
import hashlib, io, json, os, random, sys, zipfile
from PIL import Image, ImageDraw, ImageFilter

JAR, ZIEL = sys.argv[1], sys.argv[2]
os.makedirs(ZIEL, exist_ok=True)


def vanilla(name):
    with zipfile.ZipFile(JAR) as z:
        return Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{name}.png"))).convert("RGBA")


def runen_textur():
    """32x32: dunkle Steinplatte mit eingeritzten, türkis leuchtenden Runen (eigene Glyphen)."""
    basis = vanilla("polished_deepslate").resize((32, 32), Image.NEAREST)
    hell = Image.new("RGBA", (32, 32), (70, 72, 80, 255))
    basis = Image.blend(basis, hell, 0.25)
    rand = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(rand)
    d.rectangle([0, 0, 31, 31], outline=(40, 40, 46, 255))
    d.rectangle([1, 1, 30, 30], outline=(95, 97, 106, 255))
    basis.alpha_composite(rand)
    rng = random.Random(7)
    glyphen = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    g = ImageDraw.Draw(glyphen)
    farbe = (120, 245, 255, 255)
    for zeile, y in enumerate((5, 13, 21)):
        for spalte, x in enumerate((6, 14, 22)):
            if (zeile + spalte) % 4 == 3:
                continue
            striche = rng.sample([((0, 0), (4, 0)), ((0, 0), (0, 5)), ((4, 0), (4, 5)), ((0, 5), (4, 5)),
                                  ((0, 2), (4, 2)), ((2, 0), (2, 5)), ((0, 0), (4, 5)), ((4, 0), (0, 5))], 3)
            for (a, b), (c, e) in striche:
                g.line([(x + a, y + b), (x + c, y + e)], fill=farbe, width=1)
    schein = glyphen.filter(ImageFilter.GaussianBlur(1.2))
    schein.putalpha(schein.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
    basis.alpha_composite(Image.new("RGBA", (32, 32), (0, 0, 0, 0)))
    basis.alpha_composite(schein)
    basis.alpha_composite(glyphen)
    return basis


def quader(von, bis, textur, oben=None, unten=None, uv_seite=None):
    flaechen = {}
    for seite in ("north", "south", "east", "west"):
        flaechen[seite] = {"texture": f"#{textur}", **({"uv": uv_seite} if uv_seite else {})}
    flaechen["up"] = {"texture": f"#{oben or textur}"}
    flaechen["down"] = {"texture": f"#{unten or textur}"}
    return {"from": von, "to": bis, "faces": flaechen}


# Koordinaten in 1/16 Block; y 0..32 = zwei Blöcke (Minecraft erlaubt höchstens 32). Unterer Block umschließt das
# Leuchtfeuer mit mindestens 0,5 px Abstand: deckungsgleiche oder fast deckungsgleiche Flächen flackern (Z-Fighting).
elemente = [
    quader([-1.8, 0, -1.8], [17.8, 1.5, 17.8], "dunkel"),                      # Fußplatte (breiteste Stufe)
    quader([-1.2, 1.5, -1.2], [17.2, 3.5, 17.2], "ziegel"),                    # zweite Stufe
    quader([-0.5, 3.5, -0.5], [16.5, 13.5, 16.5], "runen", oben="glatt", uv_seite=[0, 0, 16, 16]),  # Sockel mit Runen
    quader([-0.9, 13.5, -0.9], [16.9, 16.5, 16.9], "gemeisselt", oben="glatt"),  # Sockelkante (über der Leuchtfeuer-Oberseite)
    quader([1.5, 16.5, 1.5], [14.5, 18.5, 14.5], "dunkel"),                    # Säulenfuß
    quader([2.5, 18.5, 2.5], [13.5, 27, 13.5], "runen", oben="glatt", unten="glatt", uv_seite=[0, 0, 16, 16]),  # Runensäule
    quader([1, 27, 1], [15, 29, 15], "dunkel"),                                # Kappe
    quader([2.5, 29, 2.5], [13.5, 30.5, 13.5], "gemeisselt", oben="glatt"),    # Kappenstufe
    quader([5, 30.5, 5], [11, 31.5, 11], "dunkel"),                            # Krone
    quader([6.5, 31.5, 6.5], [9.5, 32, 9.5], "amethyst"),                      # Kristall
]
modell = {
    "textures": {"particle": "minecraft:block/stone_bricks", "dunkel": "minecraft:block/polished_deepslate",
                 "ziegel": "minecraft:block/stone_bricks", "gemeisselt": "minecraft:block/chiseled_stone_bricks",
                 "glatt": "minecraft:block/smooth_stone", "amethyst": "minecraft:block/amethyst_block",
                 "runen": "hofa:block/wegstein_runen"},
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
dateien = {
    "pack.mcmeta": json.dumps({"pack": {"description": "Hofa-Server: Wegsteine", "min_format": 97, "max_format": 97}},
                              ensure_ascii=False, indent=1).encode(),
    "assets/hofa/items/wegstein.json": json.dumps({"model": {"type": "minecraft:model", "model": "hofa:item/wegstein"}}).encode(),
    "assets/hofa/models/item/wegstein.json": json.dumps(modell, indent=1).encode(),
}
puffer = io.BytesIO()
runen_textur().save(puffer, "PNG")
dateien["assets/hofa/textures/block/wegstein_runen.png"] = puffer.getvalue()
runen_textur().resize((256, 256), Image.NEAREST).save(os.path.join(ZIEL, "vorschau_runen.png"))

ziel = os.path.join(ZIEL, "HofaServerPack.zip")
with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
    for name in sorted(dateien):
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # feste Zeit -> reproduzierbarer Hash
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, dateien[name])
sha1 = hashlib.sha1(open(ziel, "rb").read()).hexdigest()
open(os.path.join(ZIEL, "HofaServerPack.sha1"), "w").write(sha1 + "\n")
print(ziel, os.path.getsize(ziel), "Bytes, SHA-1", sha1)
