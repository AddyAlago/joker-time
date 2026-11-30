# Install Joker Time on your watch

[Project README](../README.md) · [Card-art sizes and setup](../assets/README.md)

This guide uses **Windows PowerShell** and a Wear OS watch with wireless
debugging. Requires **Wear OS 5 / Android API 34 or newer**. A Pixel Watch 5 is
supported. This repository includes source code and original placeholder cards;
you build the APK on your computer. No game artwork or prebuilt APK is supplied.

## 1. Download the project

On [the repository page](https://github.com/AddyAlago/joker-time), select
**Code → Download ZIP** and extract it. Open PowerShell in the extracted folder
that contains `README.md`, `tools/`, and `watchface/`.

Alternatively, if Git is installed:

```powershell
git clone https://github.com/AddyAlago/joker-time.git
cd joker-time
```

All commands below run from this project folder.

## 2. Install the build tools

Install **Python 3.11 or newer** and **Android Studio**. In Android Studio's
SDK Manager, install:

- **Android SDK Platform 36** under SDK Platforms.
- **Android SDK Build-Tools 36.0.0** under SDK Tools. Enable **Show Package
  Details** if you need to choose that version.
- **Android SDK Platform-Tools**, which provides `adb`.

The commands below use Android Studio's bundled JDK and the default SDK location.
Adjust the paths if you installed either elsewhere.

```powershell
python --version
python -m pip install -r requirements.txt
$env:JAVA_HOME = 'C:/Program Files/Android/Android Studio/jbr'
$env:ANDROID_HOME = "$env:LOCALAPPDATA/Android/Sdk"
```

If `python` is not recognized, reopen PowerShell after installation or use
`py -3` in place of `python` in these commands.

## 3. Choose the artwork

You can skip this step to use the original placeholder deck.

For custom artwork, put upright **71 × 95 px** PNGs, or **142 × 190 px** PNGs,
under `assets/local/`. See the **[card-art guide](../assets/README.md)** for exact
filenames and directories. Every image is optional; missing images use the
included placeholders. Do not put a sprite sheet in place of a single card.

## 4. Build the APK

```powershell
python tools/build.py
```

This generates the card resources and native watch-face XML, creates a preview,
and signs the development APK. The result is:

```text
artifacts/joker-time-debug.apk
```

If your artwork is stored outside the repository, use:

```powershell
python tools/build.py --art-dir 'C:/MyPrivateArt'
```

That folder must contain the same `cards/`, `zeros/`, and optional directories
described in the art guide. Keep `artifacts/joker-time-debug.keystore` locally:
the same key is needed to update an existing installation.

## 5. Enable wireless debugging on the watch

1. Connect the watch and computer to the **same Wi-Fi network**.
2. On the watch, open **Settings → System → About → Versions** and tap
   **Build number seven times** to enable Developer options.
3. Open **Developer options** in Settings (on some versions, under System).
   Enable **ADB debugging** and **Wireless debugging**; accept any prompts.
4. In **Wireless debugging**, select **Pair new device**. Keep this screen open.
   It shows a pairing IP address/port and a six-digit code.

See [Google's developer-options guide](https://developer.android.com/studio/debug/dev-options)
and [Wear OS wireless-debugging guide](https://developer.android.com/training/wearables/get-started/debug-wifi).

## 6. Pair, then connect

Set the ADB path in PowerShell:

```powershell
$adb = "$env:ANDROID_HOME/platform-tools/adb.exe"
```

Replace `WATCH_IP:PAIRING_PORT` with the address on **Pair new device**:

```powershell
& $adb pair WATCH_IP:PAIRING_PORT
```

Enter the six-digit code when prompted. After pairing succeeds, return to the
main **Wireless debugging** screen. Use the **IP address and port on that
screen** for the connection command:

```powershell
& $adb connect WATCH_IP:DEBUGGING_PORT
& $adb devices -l
```

**The pairing port and connection port are usually different.** For example,
pairing might use `192.168.1.50:45163`, while connecting uses
`192.168.1.50:46043`. These are examples, not your watch's actual address.
The device list should show your connected watch with status `device`.

## 7. Install and activate

Use the same address passed to `adb connect`:

```powershell
.\tools\install.ps1 -Serial 'WATCH_IP:DEBUGGING_PORT' -Activate
```

This installs Joker Time and requests activation. If it is not selected
automatically, long-press your current watch face, choose **Add watch face**,
and select **Joker Time**. Long-press again to edit the three complications.

If PowerShell blocks the helper script, use ADB directly instead:

```powershell
& $adb -s 'WATCH_IP:DEBUGGING_PORT' install --no-incremental -r '.\artifacts\joker-time-debug.apk'
```

Then select Joker Time on the watch manually. You do not need to change your
computer's script execution policy.

## Update the face or change its cards

1. Edit the files under `assets/local/` or change the design configuration.
2. Run `python tools/build.py` again (include `--art-dir` if you used it before).
3. Reconnect to the watch if necessary. Its connection port may have changed.
4. Run the install command from step 7 again.

An update uses the same local signing key and package ID,
`dev.addyalago.jokertime`. Installing to a phone does not install the face on a
watch; connect directly to the watch.

## Preview before installing

After a successful build:

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

Open **http://127.0.0.1:8765/preview/**. Stop the server with **Ctrl+C** when
finished. Browser complication values are examples; actual data comes from
the providers selected on the watch.

## Troubleshooting

| Problem | Check |
| --- | --- |
| Missing SDK component | Install platform 36 and build-tools 36.0.0; check `ANDROID_HOME`. |
| Java not found | Check that `JAVA_HOME/bin/java.exe` exists. |
| Pairing fails | Keep Pair new device open; use its current port and code. |
| Connection fails | Use the main Wireless debugging screen's port, the same Wi-Fi, and accept prompts. |
| `offline` or no device listed | Wake the watch, check Wireless debugging, and reconnect to its current address. |
| No face appears after installation | Confirm you connected to the watch, then add Joker Time from its face picker. |
| Update reports a signature mismatch | Use the same local signing key used for the installed build. |
| Custom artwork is missing | Check PNG names and directories in the art guide, then rebuild and reinstall. |

Wireless debugging can be turned off after installation; the face does not
need it to run.
