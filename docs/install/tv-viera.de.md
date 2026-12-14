# Neolume auf einem älteren Panasonic-Viera-Smart-TV installieren – Schritt für Schritt

[English version](tv-viera.md) · [FAQ](../FAQ.de.md) · [Anleitung Samsung 2014](../INSTALL.de.md) · [Anleitung Android TV](android-tv.de.md) · [Anleitung Mac](mac.de.md) · [Zurück zur Übersicht](../../README.de.md)

Diese Anleitung ist für Menschen **ohne Technik-Vorwissen** geschrieben. Geh sie einfach von oben nach unten durch: Jede
Taste auf der Fernbedienung und jedes Menü am Fernseher ist genannt, und die wichtigen Bildschirme sind gezeichnet. Rechne
beim ersten Mal mit etwa **30 Minuten** – das meiste davon ist das Starten eines kleinen Hilfsprogramms auf einem Computer
und das Eintippen einer Adresse am Fernseher.

> ⚠️ **Für Fortgeschrittene / im Versuch.** Das ist eine *Reparatur*-Methode für einen Fernseher, der dir gehört. Ältere
> Panasonic-Viera-Smart-TVs (etwa 2015–2016, z. B. die Reihe TX-xxDS600, Firmware 3.040) haben ihre eingebauten Apps
> verloren, als die alten Smart-TV-App-Server abgeschaltet wurden. Diese Methode erweckt **eine** dieser leeren
> App-Kacheln wieder zum Leben und richtet sie auf **dein eigenes** Neolume aus – in **deinem eigenen** Heimnetz. Dafür
> braucht es einen Computer, der eingeschaltet bleibt, und es wird eine Netzwerk-Einstellung am Fernseher geändert. Am
> Fernseher wird nichts dauerhaft verändert; du kannst alles jederzeit rückgängig machen
> ([Abschnitt 9](#9-alles-rückgängig-machen)).

> **Nicht verbunden mit Panasonic oder einem App-Anbieter, nicht von ihnen unterstützt oder genehmigt.** Neolume ist ein
> unabhängiges Interoperabilitäts- und Reparaturprojekt. Produktnamen und die Namen von Apps auf deinem Fernseher stehen
> hier nur, um dir zu sagen, welchen Eintrag auf dem Bildschirm du auswählen sollst. Es werden keine Marken oder Logos von
> Herstellern als eigene Marke verwendet, und nichts hier deutet auf eine Partnerschaft oder Zustimmung hin.

> 🧪 **Diese Plattform ist neu und noch im Versuch.** Getestet wurde auf einem **Panasonic Viera TX-32DS600 (Firmware
> 3.040)**: die Startseite von Neolume, deine Bibliotheken, die Bedienung per Fernbedienung (Pfeile, OK, Zurück), die
> Direktwiedergabe von H.264-Video in 1080p und die Farbtasten-Aktionen funktionieren. Andere Bereiche brauchen noch mehr
> Tests. Den aktuellen Stand zeigt die Tabelle *Welche Fernseher funktionieren?* in der [Übersicht](../../README.de.md).

> **So liest du diese Anleitung**
> - `DIES` ist eine **Taste auf der Fernbedienung** (z. B. `OK`, `ZURÜCK`).
> - **Dies** ist ein **Wort auf dem Bildschirm**, das du auswählst.
> - › heißt „dann wählen“ (z. B. **Menü › Netzwerk**).
> - Die Menüs des Fernsehers folgen seiner Spracheinstellung. Hier stehen die deutschen Namen, in Klammern die englischen,
>   wo es hilft. Sieht es bei dir etwas anders aus, nimm den Eintrag, der am besten passt.
> - Platzhalter in `<spitzen Klammern>` stehen für deine eigenen Werte: `<HELPER-IP>` ist die Adresse deines
>   Helfer-Computers, `<TV-IP>` die Adresse des Fernsehers. Tipp die echten Zahlen ein, nicht die Klammern.
> - Die **Zeichnungen** sind vereinfachte Skizzen, keine Fotos. Orange Nummern zeigen die Reihenfolge. **Graue Balken**
>   stehen für Einträge, die du nicht brauchst – dein Fernseher zeigt dort Text.
> - Schritte mit *(noch zu prüfen)* wurden noch nicht wortgenau an einem Fernseher geprüft. Sieht es bei dir anders aus,
>   sag uns bitte in einem [Issue](https://github.com/itsab1989/neolume/issues) Bescheid, damit wir die Anleitung
>   verbessern.

![Skizze einer TV-Fernbedienung: die Pfeiltasten mit OK, die Taste Zurück und die vier Farbtasten sind orange umrandet; die Zahlentasten sind grau; INFO, OPTION und EXIT sind ausgegraut, weil sie in dieser App nichts tun](../img/viera-remote.de.svg)

## Inhalt

1. [Was du brauchst](#1-was-du-brauchst)
2. [Wie es funktioniert (in einer Minute)](#2-wie-es-funktioniert-in-einer-minute)
3. [Den Helfer auf dem Computer einrichten](#3-den-helfer-auf-dem-computer-einrichten)
4. [Den Fernseher auf den Helfer zeigen lassen (DNS)](#4-den-fernseher-auf-den-helfer-zeigen-lassen-dns)
5. [Die App öffnen und Neolume starten](#5-die-app-öffnen-und-neolume-starten)
6. [Die Fernbedienung benutzen](#6-die-fernbedienung-benutzen)
7. [Am Laufen halten](#7-am-laufen-halten)
8. [Fehlerbehebung](#8-fehlerbehebung)
9. [Alles rückgängig machen](#9-alles-rückgängig-machen)

---

## 1. Was du brauchst

- ✅ Einen **älteren Panasonic-Viera-Smart-TV**, der seine Apps verloren hat (etwa 2015–2016, z. B. die Reihe TX-xxDS600,
  Firmware 3.040), mit dem Heimnetz verbunden und mit einer **Apps**-Übersicht, auf der noch App-Kacheln stehen.
- ✅ Einen **Computer, der eingeschaltet bleiben kann**, im **selben Heimnetz** wie der Fernseher – ein **Mac mini** ist
  ideal, weil er klein und leise ist und wenig Strom braucht. Ein Laptop, der am Strom hängt und wach bleibt, geht auch.
- ✅ Einen **Plex Media Server** im **selben Heimnetz** – am besten dein eigener: So wurde getestet.
- ✅ Dein **Plex-Konto** (E-Mail und Passwort oder Google-/Apple-Anmeldung).
- ✅ Die **Fernbedienung** und ein paar Minuten, um eine Adresse am Fernseher einzutippen.

Einen Plex Pass brauchst du nicht, und auf deinem Plex-Server muss nichts installiert werden. Anders als bei den Apps für
Android TV oder den Mac braucht diese Methode **doch** einen Computer, der eingeschaltet bleibt – warum, steht in
[Abschnitt 2](#2-wie-es-funktioniert-in-einer-minute).

## 2. Wie es funktioniert (in einer Minute)

Auf deinem Fernseher stehen noch die leeren Kacheln von Apps, deren Server abgeschaltet wurden. Eine davon – die Kachel mit
der Aufschrift **„Digital Concert Hall“** – ist in Wahrheit ein vollwertiger **HTML5-App-Container**: eine echte
Vollbild-App, die sich komplett mit den Tasten der Fernbedienung bedienen lässt (kein Mauszeiger). Beim Start holt sie ihre
Startseite aus dem Internet. Weil dieser Server weg ist, zeigt die Kachel normalerweise nichts.

Der Neolume-Helfer (**neosetup**) springt in deinem eigenen Netz ein:

1. Auf deinem Computer lässt der Helfer einen winzigen **Web-Dienst** und einen winzigen **DNS-Dienst** laufen (ein
   DNS-Dienst ist das „Adressbuch“, das Namen wie `beispiel.de` in Zahlen übersetzt).
2. Du sagst dem Fernseher, er soll deinen Computer als DNS benutzen. Wenn der Fernseher nun die Adresse genau dieser einen
   App nachschlägt, antwortet dein Computer und gibt der App-Kachel **dein Neolume** – im Vollbild, in 1080p, komplett
   über die Fernbedienung bedienbar. Jede andere Adresse reicht dein Computer unverändert durch, der Rest des Fernsehers
   verhält sich also ganz normal.
3. Der Helfer hat deine Plex-Anmeldung schon hinterlegt, Neolume öffnet darum **direkt mit deiner Bibliothek**.

**Wichtig:** Der Helfer muss **weiterlaufen**, solange du Neolume benutzt. Ist der Computer aus, hat der Fernseher
vorübergehend kein funktionierendes DNS und damit **kein Internet** – bis du entweder den Computer wieder einschaltest oder
das DNS am Fernseher zurück auf **Automatisch** stellst ([Abschnitt 9](#9-alles-rückgängig-machen)). Ein Mac mini, der
eingeschaltet bleibt, löst das elegant. Das ist der Preis dafür, eine stillgelegte App wiederzubeleben, und deshalb nennen
wir die ganze Methode *Für Fortgeschrittene / im Versuch*.

## 3. Den Helfer auf dem Computer einrichten

Der Helfer gehört zu **Neolume**. Du startest ihn einmal, um alles einzurichten; danach läuft er leise im Hintergrund
weiter.

1. Lade auf deinem Computer den Neolume-Helfer **neosetup** herunter und öffne ihn (die [Übersicht](../../README.de.md)
   verlinkt den Download für dein System).
2. Wähl die Option **Panasonic Viera (experimentell)**.
3. **Bei Plex anmelden.** Der Helfer zeigt einen kurzen Code und die Adresse **plex.tv/link**. Öffne diese Seite auf Handy
   oder Computer, melde dich mit deinem Plex-Konto an und tipp den Code ein. Dein Plex-Passwort tippst du **nur bei
   plex.tv** ein – nie am Fernseher. Hast du mehrere Server, wähl den gewünschten aus.
4. **Die Adresse des Fernsehers eintragen** (`<TV-IP>`). Du findest sie am Fernseher unter **Menü › Netzwerk ›
   Netzwerkstatus**; sie sieht aus wie vier Zahlen mit Punkten. Der Helfer antwortet nur diesem einen Fernseher.
5. Drück **Viera-Dienst starten**. Beim ersten Mal **lädt der Helfer einmalig das Viera-Paket** – die Datei
   `neolume-tv-viera.zip` mit Neolume für den Fernseher, ein paar MB – von der Release-Seite von Neolume auf GitHub und
   prüft es mit der Prüfsummen-Datei der Veröffentlichung (`SHA256SUMS`). Es ist ein eigener Download, weil nur
   Panasonic-Nutzer es brauchen. Danach startet der Helfer und zeigt **seine eigene Adresse** im Netz an (*Am Fernseher
   als DNS-Server eintragen*) – das ist dein `<HELPER-IP>`. **Schreib sie dir auf**, du brauchst sie am Fernseher im
   nächsten Schritt. Lass den Helfer laufen.

> 💡 **Kein Internet an diesem Computer oder GitHub gesperrt?** Dann lädst du das Paket selbst:
> 1. Öffne auf einem anderen Gerät die [Release-Seite von Neolume](https://github.com/itsab1989/neolume/releases), nimm
>    die Veröffentlichung mit **derselben Version** wie dein Helfer und lade die Datei **`neolume-tv-viera.zip`** herunter
>    (unter *Assets*). Hol sie auf den Computer, zum Beispiel per USB-Stick.
> 2. Drück in der Karte **Panasonic Viera** des Helfers auf **Viera-Paket selbst auswählen …** und wähl die Datei aus.
> 3. Der Helfer prüft, ob das Paket zu seiner Version passt, entpackt es und zeigt seine SHA-256-Prüfsumme. Wenn du
>    magst, vergleich sie mit der Zeile für `neolume-tv-viera.zip` in der Datei `SHA256SUMS` derselben Veröffentlichung.
>    Dann drück wie in Schritt 5 **Viera-Dienst starten**.
>
> Ein Paket einer anderen Version wird abgelehnt; die Meldung nennt beide Versionen – lade dann das Paket, das zu deinem
> Helfer passt.

> 💡 **Tipp:** Gib dem Helfer-Computer in deinem Router eine feste Adresse („DHCP-Reservierung“), damit sich `<HELPER-IP>`
> nach einem Neustart nicht ändert. Ändert sie sich doch einmal, wiederhol einfach
> [Abschnitt 4](#4-den-fernseher-auf-den-helfer-zeigen-lassen-dns) mit der neuen Zahl.

## 4. Den Fernseher auf den Helfer zeigen lassen (DNS)

Jetzt sagst du dem Fernseher, er soll deinen Helfer-Computer als DNS-Server benutzen. Das ist die einzige Einstellung, die
du am Fernseher änderst, und sie ist leicht wieder rückgängig zu machen.

![Skizze der Seite IP-/DNS-Einstellungen des Fernsehers: „DNS-Adresse ermitteln“ steht auf Manuell (1), als DNS-Adresse ist der Platzhalter <HELPER-IP> eingetragen (2), der Netzwerkstatus meldet eine erfolgreiche Verbindung (3); IP-Adresse und Gateway bleiben auf Automatisch](../img/viera-dns.de.svg)

1. Drück `MENÜ` auf der Fernbedienung.
2. Wähl links **Netzwerk** (Network) – es steht zwischen **Ton** (Sound) und **Timer** – und drück `OK`.
3. Wähl **Netzwerk-Verbindung** (Network Connection) › `OK`, dann die Schaltfläche **Manuell** (Manual) neben **Auto** ›
   `OK`.
4. Es erscheint eine Übersicht deiner Verbindung mit markiertem Verbindungstyp. Drück `OK`.
5. Bei der Frage **Aktuelle Einstellungen** (Current settings) wähl **Ja – Verbindung herstellen** (Yes – connect) › `OK`.
   - ⚠️ Wähl **nicht** „Nein – Einstellungen ändern“; das öffnet die WLAN-Liste. Landest du dort aus Versehen, wähl nichts
     aus und drück `ZURÜCK`.
6. Auf der Seite **IP-/DNS-Einstellungen** geh zur Zeile **DNS-Adresse ermitteln** (Obtain DNS Address) › `OK` ›
   **Manuell** (Manual) › `OK`.
7. Geh zur Zeile **DNS-Adresse** (DNS Address) › `OK`. Dann:
   - Drück die **BLAUE** Farbtaste, um **alles zu löschen** (die Hinweisleiste unten nennt sie).
   - Tipp dein `<HELPER-IP>` **dreistellig je Block** ein (zum Beispiel eine Adresse wie `198 051 100 010` – nimm deine
     eigenen Zahlen aus [Schritt 3.5](#3-den-helfer-auf-dem-computer-einrichten)). Jeder Block hat immer drei Ziffern;
     setz bei Bedarf führende Nullen davor.
   - Drück die **Pfeiltaste RUNTER** (`▼`), um das Feld zu verlassen. Das übernimmt den Wert – `OK` allein bleibt im
     Eingabemodus.
8. Lass alle anderen Zeilen (**IP-Adresse**, **Subnetzmaske**, **Gateway**) auf **Automatisch** (Automatic).
9. Wähl **Netzwerkstatus** (Network Status) › `OK`. Der Fernseher macht einen kurzen Test und sollte melden, dass die
   Verbindung mit dem Internet erfolgreich war.

Schlägt der Test fehl, prüf die Zahl noch einmal und stell sicher, dass der Helfer läuft
([Abschnitt 8](#8-fehlerbehebung)).

## 5. Die App öffnen und Neolume starten

1. Öffne die **Apps**-Übersicht des Fernsehers (die Taste oder Kachel, die deine App-Kacheln zeigt; bei vielen
   Viera-Modellen ist das die **APPS**-Taste auf der Fernbedienung).
2. Wähl die App-Kachel mit der Aufschrift **„Digital Concert Hall“** und drück `OK`.
   - Das ist nur die leere Kachel einer stillgelegten App; solange der Helfer läuft, lädt sie jetzt **dein Neolume**.
   - Der erste Start kann ein paar Sekunden dauern, während die Kachel die Seite lädt.
3. Neolume öffnet **direkt mit deiner Bibliothek**, weil der Helfer deine Plex-Anmeldung schon in
   [Schritt 3.3](#3-den-helfer-auf-dem-computer-einrichten) hinterlegt hat. Die Startseite zeigt Weiterschauen, Nächste
   Folgen und das Neueste aus deinen Bibliotheken.
4. Beweg dich mit den Pfeiltasten, öffne oder spiele mit `OK`, geh mit `ZURÜCK` zurück. Der nächste Abschnitt erklärt jede
   Taste.

Das war's – du hast jetzt Neolume als echte Vollbild-App auf einem Fernseher laufen, der alle seine Apps verloren hatte.

> 💡 **Ein Wort zur Geschwindigkeit.** Das ist ein Fernseher von 2016, und Neolume läuft in seiner alten eingebauten
> Web-Engine, fest auf 1080p. Darum wirkt es etwas langsamer als eine native App oder ein neuerer Fernseher – der erste
> Start und mal ein Bildschirm brauchen einen Moment länger. Damit es flüssig bleibt, stellt Neolume diesen Fernseher
> automatisch auf **weniger Animationen** um. Das ist hier normal; wir sagen die Geschwindigkeit lieber ehrlich, als sie
> schönzureden.

## 6. Die Fernbedienung benutzen

Neolume läuft hier im **Tasten-Modus**: Es reagiert auf die Tasten der Fernbedienung, und es gibt **keinen Mauszeiger**.
Jeder Bildschirm zeigt unten eine **Hinweisleiste** mit den Aktionen, die gerade möglich sind. Die Hinweisleiste zeigt
immer nur **Tasten, die wirklich funktionieren** (siehe den Hinweis unter der Tabelle).

**Spickzettel Fernbedienung**

| Taste | Was sie tut |
|---|---|
| Pfeiltasten (`▲ ▼ ◄ ►`) | Die Markierung bewegen |
| `OK` | Markiertes öffnen / Wiedergabe starten / bestätigen |
| `ZURÜCK` (↩, auch „Back“ genannt) | Einen Schritt zurück; von der Startseite aus verlässt es Neolume |
| Farbtasten **rot / grün / gelb / blau** | Die **Hauptaktionen**, unten in der Hinweisleiste gezeigt (z. B. als gesehen markieren oder Suche) – jeder Bildschirm beschriftet seine eigenen Farbtasten |
| Zahlentasten `0`–`9` | Eingeben (z. B. eine PIN oder zu einem Buchstaben in einer Bibliothek springen) |

> **Welche Tasten funktionieren?** Bei diesem Fernseher behält die Firmware die Tasten **INFO**, **OPTION** und **EXIT**
> für sich, die App bekommt sie also nie – sie tun in Neolume **nichts**. Das macht der Fernseher absichtlich, und genau
> deshalb zeigt die Hinweisleiste von Neolume nur die Tasten, die funktionieren (Pfeile, `OK`, `ZURÜCK` und die vier
> Farbtasten). Steht eine Taste nicht in der Hinweisleiste, hat sie auf diesem Bildschirm keine Aufgabe.

## 7. Am Laufen halten

- **Lass den Helfer-Computer eingeschaltet.** Neolume am Fernseher funktioniert nur, solange der Helfer läuft, denn die
  App-Kachel lädt Neolume von ihm, und der Helfer ist das DNS des Fernsehers. Ein Mac mini, der eingeschaltet bleibt, ist
  ideal.
- **Ist der Computer aus oder im Ruhezustand,** hat der Fernseher kein funktionierendes DNS und damit kein Internet (nicht
  nur kein Neolume). Schalte den Computer wieder ein, oder stell das DNS am Fernseher zurück auf **Automatisch**
  ([Abschnitt 9](#9-alles-rückgängig-machen)), bis du Neolume wieder brauchst.
- **Updates.** Die App-Kachel merkt sich die geladene Seite. Damit du eine neue Version von Neolume bekommst, schließ die
  App ganz (`ZURÜCK` von der Startseite) und öffne die Kachel **„Digital Concert Hall“** erneut; erscheint kein Update,
  schalte den Fernseher einmal ganz aus und wieder ein, damit die Kachel die Seite frisch lädt.
- **Im Alltag.** Einmal eingerichtet, musst du weder den Computer noch die Menüs wieder anfassen: Öffne einfach die
  App-Kachel aus der Apps-Übersicht und schau.

## 8. Fehlerbehebung

### Die App-Kachel zeigt einen schwarzen Bildschirm oder es passiert nichts
- Läuft der **Helfer** auf dem Computer, und ist der Computer **wach** (nicht im Ruhezustand)? Starte ihn bei Bedarf neu.
- Sind Fernseher und Computer im **selben Heimnetz** (kein Gast-WLAN)? Manche Router trennen WLAN-Geräte voneinander
  („Client-Isolation“ / „AP-Isolation“) – schalt das für dein Netz aus.
- Prüf die DNS-Zahl am Fernseher ([Abschnitt 4](#4-den-fernseher-auf-den-helfer-zeigen-lassen-dns)): Sie muss genau dein
  `<HELPER-IP>` sein, dreistellig je Block.
- Schalte den Fernseher einmal ganz aus und wieder ein und öffne dann die Kachel erneut.

### Die App meldet, sie sei „nicht verfügbar“, oder zeigt einen Fehler des ursprünglichen Dienstes
- Das heißt fast immer, dass der Fernseher den Helfer **nicht** erreicht hat und die leere Kachel auf das Internet
  zurückgefallen ist. Prüf, ob der Helfer läuft und ob **DNS-Adresse ermitteln** auf **Manuell** mit dem richtigen
  `<HELPER-IP>` steht.
- Führ **Menü › Netzwerk › Netzwerkstatus** noch einmal aus – der Test sollte bestehen.

### Der ganze Fernseher hat kein Internet
- Wahrscheinlich ist der Helfer-Computer aus oder im Ruhezustand, der Fernseher hat also kein DNS. Schalte ihn wieder ein,
  oder stell das DNS am Fernseher zurück auf **Automatisch** ([Abschnitt 9](#9-alles-rückgängig-machen)).

### Das Bild ruckelt oder ein Video spielt nicht
- Dieser Fernseher spielt **H.264 (AVC)**-Video flüssig bis 1080p. Eine Datei in einem anderen Format spielt
  möglicherweise nicht. Wo dein Plex-Server es anbietet, hilft es, eine H.264-Fassung zu wählen.

### Eine Taste tut nichts
- Schau in die **Hinweisleiste** unten: Nur die dort gezeigten Tasten tun auf diesem Bildschirm etwas. `INFO`, `OPTION`
  und `EXIT` erreichen die App nie ([Abschnitt 6](#6-die-fernbedienung-benutzen)).

### Der Helfer meldet, dass sich das Viera-Paket nicht laden ließ
- Der Computer hat GitHub nicht erreicht (kein Internet, eine Firewall oder ein Proxy), oder die Veröffentlichung hat das
  Paket noch nicht. Versuch es später erneut oder lade es selbst mit **Viera-Paket selbst auswählen …** (siehe den Tipp in
  [Abschnitt 3](#3-den-helfer-auf-dem-computer-einrichten)).
- „Stimmt nicht mit ihrer Prüfsumme überein“: Der Download war beschädigt oder verändert und wurde verworfen. Versuch es
  einfach noch einmal.

### Die Adressen wiederfinden
- `<TV-IP>` und das Testergebnis: **Menü › Netzwerk › Netzwerkstatus** am Fernseher.
- `<HELPER-IP>`: Das Helfer-Fenster zeigt sie; oder schau die Adresse des Computers in deinem Router nach.

Kommst du nicht weiter? [Eröffne ein Issue](https://github.com/itsab1989/neolume/issues) mit deinem Fernsehermodell, der
Firmware-Version und dem, was du auf dem Bildschirm siehst.

## 9. Alles rückgängig machen

Alles hier lässt sich rückgängig machen, und am System des Fernsehers wird nie etwas dauerhaft verändert.

1. **Stell das DNS des Fernsehers zurück auf Automatisch.** Am Fernseher: **Menü › Netzwerk › Netzwerk-Verbindung ›
   Manuell › IP-/DNS-Einstellungen** › **DNS-Adresse ermitteln** › **Automatisch** (Automatic). Der Fernseher benutzt dann
   wieder deinen Router und hat auch dann normales Internet, wenn der Helfer aus ist. Das ist die eine Einstellung, die du
   rückgängig machen musst.
2. **Beende den Helfer** auf dem Computer, wann immer du magst (schließ ihn). Solange er aus ist, denk daran, dass der
   Fernseher kein eigenes DNS hat, bis du Schritt 1 gemacht hast.
3. **Den Zugang bei Plex entfernen (optional).** Öffne auf plex.tv **Konto › Autorisierte Geräte** (Account › Authorized
   Devices) und entferne das Gerät, das der Helfer angelegt hat, um seinen Zugriff auf deinen Server aufzuheben.

Die Kachel **„Digital Concert Hall“** wird einfach wieder zur leeren Kachel, genau wie vorher.
