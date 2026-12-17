# Hofa-Server Pack

Kleines Server-Texturepaket für den Minecraft-Server von Hofa (Minecraft 26.3, Paketformat 97).

Inhalt (eigenes Design, nur Vanilla-Texturen plus selbst gezeichnete Grafiken):

- 3D-Modell `hofa:wegstein` für Wegsteine (TeaWaystones): gestufter Sockel, Runensäule, Kappe mit Kristall.
  Runen und Kristall leuchten in der Farbe, die der Server über `custom_model_data` vorgibt.
- Schwebender Kristall `hofa:wegstein_kristall`, ebenfalls einfärbbar.
- Wegstein-Menü: Schrift `hofa:gui` mit Menü-Hintergrund, Akzent, leuchtenden Slot-Rahmen und Abstandszeichen;
  das Server-Plugin setzt daraus den Fenstertitel zusammen.
- Tooltip-Stile `hofa:wegstein_<farbe>` mit Rahmen in der Wegstein-Farbe.

Das Paket wird beim Joinen automatisch vom Server angeboten. Die fertige Datei hängt an den Releases.

Bauen: `python3 bau_pack.py <minecraft-client.jar> <zielordner>`
