<p align="center">
  <img src="docs/assets/banner.png" alt="Neolume – moderner Client für Plex Media Server auf Fernsehern, die sonst keinen guten mehr bekommen" width="900">
</p>

<p align="center">
  <strong>Dein Fernseher spielt deine Plex-Bibliothek wieder ab – schnell und modern: Samsung Smart TVs von 2014, Android TV / Google TV, ältere Panasonic Viera (im Versuch) und der Mac.</strong>
</p>

<p align="center">
  <a href="https://github.com/itsab1989/neolume/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/itsab1989/neolume?color=2ec4b6&label=release"></a>
  <img alt="Downloads" src="https://img.shields.io/endpoint?url=https://itsab1989.github.io/github-traffic-downloads-dashboard/assets/badges/itsab1989_neolume-downloads.json">
  <img alt="Plattformen" src="https://img.shields.io/badge/TV-Samsung%202014%20%C2%B7%20Android%20TV%20%C2%B7%20Panasonic%20Viera-2a9d8f">
  <a href="LICENSE"><img alt="Lizenz" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p align="center">
  <strong><a href="https://itsab1989.github.io/neolume/">🌐 Website</a></strong> ·
  <strong><a href="https://github.com/itsab1989/neolume/releases/latest">⬇️ Download</a></strong> ·
  <strong><a href="docs/INSTALL.de.md">📖 Installation</a></strong> ·
  <strong><a href="docs/FAQ.de.md">❓ Fragen</a></strong> ·
  <a href="README.md">English</a>
</p>

**Neolume** ist ein kostenloser, quelloffener und **inoffizieller Client für Plex Media Server** für Samsung-Fernseher von
**2014** (Smart Hub „Orsay“, z. B. H- und HU-Serie). Die offizielle Plex-App dieser Geräte wird nicht mehr gepflegt und kann
sich nicht mehr anmelden, weil der Fernseher nur alte Verschlüsselung beherrscht. Neolume löst das: Ein kleines
Einrichtungsprogramm auf deinem Computer meldet sich **einmal** an, danach spricht der Fernseher **nur noch mit deinem
eigenen Plex Media Server im Heimnetz** – außer du schaltest eines der optionalen Extras ein, etwa „Live-TV“ (siehe
[Datenschutz und Sicherheit](#datenschutz-und-sicherheit)).

> [!NOTE]
> **Neolume ist kein Produkt von Plex.** Es ist ein unabhängiges Hobbyprojekt und steht in keiner Verbindung zu Plex, Inc.
> oder Samsung. „Plex“ ist eine Marke von Plex, Inc. Bei Fragen hilft nicht der Plex-Support, sondern ein
> [Issue](https://github.com/itsab1989/neolume/issues) hier im Projekt.

<p align="center">
  <a href="https://ko-fi.com/itsab1989"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Neolume auf Ko-fi unterstützen" height="36"></a>
  <br>
  <sub>Neolume ist kostenlos und bleibt es. Wenn es deinem alten Fernseher ein zweites Leben schenkt, ist ein Kaffee ein schönes Dankeschön – ganz freiwillig, die App bleibt so oder so vollständig.</sub>
</p>

## Funktionen

- Startet in Sekundenbruchteilen aus dem eigenen Zwischenspeicher; Bedienung mit Fernbedienung **und** Smart-Control-Zeiger.
- Startseite mit Weiterschauen, Nächste Folgen, Neu je Bibliothek, Hintergrundbild und Staffelstreifen; je Profil anpassbar.
  Auf der Serienseite zusätzlich ein Balken für die ganze Serie (beides abschaltbar). *Kachelgröße der Startseite*
  (Einstellungen › Startseite & Aussehen): Groß (Standard), Mittel oder Klein – kleinere Kacheln zeigen mehr Titel nebeneinander.
- **Alle anzeigen** am Ende einer Startseiten-Reihe, wie in der Plex-App fürs Handy: „Neu: Filme“ öffnet die ganze
  Bibliothek nach *Zuletzt hinzugefügt* (nur für diesen Besuch), andere Reihen zeigen ihre ganze Liste als Raster mit den
  Ansichten Groß, Mittel, Klein oder Liste.
- Ein kurzer Hinweis blendet sich ein, wenn etwas Neues auf deinem Server ankommt (z. B. „Neue Folge“ mit Serie, Staffel
  und Folge), und verschwindet von selbst – genau, allgemein oder aus, auf Wunsch auch während eines Videos. Startseite
  und Bibliotheken bemerken neue Titel von selbst, ohne dass sich unter der Markierung etwas verschiebt.
- Bibliotheken mit Raster, Sortieren, Filtern, A–Z; Detailseiten für Filme, Serien, Staffeln, Folgen; Suche. `INFO` auf
  einem Titel zeigt seine ganze Beschreibung, eine lange seitenweise.
- Player: Direktwiedergabe oder Umwandlung durch deinen Server (z. B. HEVC), Ton- und Untertitelwahl je Serie,
  Intro/Abspann überspringen, nächste Folge, Kapitel, Sleep-Timer, Vorschaubilder beim Spulen; ⏮ / ⏭ für vorige/nächste
  Folge, Kapitel oder Video; Sprungknöpfe zeigen ihre echte Weite (z. B. -10 / +30). Mit der Smart Control zeigt der
  Fortschrittsbalken die Zeit (und ein Vorschaubild) schon vor dem Klick, und die optionale Feinauswahl macht Sprünge
  in langen Filmen viel genauer.
- Du bestimmst, wie viel der Server schicken darf: *Qualitätsgrenze zu Hause* (gilt nur, wenn der Server umwandelt) und *Qualitätsgrenze über das Internet* (z. B. vom
  Server eines Freundes) setzen je eine Obergrenze, oder *Original (ohne Grenze)* schickt die Datei unverändert, wann immer
  der Fernseher sie abspielen kann (Einstellungen › Wiedergabe).
- Musik und Hörbücher; Plex-Home-Profile, Kinderprofile, eigene App-PIN je Profil.
- Entdecken, Plex-Merkliste und Infos zu Titeln, die nicht auf deinem Server sind, über einen optionalen Helfer im Heimnetz;
  die plex.tv-Reihen schlagen nur Titel vor, die du noch nicht hast (abschaltbar). Der Helfer kann mit dem Computer starten,
  zeigt ein kleines Symbol in der Menüleiste bzw. neben der Uhr und ist mit einem Klick wieder entfernt.
- Bildschirmschoner mit Bildern aus deinen ganzen Bibliotheken, neun Übergängen (oder Zufall) und sechs Einblendungen zur Wahl;
  nach langer Zeit (Standard 2 Stunden) nur noch die Uhr auf Schwarz – schonender für ältere Fernseher und den Bildschirm.
- `RETURN` führt oben in einer Bibliothek, der Suche, Entdecken oder den Einstellungen zur Startseite – oder auf Wunsch
  wie „Zurück“ im Browser durch die zuletzt geöffneten Bereiche (*Zurück aus einem Bereich* in den Einstellungen).
- Optional: Bibliotheken von **Servern, die jemand für dich freigegeben hat** (z. B. ein Freund), mit Herkunft in der Seitenleiste.
- Optional **Live-TV** (Standard aus, Einstellungen › Live-TV & Entdecken › *Live-TV*): die kostenlosen Livestreams, die
  öffentlich-rechtliche Sender selbst auf ihren Webseiten zeigen – Das Erste, ZDF, arte, 3sat, phoenix, die Dritten und
  mehr, dazu arte auf Französisch, Sender aus Österreich, Dänemark, Spanien, Schweden und Australien und
  Auslandssender (DW English, NHK World, Arirang …); zuerst ist die Region deines Landes an – als Bereich in der Seitenleiste und auf Wunsch als Reihe auf der
  Startseite, mit „Was läuft gerade“, wo der Sender das anbietet. Kein inoffizielles IPTV, nichts mit Kopierschutz oder
  Anmeldung. Auf dem Samsung-Fernseher von 2014 laufen **mit dem optionalen Helfer
  alle Sender**: ARD und ZDF schicken den Ton als eigene Spur, die der Player des Fernsehers nicht dazunehmen kann – der
  Helfer holt Bild und Ton beim Sender und gibt dem Fernseher einen Strom (er speichert nichts). Ohne Helfer zeigt der
  Fernseher nur die Sender mit Ton im Bildstrom (arte, DW English); andere Plattformen spielen alle.
- Oberfläche auf Deutsch, Englisch und Norwegisch (Bokmål): folgt der Sprache des Fernsehers, oder du wählst unter
  Einstellungen › Sprache & Bedienung › Sprache.
- *Farbe der Auswahl* je Profil wählbar: acht Farben – Türkis (Standard), Bernstein, Koralle, Rosé, Lavendel, Himmelblau,
  Mintgrün und Grau –, alle auf Lesbarkeit geprüft. *Farbe der Markierungen* (Einstellungen › Startseite & Aussehen) färbt die kleinen
  Markierungen auf den Kacheln (neu, gesehen, verbleibende Folgen): standardmäßig Hellgrau, auf Wunsch eine der
  Farben der Auswahl, damit sie mehr auffallen.
- Keine Werbung, kein Tracking, keine Telemetrie.
- Gern auch ruhiger: vier Stile für die Uhr auf der Startseite, und Tastenhinweise, die immer zu sehen sind, nach ein paar
  Sekunden ausblenden oder ganz verborgen bleiben (jede Taste erklärt trotzdem Einstellungen › Hilfe & Diagnose › Tastenbelegung).
- *Seitenhintergrund* der Bibliotheken wählbar: Farbstimmung des gewählten Titels (Standard), sein Bild, ein neues Zufallsbild bei jedem Öffnen oder schlicht.

<p align="center"><img src="docs/screenshots/de/home.png" alt="Startseite von Neolume: großes Hintergrundbild des Films, darunter die Reihe Weiterschauen mit Fortschrittsbalken" width="900"></p>

| | |
|---|---|
| ![Profilwahl mit vier Profilen, zwei davon mit Schloss für die PIN](docs/screenshots/de/profiles.png) | ![Geöffnete Seitenleiste: eigene Bibliotheken und zwei Bibliotheken vom Server eines Freundes, beschriftet mit „von Lakeside“](docs/screenshots/de/sidebar.png) |
| **Profile** – Plex Home, PIN, Kinderprofile | **Seitenleiste** – eigene Bibliotheken und freigegebene von anderen Servern |
| ![Filmbibliothek als Raster; der Hintergrund nimmt die Farben des gewählten Posters an](docs/screenshots/de/library.png) | ![Detailseite eines Films mit Poster, Beschreibung und Knöpfen](docs/screenshots/de/details.png) |
| **Bibliothek** – Raster, Sortieren, Filtern, A–Z und Farbstimmung des gewählten Titels | **Details** – alles zu einem Film |
| ![Serie mit Staffelwahl, Folgenbildern und Fortschritt](docs/screenshots/de/series.png) | ![Suche mit Bildschirmtastatur und Treffern](docs/screenshots/de/search.png) |
| **Serien** – Staffeln, Folgen, Fortschritt | **Suche** – Bildschirmtastatur oder Zifferntasten |
| ![Player mit Kapitelmarken im Fortschrittsbalken und neuer Bedienleiste](docs/screenshots/de/player.png) | ![Tonspur-Auswahl im Player mit lesbaren Spurnamen](docs/screenshots/de/tracks.png) |
| **Player** – neue Bedienleiste, Kapitel, Überspringen, Sleep-Timer | **Ton & Untertitel** – lesbare Spurnamen |
| ![Musikbibliothek mit Albumcovern](docs/screenshots/de/music.png) | ![Künstlerseite mit Veröffentlichungen in Gruppen: Singles & EPs, darunter Live-Alben](docs/screenshots/de/artist.png) |
| **Musik** – Künstler und Alben | **Künstlerseite** – Alben, Singles & EPs, Live, Soundtracks, Kompilationen |
| ![Hörbuch mit Kapitelliste und Fortschritt](docs/screenshots/de/audiobooks.png) | ![Entdecken mit Tastatur und Vorschlägen](docs/screenshots/de/discover.png) |
| **Hörbücher** – Kapitel und Fortschritt | **Entdecken** – die eigene Mediathek neu entdecken |
| ![Bildschirmschoner mit dem Hintergrundbild eines Films, Uhrzeit und Titel in der Einblendung „Ambient“](docs/screenshots/de/screensaver.png) | ![Auswahl der Farbe der Auswahl mit acht Farben, hier Koralle](docs/screenshots/de/accent.png) |
| **Bildschirmschoner** – Bilder aus deinen Bibliotheken, neun Übergänge (oder Zufall), sechs Einblendungen | **Farbe der Auswahl** – acht Farben, je Profil; alle Einstellungen mit Erklärung |

<sub>Alle Titel, Personen und Bilder in den Bildschirmfotos sind erfundene Beispielinhalte. Englische Oberfläche:
[englische Übersicht](README.md#screenshots).</sub>

## Was du brauchst

- Einen **Samsung Smart TV von 2014** mit dem Smart Hub „Orsay“ (siehe [Welche Fernseher?](#welche-fernseher)), verbunden mit deinem Heimnetz.
- Einen **Plex Media Server** im **selben Heimnetz**, dessen **Besitzer** du bist (du richtest die Profile ein).
- Einen **Computer** im selben Netz für die einmalige Einrichtung und für Updates: Windows, macOS oder Linux.
  Den optionalen Helfer kann auch ein NAS (z. B. Synology) ausführen.
- Etwa **20 Minuten** Zeit und die Fernbedienung des Fernsehers.

Plex Pass ist nicht nötig. Einige Extras (Marken zum Überspringen des Intros, Vorschaubilder beim Spulen) nutzen Daten, die
dein Server nur mit Plex Pass erzeugt; ohne ihn fehlen nur genau diese Extras.

## Download

Das Einrichtungsprogramm für deinen Computer gibt es beim **[neuesten Release](https://github.com/itsab1989/neolume/releases/latest)**
(die TV-App ist darin enthalten):

| Computer | Datei |
|---|---|
| Windows 10/11 | `neolume-setup-windows-x64.exe` (ARM-Geräte: `neolume-setup-windows-arm64.exe`) |
| Mac mit Apple-Chip (M1 oder neuer) | `neolume-setup-macos-arm64.zip` |
| Mac mit Intel-Chip | `neolume-setup-macos-x64.zip` |
| Linux | `neolume-setup-linux-x64` bzw. `neolume-setup-linux-arm64` |
| Jedes System mit Python 3.8+ | `neolume-setup.pyz` |
| NAS / Docker (optionaler Helfer) | `ghcr.io/itsab1989/neolume-setup` |

## Schnellstart

Ausführlich, mit jeder Taste, Zeichnungen der Fernsehermenüs und Fehlerhilfe: **[Installationsanleitung](docs/INSTALL.de.md)**.

1. **Fernseher:** `MENU` → **Smart Hub** → **Samsung-Konto** → **Anmeld.** → Benutzer **`develop`** → **Anmelden** (ohne Passwort).
2. **Computer:** das heruntergeladene Einrichtungsprogramm starten – der Browser öffnet sich.
3. **Browser:** **Mit Plex anmelden**, Server und Profile wählen, **App-Paket erstellen**.
4. **Fernseher:** `SMART HUB` → **SAMSUNG APPS** → auf einer App **`OK` ca. 5 Sekunden halten** → **IP Setting** =
   angezeigte Adresse → erneut `OK` halten → **Start User App Sync**.
5. **Neolume** erscheint unter **EIGENE APPS**. Fertig – das Einrichtungsprogramm kannst du beenden.

Merkliste, die plex.tv-Reihen in „Entdecken“ und Infos zu Titeln, die nicht auf deinem Server sind, brauchen zusätzlich den optionalen Helfer auf einem Computer oder NAS im
Heimnetz: [Anleitung, Abschnitt 13](docs/INSTALL.de.md#13-optionaler-helfer-merkliste--trends).

> [!WARNING]
> Der Sync **entfernt alle selbst installierten Apps, die nicht in der Liste stehen** (Store-Apps nicht). Weitere eigene Apps
> vorher im Einrichtungsprogramm unter *Erweitert* eintragen.

## Welche Fernseher?

<!-- gen:platforms-de -->
<!-- generated by tools/spec_gen.js – do not edit; run `npm run spec` -->
Für diese Fernseher gibt es einen fertigen Download:

| Fernseher-System | Modelle | Download | Anleitung | Medienserver | Zuletzt am echten Gerät getestet | Stand |
|---|---|---|---|---|---|---|
| **Android TV / Google TV** | Fernseher und Streaming-Boxen mit Android TV oder Google TV (z. B. TCL 32S5K) | [android-tv.apk](https://github.com/itsab1989/neolume/releases/latest) | [Deutsch](docs/install/android-tv.de.md) · [Englisch](docs/install/android-tv.md) | Plex | 1.0.19 (2026-11-06, TCL 32S5K (Google TV, Android 11, 1 GB RAM)) | ✅ vom Entwickler an einem echten Gerät getestet |
| **Samsung Smart TV 2014 (Orsay)** | H-Serie 2014 (z. B. UE48H8000, UE40H6400)<br>HU-Serie 2014, 4K (z. B. UE55HU7500) | [Einrichtungsprogramm](#download) für deinen Computer, enthält die TV-App | [Deutsch](docs/INSTALL.de.md) · [Englisch](docs/INSTALL.md) | Plex | 1.0.19 (2026-11-06, UE48H8000) | ✅ vom Entwickler an einem echten Gerät getestet |
| **Panasonic Viera (2015–2016, wiederbelebt)** | Ältere Panasonic-Viera-TVs mit abgeschalteten App-Servern (z. B. TX-xxDS600) | – | [Deutsch](docs/install/tv-viera.de.md) · [Englisch](docs/install/tv-viera.md) | Plex | 1.0.28 (2026-12-14, Panasonic TX-32DS600E (Viera, 2016 line, firmware 3.040)) | 🧪 im Versuch – noch kein Download |

**Weitere Geräte** (eigene App für den Computer):

| Gerät | Modelle | Download | Anleitung | Medienserver | Zuletzt am echten Gerät getestet | Stand |
|---|---|---|---|---|---|---|
| **Apple Mac** | Mac mit Apple-Chip oder Intel-Prozessor (eigene Mac-App) | [neolume-mac.zip](https://github.com/itsab1989/neolume/releases/latest) | [Deutsch](docs/install/mac.de.md) · [Englisch](docs/install/mac.md) | Plex | 1.0.19 (2026-11-06, Mac (Apple chip)) | ✅ vom Entwickler an einem echten Gerät getestet |

Für weitere Fernseher gibt es noch keine Community-Portierung – deine könnte die erste sein: [Community-Portierungen](PORTS.md).
<!-- /gen:platforms-de -->

Neolume läuft auf Samsung-Fernsehern von **2014** mit dem Smart Hub „Orsay“ (H- und HU-Serie, entwickelt und getestet auf
einem UE48H8000); Einzelheiten und ältere Modelle stehen in den [Fragen](docs/FAQ.de.md#welche-fernseher-werden-unterstützt).
**Neuerer Fernseher?** Darauf läuft Neolume nicht. Die meisten neueren Geräte (Samsung Tizen, LG webOS, Android TV /
Google TV …) haben die offizielle Plex-App im App-Store – probiere zuerst die. Möchtest du trotzdem Aussehen und
Funktionen von Neolume dort haben, kann sie dir ein [KI-Agent nachbauen](#für-deinen-fernseher-bauen--mit-einem-ki-agenten).

## Datenschutz und Sicherheit

- **Keine Telemetrie, keine Werbung, keine Analyse-Dienste.** Im Alltag spricht der Fernseher nur mit deinem Plex Media
  Server – und, nur wenn du sie einrichtest, mit dem optionalen Helfer im Heimnetz und mit Servern, die jemand für dich
  freigegeben hat.
- **Live-TV** (Standard aus) ist die einzige Funktion, die von sich aus andere Quellen anfragt – und auch das nur, solange
  sie eingeschaltet ist, und nur für das, was du siehst: Ein Sender, den du abspielst, kommt direkt von der Webseite und den
  Videoservern des Senders, „Was läuft gerade“ vom Programmdienst der ARD, und die Senderlogos kommen von Wikimedia Commons
  über deinen Plex-Server. Dabei werden kein Konto, keine Cookies und keine Kennungen gesendet. Ausgeschaltet wird nichts
  angefragt.
- Dein **Plex-Passwort** und deine **Plex-PIN** gibst du nur auf plex.tv ein, nie in Neolume oder im Einrichtungsprogramm.
- Jedes Profil bekommt einen eigenen Zugang, der **nur mit deinem Server** funktioniert; er liegt im App-Speicher des
  Fernsehers. Du kannst ihn jederzeit auf plex.tv unter *Autorisierte Geräte* widerrufen.
- Die Seite des Einrichtungsprogramms ist nur von deinem eigenen Computer aus erreichbar, hält Anmeldedaten nur im
  Arbeitsspeicher und gibt das App-Paket nur an Geräte in deinem Heimnetz.
- Der Fernseher kann keine moderne Verschlüsselung, deshalb sprechen Fernseher und Server **innerhalb deines Heimnetzes**
  unverschlüsselt (HTTP). Nutze Neolume nur in einem Netz, dem du vertraust; öffentliche Server-Adressen werden nie benutzt.
- Ein Diagnose-Protokoll wird nur auf deinen Wunsch gesendet, und nur an einen Computer in deinem Heimnetz.

## Für deinen Fernseher bauen – mit einem KI-Agenten


Neolume selbst läuft nur auf Samsung-Fernsehern von 2014. Für einen neueren Fernseher (Samsung Tizen, LG webOS,
Android TV / Google TV, Fire TV, Apple TV …) kann ein KI-Coding-Agent dieselbe App bauen. Alles, was er dafür braucht,
liegt in diesem Repository und wird mit dem Code aktuell gehalten. Du brauchst einen KI-Coding-Agenten, der einen Ordner
und ein Terminal auf deinem Computer benutzen darf, deinen Fernseher im Entwicklermodus, eine Möglichkeit für den Agenten,
den Bildschirm zu sehen, und Geduld für mehrere Sitzungen; programmieren tut der Agent, du erledigst die Handgriffe am
Fernseher. Um den Bildschirm zu sehen, nimmt der Agent den eigenen Bildschirmfoto-Befehl des Fernsehers, wo es einen gibt
(Android TV, Google TV und Fire TV haben einen), oder eine Kamera, die auf den Fernseher zeigt – eine Webcam, ein altes
Handy mit einer IP-Kamera-App oder eine Netzwerkkamera auf einem Ständer. Ohne beides beschreibst du ihm den Bildschirm in
Worten; das geht, ist aber viel langsamer, und kleine Fehler rutschen leichter durch.

**1. Diesen Befehl in den Agenten kopieren** und den Teil in spitzen Klammern durch Marke und Modell deines Fernsehers
ersetzen (der Befehl ist Englisch, weil die Anleitungen für den Agenten Englisch sind – antworten kann er dir trotzdem auf
Deutsch):

<!-- gen:prompt -->
<!-- generated by tools/spec_gen.js – do not edit; run `npm run spec` -->
```text
Read https://raw.githubusercontent.com/itsab1989/neolume/main/docs/PORTING-WITH-AI.md and follow it exactly to build
the app for my TV: <brand and model, e.g. "LG OLED C1">. Work in a new folder; ask me only for things you cannot do yourself.
```
<!-- /gen:prompt -->

**2. Was dann passiert:** Der Agent findet heraus, wie man für deinen Fernseher entwickelt, bringt eine erste Test-App
darauf und baut dann Funktion für Funktion, jeweils geprüft mit Tests, Bildschirmfotos und Messläufen. Dich fragt er nur
nach Dingen am Fernseher (Entwicklermodus einschalten, Tasten drücken, sagen, was du siehst). Am Ende führt er dich mit der
Fernbedienung durch die Abnahmetests. Dein Plex-Passwort, Token oder deine PIN braucht er nie – fragt er danach, sag nein.

**3. Weitere Befehle** für später – in einer neuen Sitzung weitermachen, mit der Fernbedienung testen, auf eine neue
Version bringen, die eigene Portierung teilen – stehen im [Abschnitt „Prompts“ des Ablaufplans](docs/PORTING-WITH-AI.md#prompts).

**Was dein Agent liest** (du musst das nicht; alles auf Englisch):

| Dokument | Inhalt |
|---|---|
| [Ablaufplan für KI-Agenten](docs/PORTING-WITH-AI.md) | Der Arbeitsablauf Schritt für Schritt, die Liste der Quellen und die Teile dieser App, die er übernehmen kann |
| [Produktspezifikation](docs/SPEC.md) | Alle Bildschirme, Einstellungen, Tasten, Server-Anfragen und Leistungsziele, plattformneutral mit Anforderungs-IDs |
| [Abnahme-Testplan](docs/TEST-PLAN.md) | Ein Test je Anforderung – so geschrieben, dass ihn jemand mit der Fernbedienung machen kann – und ein 10-Minuten-Schnelltest |
| [Design-System](design/README.md) | Alle Farben, Schriftgrößen, Abstände und Animationswerte ([`tokens.json`](design/tokens.json)) und die [Symbole](design/icons/) als SVG |
| [Community-Portierungen](PORTS.md) | Apps, die andere für ihre Fernseher gebaut haben (nur Links; jede verantwortet ihr Autor) – eigene über das Formular *Port submission* eintragen |

`npm test` prüft Spezifikation, Ablaufplan und Testplan bei jeder Änderung gegen den Code – sie beschreiben also immer die
aktuelle App. Alle Dokumente nach Zweck sortiert: **[Doku-Übersicht](docs/README.md)** (Englisch). Bauen und Testen dieser
App: [README.md](README.md#for-developers), Regeln für Beiträge: [CONTRIBUTING.md](CONTRIBUTING.md).

## Lizenz und Marken

[MIT-Lizenz](LICENSE) · Fremde Bestandteile: [THIRD-PARTY.md](THIRD-PARTY.md).
„Plex“, „Plex Media Server“ und „Plex Pass“ sind Marken von Plex, Inc.; „Samsung“ und „Smart Hub“ sind Marken von Samsung
Electronics Co., Ltd. Sie werden nur genannt, um die Kompatibilität zu beschreiben.
