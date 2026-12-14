# Installing Neolume on an older Panasonic Viera Smart TV – step by step

[Deutsche Fassung](tv-viera.de.md) · [FAQ](../FAQ.md) · [Samsung 2014 guide](../INSTALL.md) · [Android TV guide](android-tv.md) · [Mac guide](mac.md) · [Back to the overview](../../README.md)

This guide is written for people **without any technical background**. Follow it from top to bottom; every button on the
remote and every menu on the TV is named, and the important screens are shown as drawings. Plan about **30 minutes** the
first time – most of it is running one small helper program on a computer and typing one address on the TV.

> ⚠️ **Advanced / Experimental.** This is a *repair* method for a TV you own. Older Panasonic Viera Smart TVs (around
> 2015–2016, e.g. the TX-xxDS600 series, firmware 3.040) lost their built-in apps when the old Smart-TV app servers were
> switched off. This method brings **one** of those empty app tiles back to life and points it at **your own** Neolume
> instead – on **your own** home network. It needs a computer that stays on, and it changes one network setting on the TV.
> Nothing on the TV is permanently modified; you can undo it at any time ([section 9](#9-undoing-everything)).

> **Not affiliated with, endorsed by, or connected to Panasonic or any app vendor.** Neolume is an independent
> interoperability and repair project. Product names and the names of apps on your TV are used only to tell you which
> on-screen entry to select. No manufacturer trademarks or logos are used as branding, and nothing here implies any
> partnership or approval.

> 🧪 **This platform is new and experimental.** It was tested on a **Panasonic Viera TX-32DS600 (firmware 3.040)**:
> the Neolume home screen, your libraries, navigation with the remote (arrows, OK, Return), direct play of H.264 video at
> 1080p and the colour-key actions all work. Other areas still need more testing. The table *Which TVs work?* in the
> [overview](../../README.md) shows the current state.

> **How to read this guide**
> - `THIS` means a **button on the remote** (for example `OK`, `RETURN`).
> - **This** means a **word on the screen** that you select.
> - › means "then choose" (for example **Menu › Network**).
> - The TV's menus follow the TV's language. The English names are given here, with the German name in brackets where it
>   helps. If your TV says something slightly different, pick the closest match.
> - Placeholders in `<angle brackets>` stand for your own values: `<HELPER-IP>` is the address of your helper computer,
>   `<TV-IP>` is the address of the TV. Type the real numbers, not the brackets.
> - The **drawings** are simplified sketches, not photos. Orange numbers show the order of the steps. **Grey bars** stand
>   for entries you do not need – your TV shows text there.
> - A step marked *(to be verified)* has not yet been checked word for word on a real TV in English. If what you see
>   differs, please tell us in an [issue](https://github.com/itsab1989/neolume/issues) so we can fix the guide.

![Sketch of a TV remote: the arrow buttons with OK, the Return/Back button and the four colour keys are outlined in orange; the number keys are grey; INFO, OPTION and EXIT are dimmed because they do nothing in this app](../img/viera-remote.en.svg)

## Contents

1. [What you need](#1-what-you-need)
2. [How it works (in one minute)](#2-how-it-works-in-one-minute)
3. [Set up the helper on your computer](#3-set-up-the-helper-on-your-computer)
4. [Point the TV at the helper (DNS)](#4-point-the-tv-at-the-helper-dns)
5. [Open the app and start Neolume](#5-open-the-app-and-start-neolume)
6. [Using the remote](#6-using-the-remote)
7. [Keeping it running](#7-keeping-it-running)
8. [Troubleshooting](#8-troubleshooting)
9. [Undoing everything](#9-undoing-everything)

---

## 1. What you need

- ✅ An **older Panasonic Viera Smart TV** that has lost its apps (around 2015–2016, e.g. the TX-xxDS600 series,
  firmware 3.040), connected to your home network and still showing an **Apps** screen with app tiles on it.
- ✅ A **computer that can stay switched on** in the **same home network** as the TV – a **Mac mini** is ideal because it
  is small, quiet and sips power. A laptop that stays plugged in and awake works too.
- ✅ A **Plex Media Server** in the **same home network** – ideally your own: that is what was tested.
- ✅ Your **Plex account** (e-mail and password, or Google/Apple sign-in).
- ✅ The TV **remote** and a few minutes to type one address on the TV.

No Plex Pass is needed, and nothing is installed on your Plex server. Unlike the Android TV or Mac apps, this method
**does** need a computer that stays on – see [section 2](#2-how-it-works-in-one-minute) for why.

## 2. How it works (in one minute)

Your TV still has the empty tiles of apps whose servers were switched off. One of them – the tile labelled
**"Digital Concert Hall"** – is in fact a full **HTML5 app container**: a real full-screen app that the remote controls
with its buttons (no mouse pointer). When it starts, it fetches its start page from the internet. Because that server is
gone, the tile normally shows nothing.

The Neolume helper (**neosetup**) steps in on your own network:

1. On your computer, the helper runs a tiny **web service** and a tiny **DNS service** (a DNS service is the "address
   book" that turns names like `example.com` into numbers).
2. You tell the TV to use your computer as its DNS. Now, when the TV looks up that one app's address, your computer
   answers and hands the app tile **your Neolume** instead – full-screen, in 1080p, controlled entirely by the remote.
   Every other address the TV looks up is passed straight through, so the rest of the TV behaves normally.
3. The helper has already stored your Plex sign-in, so Neolume opens **straight at your library**.

**Important:** the helper has to **keep running** while you use Neolume. If the computer is off, the TV temporarily has no
working DNS, so it has **no internet** until you either switch the computer back on or set the TV's DNS back to
**Automatic** ([section 9](#9-undoing-everything)). A Mac mini that stays on solves this nicely. This is the trade-off of
reviving a discontinued app, and it is why we label the whole method *Advanced / Experimental*.

## 3. Set up the helper on your computer

The helper is part of **Neolume**. You run it once to set everything up; afterwards it keeps running quietly in the
background.

1. On your computer, download and open the Neolume helper **neosetup** (the [overview](../../README.md) links to the
   download for your system).
2. Choose the option **Panasonic Viera (experimental)**.
3. **Sign in to Plex.** The helper shows a short code and the address **plex.tv/link**. On your phone or computer open
   that page, sign in with your Plex account and type the code. You type your Plex password **only on plex.tv** – never on
   the TV. If you have more than one server, choose the one you want.
4. **Enter the TV's address** (`<TV-IP>`). You can read it on the TV under **Menu › Network › Network Status**
   (Menü › Netzwerk › Netzwerkstatus); it looks like four numbers with dots. The helper only answers to this one TV.
5. Press **Start Viera service**. The first time, the helper **downloads the Viera package once** – the file
   `neolume-tv-viera.zip` with Neolume for the TV, a few MB – from the Neolume release page on GitHub and checks it
   against the release's checksum file (`SHA256SUMS`). It is a separate download because only people who use a
   Panasonic TV need it. After that, the helper starts and shows **its own address** on your network (*Enter this as the
   DNS server on the TV*) – this is your `<HELPER-IP>`. **Write it down**; you need it on the TV in the next step. Leave
   the helper running.

> 💡 **No internet on this computer, or GitHub blocked?** Load the package by hand instead:
> 1. On another device, open the [Neolume releases page](https://github.com/itsab1989/neolume/releases), pick the
>    release with the **same version** as your helper, and download the file **`neolume-tv-viera.zip`** (under
>    *Assets*). Bring it over to the computer, for example on a USB stick.
> 2. In the helper's **Panasonic Viera** card, press **Choose the Viera package yourself …** and select the file.
> 3. The helper checks that the package matches its version, unpacks it and shows its SHA-256 checksum. If you like,
>    compare it with the line for `neolume-tv-viera.zip` in the file `SHA256SUMS` of the same release. Then press
>    **Start Viera service** as in step 5.
>
> A package of another version is refused with a message that names both versions – then download the one that
> matches your helper.

> 💡 **Tip:** give the helper computer a fixed address in your router ("DHCP reservation"), so `<HELPER-IP>` does not
> change after a restart. If it ever does change, just repeat [section 4](#4-point-the-tv-at-the-helper-dns) with the new
> number.

## 4. Point the TV at the helper (DNS)

Now you tell the TV to use your helper computer as its DNS server. This is the only setting you change on the TV, and it
is easy to undo.

![Sketch of the TV's IP/DNS settings page: Obtain DNS Address set to Manual (1), DNS Address set to the placeholder <HELPER-IP> (2), Network Status reporting a successful connection (3); IP Address and Gateway stay on Automatic](../img/viera-dns.en.svg)

1. Press `MENU` on the remote.
2. On the left, choose **Network** (Netzwerk) – it sits between **Sound** (Ton) and **Timer** – and press `OK`.
3. Choose **Network Connection** (Netzwerk-Verbindung) › `OK`, then the button **Manual** (Manuell) next to **Auto** ›
   `OK`.
4. An overview of your connection appears with your connection type highlighted. Press `OK`.
5. At the question **Current settings** (Aktuelle Einstellungen), choose **Yes – connect** (Ja – Verbindung herstellen)
   › `OK`.
   - ⚠️ Do **not** choose "No – change settings"; that opens the Wi-Fi list. If you land there by accident, select nothing
     and press `RETURN`.
6. On the **IP/DNS settings** page, go to the row **Obtain DNS Address** (DNS-Adresse ermitteln) › `OK` › **Manual**
   (Manuell) › `OK`.
7. Go to the row **DNS Address** (DNS-Adresse) › `OK`. Then:
   - Press the **BLUE** colour key to **clear everything** (the on-screen hint bar names it).
   - Type your `<HELPER-IP>` as **three digits per block** (for example an address like `198 051 100 010` – use your own
     numbers from [step 3.5](#3-set-up-the-helper-on-your-computer)). Each block always has three digits; add leading
     zeros where needed.
   - Press the **DOWN arrow** (`▼`) to leave the field. This saves the value – pressing `OK` alone keeps you in typing
     mode.
8. Leave every other row (**IP Address**, **Subnet Mask**, **Gateway**) on **Automatic** (Automatisch).
9. Choose **Network Status** (Netzwerkstatus) › `OK`. The TV runs a quick test and should report that the connection to
   the internet was successful.

If the test fails, check the number again and make sure the helper is running ([section 8](#8-troubleshooting)).

## 5. Open the app and start Neolume

1. Open the TV's **Apps** screen (the button or tile that shows your app tiles; on many Viera models it is the
   **APPS** button on the remote).
2. Select the app tile called **"Digital Concert Hall"** and press `OK`.
   - This is only the empty tile of a discontinued app; with the helper running, it now loads **your Neolume** instead.
   - The first start can take a few seconds while the tile loads the page.
3. Neolume opens **straight at your library**, because the helper already stored your Plex sign-in in [step 3.3](#3-set-up-the-helper-on-your-computer).
   Home shows Continue Watching, Up Next and what is new in your libraries.
4. Move around with the arrow buttons, open or play with `OK`, and go back with `RETURN`. The next section explains every
   button.

That's it – you now have Neolume running as a real, full-screen app on a TV that had lost all its apps.

> 💡 **A word on speed.** This is a 2016 TV, and Neolume runs inside its old built-in web engine, forced to 1080p. It
> therefore feels a little slower than a native app or a newer TV – the first start and the odd screen can take an extra
> moment. To keep things smooth, Neolume automatically switches this TV to **fewer animations**. That is normal here; we
> would rather be honest about the speed than oversell it.

## 6. Using the remote

Neolume runs here in **key mode**: it reacts to the remote's buttons, and there is **no mouse pointer**. Every screen
shows a **hint bar** at the bottom with the actions that are available right now. The hint bar only ever shows **keys that
actually work** on this TV (see the note below the table).

**Remote cheat sheet**

| Button | What it does |
|---|---|
| Arrow buttons (`▲ ▼ ◄ ►`) | Move the highlight |
| `OK` | Open the highlighted item / start playback / confirm |
| `RETURN` (↩, also called Back) | Go back one step; from Home it leaves Neolume |
| Colour keys **red / green / yellow / blue** | The **main actions**, shown in the hint bar at the bottom (for example mark as watched, or search) – each screen labels its own colour keys |
| Number keys `0`–`9` | Type (for example a PIN, or jump to a letter in a library) |

> **Which keys work?** On this TV the firmware keeps the **INFO**, **OPTION** and **EXIT** buttons for itself, so the app
> never receives them – they do **nothing** in Neolume. That is deliberate on the TV's side, and it is exactly why
> Neolume's hint bar only shows the keys that do work (arrows, `OK`, `RETURN` and the four colour keys). If a button is
> not in the hint bar, it has no job on that screen.

## 7. Keeping it running

- **Leave the helper computer on.** Neolume on the TV only works while the helper is running, because the app tile loads
  Neolume from it and the helper is the TV's DNS. A Mac mini that stays on is ideal.
- **If the computer is off or asleep,** the TV has no working DNS and therefore no internet (not just no Neolume). Switch
  the computer back on, or set the TV's DNS back to **Automatic** ([section 9](#9-undoing-everything)) until you need
  Neolume again.
- **Updates.** The app tile remembers the page it loaded. To make sure you get a new version of Neolume, close the app
  fully (`RETURN` from Home) and open the **"Digital Concert Hall"** tile again; if an update does not appear, switch the
  TV fully off and on once so the tile loads the page fresh.
- **Everyday use.** Once set up, you don't touch the computer or the menus again: just open the app tile from the Apps
  screen and watch.

## 8. Troubleshooting

### The app tile shows a black screen or nothing happens
- Is the **helper running** on the computer, and is the computer **awake** (not asleep)? Start it again if needed.
- Are the TV and the computer in the **same home network** (not a guest Wi-Fi)? Some routers isolate Wi-Fi devices from
  each other ("client isolation" / "AP isolation") – turn that off for your network.
- Re-check the DNS number on the TV ([section 4](#4-point-the-tv-at-the-helper-dns)): it must be exactly your
  `<HELPER-IP>`, three digits per block.
- Switch the TV fully off and on once, then open the tile again.

### The app says it is "unavailable" or shows an error from the original service
- This almost always means the TV did **not** reach the helper, so the empty tile fell back to the internet. Check the
  helper is running and that **Obtain DNS Address** is on **Manual** with the right `<HELPER-IP>`.
- Run **Menu › Network › Network Status** again – it should pass.

### The whole TV has no internet
- The helper computer is probably off or asleep, so the TV has no DNS. Switch it back on, or set the TV's DNS back to
  **Automatic** ([section 9](#9-undoing-everything)).

### The picture stutters or a video won't play
- This TV plays **H.264 (AVC)** video smoothly at up to 1080p. A file in another format may not play. Where your Plex
  server offers it, choosing an H.264 version helps.

### A button does nothing
- Check the **hint bar** at the bottom: only the buttons shown there do something on that screen. `INFO`, `OPTION` and
  `EXIT` never reach the app ([section 6](#6-using-the-remote)).

### The helper says the Viera package could not be loaded
- The computer could not reach GitHub (no internet, a firewall or a proxy), or the release does not have the package yet.
  Try again later, or load it by hand with **Choose the Viera package yourself …** (see the tip in
  [section 3](#3-set-up-the-helper-on-your-computer)).
- "Does not match its checksum": the download was damaged or altered and was thrown away. Simply try again.

### Finding the addresses again
- `<TV-IP>` and the test result: **Menu › Network › Network Status** on the TV.
- `<HELPER-IP>`: the helper window shows it; or look up the computer's address in your router.

Still stuck? [Open an issue](https://github.com/itsab1989/neolume/issues) with your TV model, the firmware version and
what you see on the screen.

## 9. Undoing everything

Everything here is reversible, and the TV's system is never permanently changed.

1. **Put the TV's DNS back to Automatic.** On the TV: **Menu › Network › Network Connection › Manual › IP/DNS settings** ›
   **Obtain DNS Address** › **Automatic** (Automatisch). The TV then uses your router again and has normal internet even
   when the helper is off. This is the one setting you need to undo.
2. **Stop the helper** on the computer whenever you like (close it). While it is stopped, remember the TV has no DNS of
   its own until you did step 1.
3. **Remove the access on Plex (optional).** On plex.tv, open **Account › Authorized Devices** and remove the device the
   helper added, to cancel its access to your server.

The **"Digital Concert Hall"** tile simply goes back to being an empty tile, exactly as before.
