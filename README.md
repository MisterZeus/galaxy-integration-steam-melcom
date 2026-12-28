# Steam Integration Plugin for GOG Galaxy 2.1+ (64-bit)

This plugin imports your Steam library into GOG Galaxy 2.1+ 64-bit. Based on the original community integration, it has been updated for the current GOG Galaxy client and Python 3.13, with improved support for large libraries.

> **☕ Optional support**
>
> This integration is free and will remain free. If you'd like to support my work, you're welcome to [☕ buy me a coffee through PayPal](https://paypal.me/melcom2630). Support is entirely optional and always appreciated.

> [!NOTE]
> This is a fork of [melcom's plugin](https://github.com/melcom-creations/galaxy-integration-steam) that fixes lost connections, speeds up syncing and needs fewer libraries. See the [changelog](CHANGELOG.md) for details. Please report problems with this version here, not to melcom.

The steps below are for Windows. Dependencies are bundled; no separate Python installation is needed.

[Installation](#-installation) | [First Start](#-first-start-and-initial-sync) | [Troubleshooting](#-troubleshooting) | [Support & Feedback](#-support--feedback)

## ✨ Features

* Imports your owned Steam games into GOG Galaxy
* Links owned DLCs to their parent games
* Syncs achievements, including those of DLCs, through Steam's current Player service
* Syncs game time
* Detects locally installed Steam games
* Launches, installs, and uninstalls games through Steam
* Lets you sign in with a QR code and the Steam app instead of a password
* Logs in again by itself after a lost connection
* Tells you what it is doing through Windows notifications and a plain status file
* Protects your saved Steam login with Windows' own encryption

> [!NOTE]
> The plugin is built for Windows. macOS is untested, and there you would have to sign in to Steam every time, because the login is only saved on Windows.

## 📦 Installation

1. Close GOG Galaxy completely, including the system tray application.
2. Get the ZIP archive. To build it from this repository, run `python build.py` (Python 3.13, nothing else needed).
3. Move any existing `steam_...` folder out of the folder below, then extract the plugin folder from the ZIP archive into it:

   ```text
   %localappdata%\GOG.com\Galaxy\plugins\installed\
   ```

Place `manifest.json` directly inside this folder, without an extra nested plugin folder:

```text
%localappdata%\GOG.com\Galaxy\plugins\installed\steam_ca27391f-2675-49b1-92c0-896d43afa4f8\
```

> [!IMPORTANT]
> Do not place backup copies of this plugin inside the `plugins\installed` directory. GOG Galaxy scans every folder inside this directory during startup, so duplicate plugin folders can cause GUID conflicts or load an outdated version.

melcom's Plugin Updater ignores this version, so it won't replace it.

**Next step:** Continue with [First Start and Initial Sync](#-first-start-and-initial-sync).

## 🚀 First Start and Initial Sync

For the first synchronization after installing or updating the plugin:

1. Start Steam and keep it open.
2. Start GOG Galaxy.
3. Connect the Steam integration through **Settings -> Integrations** if necessary.
4. Open the account menu in the top-right corner and select **Sync integrations**.
5. Wait until the synchronization has finished.

Achievements and play times arrive game by game in the background, most recently played games first. The first synchronization takes longest: later ones only ask Steam about games you have played since. A game that Steam doesn't answer for is tried three times, and again at the next synchronization.

### Signing in with a QR Code

1. Choose **Sign in with a QR code** in the Steam sign-in window. The code opens in your web browser. **Show the code here** shows it in Galaxy's window instead.
2. Open the Steam app on your phone, tap the Steam Guard shield and scan the code.
3. Approve the sign-in. It is listed as "(GOG Galaxy)" with your computer's name.

The page comes from the plugin itself and can only be opened on your computer. You can end the plugin's access at any time by removing that device in Steam's account settings.

### Demos and Playtests

Demos and playtests are not imported by default. To import them, tick **Also import demos and playtests** on the first page when you sign in to Steam.

To change this later without signing in again:

1. Close Galaxy and open this file in Notepad. The plugin creates it when it first starts.

   ```text
   %LOCALAPPDATA%\GOG.com\Galaxy\Configuration\plugins\steam\settings.ini
   ```

2. Change `import_demos = no` to `import_demos = yes` and save the file.
3. Start Galaxy.

Tools, soundtracks and videos are never imported, so Steam's total for your library can be higher than Galaxy's. The plugin log shows how many items of each type were skipped.

### Notifications and Status File

Galaxy doesn't let plugins show messages in its main window, so this plugin uses Windows notifications. They tell you when:

* you are signed in and your library is imported, each time Galaxy starts
* games were added or removed
* the connection to Steam is lost and restored (interruptions that end at once are not mentioned)
* you have to sign in to Steam again

To switch them off, change `notifications = yes` to `notifications = no` in `settings.ini` (see above) and restart Galaxy. Windows' own Do Not Disturb applies too.

If none appear, look in **Windows Settings -> System -> Notifications** for "Steam in GOG Galaxy". If the settings there are locked, a policy on the computer blocks notifications for all apps.

Windows needs to know the sender's name, so the plugin registers it under `HKEY_CURRENT_USER\Software\Classes\AppUserModelId\MisterZeus.GalaxySteamPlugin`. You can delete that key after removing the plugin.

`status.txt` in the same folder lists all messages with their times, also when notifications are off.

## ⚠️ Known Limitations

### 🏆 Achievement Metadata Depends on GOG Galaxy Servers

The Steam integration can import and sync unlocked achievements, but achievement metadata such as names, descriptions, icons, and total counts is provided by GOG Galaxy backend services.

If GOG has not yet updated this metadata for newer DLCs or game updates, achievements may not immediately appear correctly in the Galaxy interface even when the plugin import has completed successfully.

No plugin action is usually required. The display updates after GOG refreshes the achievement metadata on its servers.

## 🛠️ Troubleshooting

Restart Galaxy and the store app and try one synchronization. If the problem remains, collect a fresh log. A database reset is not required for this.

### 🧪 Create a Fresh Diagnostic Log

1. Close GOG Galaxy completely, including the system tray application.
2. Open `%ProgramData%\GOG.com\Galaxy\logs\`. Move the existing `plugin-steam-ca27391f-2675-49b1-92c0-896d43afa4f8.log` to a backup folder outside this directory, if present. Leave other logs in place.
3. Start Steam. Start Galaxy, reproduce the problem once, then close Galaxy completely to finish writing the log.
4. Check the log for anything you don't want to share. It should not contain names or your login, but it does contain some app IDs.
5. Send the newly created plugin log, not the entire folder. Include the plugin and Galaxy versions, your steps, the expected and actual result, and whether the problem can be reproduced.

See [Support & Feedback](#-support--feedback) for contact options.

### 🔄 Reset Plugin Storage (Last Resort)

Use this only if restarting and synchronizing do not help, or when requested for troubleshooting. Cached library data and local playtime may be lost; signing in again may be required. Keep the backup.

1. Close GOG Galaxy completely, including the system tray application.
2. Open `%ProgramData%\GOG.com\Galaxy\storage\plugins\`.
3. Find the active `steam_...-storage.db` file for your Galaxy account. If unsure which file is correct, stop. Leave other integrations' databases unchanged.
4. Append `.old` to its name. If that backup already exists, use an unused suffix; never overwrite it.
5. Start Steam. Start Galaxy, reconnect if necessary, and select **Sync integrations** once. Wait until it finishes.

To undo: close Galaxy, rename the new database to an unused backup name, then restore the saved database's original name. Never restore it while Galaxy is running.

## 🧪 Development

`src` is the complete plugin, including its libraries in `src/modules`. To run the tests, which use a simulated Steam server:

```text
python -S -m unittest discover -t . -s tests
```

## 🙏 Credits

**Original Community Integration**  
Friends of Galaxy  
[Friends of Galaxy Steam integration](https://github.com/FriendsOfGalaxy/galaxy-integration-steam)

**Authorization Flow Contributions**  
ABaumher  
[ABaumher on GitHub](https://github.com/ABaumher)

**64-bit Port, Maintenance and Improvements**  
melcom

## 📚 References

This integration is based on and inspired by several open-source projects and community resources.

* [SteamKit](https://github.com/SteamRE/SteamKit)
* [ValuePython/steam](https://github.com/ValuePython/steam)
* [prncc/steam-scraper](https://github.com/prncc/steam-scraper)
* [rhaarm/steam-scraper](https://github.com/rhaarm/steam-scraper)
* [mulhod/steam_reviews](https://github.com/mulhod/steam_reviews)
* [summersb92/aeolipile](https://github.com/summersb92/aeolipile)
* [rcpoison/steam-scraper](https://github.com/rcpoison/steam-scraper)
* [chmccc/steam-scraper](https://github.com/chmccc/steam-scraper)

## ❤️ Special Thanks from melcom

I want to take a moment to thank the people who kept me going during this intense development phase:

* A huge thank you to my friend [**Hustlefan**](https://www.gog.com/u/Hustlefan). Over the past few days, you've been much more than just moral support. You gave me the encouragement I needed, patiently put up with all my Discord spam, and helped beta test the plugins. I'm really happy that you're pleased with the results. Thanks so much for all your support, my friend.

* And a big thank you to my girlfriend [**Florence H.** (fl0H0815)](https://www.gog.com/u/Florence_Heart). While she was enjoying the good life at her parents' place - complete with air conditioning and a huge swimming pool - she kept my spirits up by sending me photos of herself, her friends, her parents, and even her parents' dog. She reminded me that there's a wonderful world outside of a code editor every now and then... 🙈

  *Now that's what I call real support.* ❤️

* A special thank you to GOG community member [**nickpeyon**](https://www.gog.com/u/nickpeyon), with whom I had extensive email conversations. Your massive Steam game collection helped inspire the direction for several of the large-library improvements in this project.

Thank you all for having my back!

## 🤝 Support & Feedback

This version is maintained at [MisterZeus/galaxy-integration-steam-melcom](https://github.com/MisterZeus/galaxy-integration-steam-melcom). Please don't contact melcom about it.

Before reporting a problem, follow [Troubleshooting](#-troubleshooting) and prepare a fresh Steam plugin log with a detailed description.
