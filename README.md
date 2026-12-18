# Hofa-Server Pack

Kleines Server-Texturepaket für den Minecraft-Server von Hofa (Minecraft 26.3, Paketformat 97).

Inhalt (eigenes Design, nur Vanilla-Texturen plus selbst gezeichnete Grafiken):

- 3D-Modell `hofa:wegstein` für Wegsteine (TeaWaystones): gestufter Sockel, Runensäule, Kappe mit Kristall.
  Runen und Kristall leuchten in der Farbe, die der Server über `custom_model_data` vorgibt.
- Schwebender Kristall `hofa:wegstein_kristall`, ebenfalls einfärbbar.
- Wegstein-Menü: Schrift `hofa:gui` mit Menü-Hintergrund, Akzent, leuchtenden Slot-Rahmen und Abstandszeichen;
  das Server-Plugin setzt daraus den Fenstertitel zusammen.
- Tooltip-Stile `hofa:wegstein_<farbe>` mit Rahmen in der Wegstein-Farbe.
- Runenring `hofa:wegstein_ring` (kreist um die Säule) und Lichtschein `hofa:wegstein_schein` (hinter dem Kristall).
- Menü-Hintergrund für das ganze Kistenfenster samt Inventar, Favoriten-Sterne, Zierrauten und ein einfarbiger
  Reise-Schleier (`\ue100`, seit Plugin-Version 1.13.1 unbenutzt).
- Bildfilter der Kamerafahrt beim Reisen (nach dem Charakterwechsel in GTA V): ersetzt `post_effect/creeper`, den der
  Client anlegt, solange man als Zuschauer durch einen Creeper schaut, durch einen entsättigten, leicht kühlen Look.
  Der Server nutzt dafür einen unsichtbaren Creeper als Kamera.
- Wolkenbank (`\ue110`/`\ue111` in `hofa:gui`, ab v6): der Server schiebt sie als Titel über den Bildschirm, während
  die Kamerafahrt zum Ziel springt (Wolken-Wisch), blockig wie die Minecraft-Wolken.

Das Paket wird beim Joinen automatisch vom Server angeboten. Die fertige Datei hängt an den Releases.

Bauen: `python3 bau_pack.py <minecraft-client.jar> <zielordner>`
