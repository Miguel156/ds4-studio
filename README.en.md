# DS4 Studio

[![Tests](https://github.com/Miguel156/ds4-studio/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Miguel156/ds4-studio/actions/workflows/tests.yml)
[![Version](https://img.shields.io/github/v/release/Miguel156/ds4-studio?display_name=tag&style=flat-square)](https://github.com/Miguel156/ds4-studio/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-3fb950?style=flat-square)](LICENSE)
[![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=flat-square&logo=windows&logoColor=white)](#requirements)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#development)
[![Fork of ds4-tools](https://img.shields.io/badge/fork-of%20dualshock--tools%2Fds4--tools-6f42c1?style=flat-square)](https://github.com/dualshock-tools/ds4-tools)

**Live DualShock 4 feedback, software deadzone and response curve, a virtual Xbox 360 controller and safe memory backups — in a local Windows app.**

[Português (Brasil)](README.md) | **English**

![DS4 Studio overview: device summary, live feedback for both analog sticks and manual tuning](docs/screenshots/02-topo.png)

## At a glance

| | |
| --- | --- |
| **Version** | 1.1.0 |
| **Platform** | Windows 10 and 11 (x64) |
| **Controller** | DualShock 4 v1/v2 over USB (`054C:05C4` and `054C:09CC`) |
| **Driver** | Standard Windows HID (`HidUsb`); no Zadig and no driver replacement |
| **Execution** | **Portable, Python-free executable** at [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe) (21.8 MB); or source code with Python 3.11+ |
| **Interface** | Local web page (`aiohttp`) in a Chrome or Edge app window |
| **Game output** | Optional virtual Xbox 360 controller through ViGEmBus/vgamepad (XInput) |
| **Dependencies** | HIDAPI and vgamepad bundled in the executable; official ViGEmBus 1.22.0 driver installer embedded and launchable from the UI |
| **Controller memory** | NVS status, 2048-byte flash mirror backups and permanent save with automatic backup |
| **Interface language** | Brazilian Portuguese (the UI); documentation is available in English and Portuguese |
| **License** | MIT |

**DS4 Studio** turns the low-level commands documented by
[ds4-tools](https://github.com/dualshock-tools/ds4-tools) into a local desktop
app: it reads the controller at roughly 250 Hz, shows what is happening to each
axis in real time and lets you manually tune radial deadzone, response curve,
center and range. There is no remote server: the app listens only on
`127.0.0.1` and keeps all data on your PC.

This repository is a **fork of [dualshock-tools/ds4-tools](https://github.com/dualshock-tools/ds4-tools)**.
the_al's original project remains the reference for the protocol and scripts;
the original files are preserved in [`upstream/ds4-tools/`](upstream/ds4-tools/).
The interface, local server and processing layer are new.

## What is new in 1.1.0

- **Scroll fixed:** the **Feedback ao vivo** (Live feedback) panel is no longer
  stuck (`position: sticky`) over the calibration section as you scroll down.
  It now scrolls with the page at any window height.
- **Portable executable without Python:**
  [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe) bundles Python
  3.14, `aiohttp`, HIDAPI, `vgamepad`, the interface and the official ViGEmBus
  installer in a single Windows x64 `.exe`. No Python, pip or dependency
  installation is required. Its SHA-256 is in
  [`assets/DS4-Studio-1.1.0.sha256.txt`](assets/DS4-Studio-1.1.0.sha256.txt).
- **Dependencies panel, warnings and blocking:** the app checks HIDAPI,
  `vgamepad` and the **ViGEmBus** driver service. If a dependency is missing,
  the parts that rely on it are blocked with an explicit warning:
  - without **HIDAPI**, live feedback, manual tuning and controller
    calibration/writes are blocked;
  - without **vgamepad** or a running **ViGEmBus** driver, the virtual Xbox 360
    controller is blocked, the switch is disabled and the UI explains why.
    The server also refuses the command.
- **Embedded dependency installer:** the executable embeds the official
  **ViGEmBus 1.22.0** installer (signed by Nefarius Software Solutions). In
  **Dependências → Instalar ViGEmBus**, the app warns that the driver is
  required for the virtual controller, asks for confirmation and opens the
  installer with administrator elevation (UAC). The status is checked
  automatically; nothing is opened if the driver is already running. HIDAPI
  and `vgamepad` are already bundled in the `.exe`.
- **First-run notice:** the executable is not code-signed, so Windows
  SmartScreen may show "Windows protected your PC". If you downloaded it from
  this repository, verify the SHA-256 and choose **More info → Run anyway**.

## The most important point: firmware vs. software

**DualShock 4 firmware does not accept a programmable deadzone or response
curve.** The maintainers of the original project confirmed that the website can
only do what the firmware allows (issues
[#15](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/15),
[#100](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/100),
[#129](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/129) and
[#217](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/217)).
DS4 Studio is therefore built in two layers:

| Layer | What it does | Where it lives |
| --- | --- | --- |
| **Software** (deadzone, curve, manual center and range) | Applies tuning to the live feedback and to the **virtual Xbox 360 controller**. It is the only way to get custom deadzone/curve on a DS4. | PC, in `data/config.json` |
| **Firmware** (factory calibration) | Recalibrates stick center and range using the sampling commands from `ds4-tools`/the website. It does not accept arbitrary numeric values. | Controller memory; temporary until saved permanently |

The backup is a read of the memory mirror (2048 bytes). It is a safety record
and an audit artifact; DS4 firmware does not support arbitrary restoration of
that mirror.

## Features

- **Live feedback** — two circular `canvas` gauges with raw (orange), calibrated
  (cyan) and final output (green) positions, dashed deadzone circle, X/Y
  readings, magnitude, L2/R2 bars and a map of every button. Smooth updates at
  about 30 Hz over WebSocket. The panel scrolls with the page and no longer
  overlaps the calibration section.
- **Dependencies and safe blocking** — panel showing HIDAPI, `vgamepad` and
  ViGEmBus state, warnings that they are required for correct operation,
  blocking in both UI and server for affected parts and an **Instalar ViGEmBus**
  button for the official installer embedded in the executable.
- **Radial deadzone** — 0–50% slider with rescaling that keeps full travel up
  to the limit; independent per stick.
- **Response curve** — exponent from 0.5 to 4.0 to tune precision near center
  without losing full range.
- **Manual center and range in software** — raw 0–255 values per axis, with
  **Use current center** (recent resting average) and **Use observed range**
  (extrema recorded since connection), input validation and reset buttons.
- **Automatic saving** — every change is saved to `data/config.json`, with a
  Saving/Saved indicator and rollback on validation errors.
- **Virtual Xbox 360 controller** — optional, through ViGEmBus/vgamepad. Sends
  processed axes, analog triggers and mapped buttons over XInput.
- **Firmware calibration** — manual steps for center (begin, sample, store) and
  range (begin, rotate, store), with sample count, elapsed time, motion progress
  and guards against storing without enough movement.
- **Memory and safety** — NVS status, flash mirror backup as JSON with SHA-256,
  automatic backup before permanent save, confirmation dialogs and firmware
  commands disabled on clones.
- **Brazilian Portuguese interface** — five-step quick guide, custom
  confirmation dialogs, toasts, event log, responsive layout and keyboard
  support (`S`/`W` during center collection, arrow keys between stick tabs).
- **Privacy** — local server only, no telemetry and no external network calls.
- **Quality** — 50 automated `pytest` tests and a GitHub Actions workflow for
  Windows.

## Screenshots

| Controller calibration and memory | Quick guide |
| :---: | :---: |
| ![Center and range calibration, memory, backups and NVS status](docs/screenshots/03-calibracao-memoria.png) | ![Five-step How to use dialog](docs/screenshots/04-como-usar.png) |

| ViGEmBus missing: warning and installation | Embedded installer confirmation |
| :---: | :---: |
| ![Dependencies panel with the ViGEmBus driver missing and the Instalar ViGEmBus button](docs/screenshots/06-dependencias-vigembus-ausente.png) | ![Confirmation dialog explaining UAC and the block without the driver](docs/screenshots/07-confirmar-instalacao-vigembus.png) |
| **Live feedback blocked without HIDAPI** | **Scroll fixed in 1.1.0** |
| ![Screen without HIDAPI: feedback, tuning and calibration blocked, controls disabled and warning in the Dependencies panel](docs/screenshots/09-bloqueio-hidapi.png) | ![Scrolled page with the feedback panel following scroll without overlapping calibration](docs/screenshots/05-rolagem-feedback.png) |

More screenshots are available in [`docs/screenshots/`](docs/screenshots/),
including the full page (`01-visao-geral.png`), the installer-opened notice
(`08-aviso-instalador-aberto.png`) and the top with the dependencies panel
(`02-topo.png`).

## Requirements

- Windows 10 or 11 (x64).
- A genuine DualShock 4 v1 or v2 connected with a **data USB cable** (charge-only
  cables will not work).
- **Portable executable:** no Python or Python packages need to be installed.
  Download `assets/DS4-Studio-1.1.0.exe` and run it.
- **Source code only:** Python 3.11 or newer (tested on Python 3.14) and the
  packages from `requirements.txt`.
- Google Chrome or Microsoft Edge for the app window. If neither is available,
  the launcher falls back to your default browser.
- **Dependencies checked by the app:**
  - **HIDAPI** — DualShock 4 input and memory/calibration commands. Bundled in
    the `.exe`; in source mode install with `pip install -r requirements.txt`.
  - **vgamepad** — library that forwards data to the virtual Xbox 360
    controller. Bundled in the `.exe`; in source mode it comes from
    `requirements.txt`.
  - **ViGEmBus driver** — required for the virtual Xbox 360 controller
    (XInput). It is an external kernel driver; the official 1.22.0 installer is
    embedded in the `.exe` and can be opened from **Dependências → Instalar
    ViGEmBus** (requires administrator elevation/UAC). If the driver is
    already running, the virtual controller works without prompting for admin.
    **Without it, the virtual controller is blocked**; reading, calibrating
    and backing up the physical controller do not depend on ViGEmBus.
- You do **not** need to install Zadig or replace the controller driver.

## Installation

### Option A — portable executable (recommended, no Python)

1. Download [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe) or the
   asset attached to the [v1.1.0 release](https://github.com/Miguel156/ds4-studio/releases/tag/v1.1.0).
   The file is 21,782,116 bytes with SHA-256
   `50cdfe753885225ea445281d46c4e1f8b095acc8309f7ef025de550732fa0dab`.
2. Verify the hash (optional, recommended):

   ```powershell
   Get-FileHash .\DS4-Studio-1.1.0.exe -Algorithm SHA256
   ```

   It must match
   [`assets/DS4-Studio-1.1.0.sha256.txt`](assets/DS4-Studio-1.1.0.sha256.txt).
3. Double-click the `.exe`. It extracts its files to the user's temporary
   folder, starts the local server at `http://127.0.0.1:8765/` and opens the
   app window in Chrome or Edge. If an instance is already running, the
   executable simply opens another window.
4. Open the **Dependências** panel at the top: HIDAPI and `vgamepad` should
   read **Incluída** (Bundled). To use the virtual controller, the **Driver
   ViGEmBus** must read **Em execução** (Running); if it is missing, click
   **Instalar ViGEmBus** and finish the wizard with administrator permission.

The executable's data lives in `%LOCALAPPDATA%\DS4 Studio\data\` (configuration,
backups and logs). The first extraction may take a few seconds. Python, `pip`,
Git or installing the app are not required.

### Option B — from source code

```powershell
git clone https://github.com/Miguel156/ds4-studio.git
cd ds4-studio

# Create the virtual environment (use "python" if "py" is not available)
py -3 -m venv .venv

# Install dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then double-click **`DS4 Studio.cmd`** in the project folder. To start without
the `.cmd` launcher:

```powershell
.\.venv\Scripts\python.exe launch.py
```

If `assets\DS4-Studio-1.1.0.exe` is present, `DS4 Studio.cmd` prefers the
portable executable and only falls back to the `.venv` when the EXE is absent.

`launch.py` starts the local server in the background if needed, waits for
health at `http://127.0.0.1:8765/` and opens a Chrome or Edge app window. If an
instance is already running, it simply opens another window.

To create a shortcut, right-click `DS4 Studio.cmd` → **Send to → Desktop
(create shortcut)**. To launch without a console window, point the shortcut at
`.venv\Scripts\pythonw.exe` with `launch.py` as argument and the project folder
as **Start in**.

To build the portable executable from source:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
```

The script uses PyInstaller (`--onefile --windowed`), bundles `app/static` and
`app/vendor/vigembus`, and writes `assets/DS4-Studio-1.1.0.exe` plus its
`.sha256.txt`.

## How to use

First check the **Dependências** panel at the top of the page. It is the source
of truth for what is available: if HIDAPI or `vgamepad` is missing, the
dependent areas are covered by a blocking warning and their controls are
disabled; if the ViGEmBus driver is missing or stopped, the **Controle virtual
Xbox 360** switch is disabled with an explanation and the **Instalar ViGEmBus**
button is shown.

1. **Connect the controller over USB.** The header shows model, VID:PID,
   firmware, board, original/clone status and NVS state.
2. **Watch the live feedback.** Markers show raw input, values calibrated by
   your manual center/range and final output. The dashed orange circle is the
   radial deadzone.
3. **Tune each stick** under **Ajustes manuais** on the Left and Right tabs:
   - start with a 4–8% deadzone;
   - if the resting position is offset, release the stick at the physical center
     you want, hold the controller naturally and click **Usar centro atual**
     (Use current center);
   - if travel is short or asymmetric, move the stick through its full range and
     click **Usar faixa observada** (Use observed range);
   - use **Curva de resposta** (response curve) for more precision near center;
   - **Redefinir analógico** resets just that stick; **Redefinir tudo** restores
     all defaults.
   Changes are saved automatically and update the preview immediately.
4. **To play with the tuned signal**, enable **Controle virtual Xbox 360**
   (ViGEmBus). The physical controller stays connected and the virtual pad
   appears as an Xbox 360 controller via XInput. Turn the switch off when done.
5. **Optional — firmware calibration:**
   - **Center:** click **Iniciar coleta de centro** (start center collection),
     release both sticks at the desired resting position, click
     **Capturar amostra** (capture sample, or press `S`) one or more times, then
     **Gravar centro** (store center, or press `W`).
   - **Range:** click **Iniciar coleta de faixa** (start range collection),
     rotate both sticks slowly through their full range (the server requires at
     least 3 s and enough movement in X and Y on both sticks), then click
     **Gravar faixa no controle** (store range).
   - Test the result. If it feels good, click **Salvar permanentemente no
     controle** (save permanently): the app takes an automatic 2048-byte backup
     first, asks for confirmation and tells you not to unplug the cable.
     **Reiniciar controle** (restart controller) discards temporary changes.

### Firmware safety details

- Firmware write commands are enabled only for original controllers during an
  active calibration; clones can still use software deadzone/curve.
- Permanent save requires at least one stored calibration in the session and
  always reads memory before writing.
- Backups are stored in `backups/` inside the data folder as JSON with `sha256`
  and `data_hex` (2048 bytes in hexadecimal) and can be downloaded from the app.
  In the executable the data folder is `%LOCALAPPDATA%\DS4 Studio\data`; in
  source mode it is `data/`.
- **Warning:** as the original project warns, firmware writes could leave the
  controller unusable in rare cases. Use at your own risk and do not unplug the
  cable while saving.
- Automatic restoration of the backup into the controller is not supported by
  DS4 firmware; the backup is a record for audit and comparison.

## Virtual Xbox 360 controller

The virtual controller depends on **three pieces**: HIDAPI (reading the
physical controller), `vgamepad` (the Python bridge) and a running **ViGEmBus**
driver. In the executable, HIDAPI and `vgamepad` are already bundled; the
official ViGEmBus 1.22.0 installer is bundled too and can be opened from the
**Dependências** panel. Without the driver, the switch is blocked; when it is
missing or stopped, the backend also refuses to enable the virtual controller
and states the reason. Driver installation requires administrator privileges
(UAC) and is an explicit action taken by you.

When the virtual pad is enabled, DS4 Studio sends processed axes (software
deadzone, curve and center), analog triggers and mapped buttons to XInput:

| DualShock 4 | Xbox 360 |
| --- | --- |
| Cross / circle / square / triangle | A / B / X / Y |
| L1 / R1 | LB / RB |
| L3 / R3 | Stick clicks |
| Share / Options / PS | Back / Start / Guide |
| D-pad and L2/R2 | D-pad and analog triggers |

Touchpad and IMU are not forwarded. The physical controller remains visible to
Windows; some games and launchers may see both devices. In that case disable the
physical controller in the game or use a HID-hiding tool such as HidHide if you
get duplicate input.

## Data and privacy

The app listens only on `127.0.0.1:8765` and makes no external network calls.
Runtime files live in the data folder:

- in the executable: `%LOCALAPPDATA%\DS4 Studio\data\`;
- in source mode: the project's `data/`;
- override with the `DS4STUDIO_DATA_DIR` environment variable or
  `--data-dir <folder>`.

- `config.json`: software deadzone, curve, center and range;
- `backups/`: flash mirror backups;
- `logs/`: server and launcher logs (`ds4studio.log`, `launcher.log`).

These files are ignored by Git. The controller firmware does not store
deadzone/curve values; they exist only in this local configuration and in the
virtual controller output.

## Limitations and compatibility

- Supports **DualShock 4 v1/v2 over USB**; DualSense, PS5 and Bluetooth are not
  supported in this version.
- Deadzone and curve are **software**. Without enabling the virtual controller,
  other programs still receive the physical controller's raw signal.
- Firmware calibration follows the `ds4-tools` commands; the app does not invent
  numeric calibration values and does not attempt to write a deadzone to the
  controller flash.
- The UI is in Brazilian Portuguese. The documentation is available in English
  and Portuguese in this repository.
- Controllers identified as clones have firmware commands blocked, as on the
  official website; software processing remains available.
- The portable executable is built with PyInstaller as a single file and is
  **not code-signed**; SmartScreen may warn on first run. The source is public
  and each build's SHA-256 is in `assets/`. There is no auto-update or
  application installer: the file is portable and can run from any folder.
- The embedded ViGEmBus installer is the signed official 1.22.0 binary;
  opening it with UAC was not automated in CI tests. If antivirus or UAC blocks
  it, download it directly from
  [nefarius/ViGEmBus/releases](https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0).
- Automated calibration/write tests use a fake device. Read tests, backup and
  the virtual controller were verified on real hardware; permanent writes are
  explicit manual user actions.

## Validation status

- **50 `pytest` tests passing** (`python -m pytest -q`), including new tests for
  dependency detection, server-side blocking, installation through the embedded
  installer (with a fake launcher) and snapshot/API.
- Protocol tests with fake `hidapi` for identification, NVS, flash mirror read,
  center/range commands and the permanent-save sequence.
- Validation on a physical DualShock 4 v2 (standard HID driver): identification,
  input reading at ~250 Hz, NVS status, 2048-byte flash mirror backup (~6 s) and
  button/stick mapping.
- End-to-end UI validation through Playwright (Chrome): deadzone, center capture
  and editing, virtual controller toggle, UI backup, NVS query, help dialog and
  screenshots.
- Virtual controller verified through XInput: received axes reflect processing
  and the device is removed when disabled.
- **Scroll fix (1.1.0):** verified with Playwright/Chrome in 1440×1000 and
  1643×1271 windows; the Live feedback panel follows the exact 450 px scroll
  and keeps a 20 px gap before calibration.
- **UI dependency scenarios (1.1.0):** with ViGEmBus missing, the virtual
  controller and switch are blocked, the Instalar ViGEmBus button appears and
  the confirmation + embedded launcher flow was exercised; without HIDAPI,
  Feedback, Tuning and Calibration are covered by warnings and disabled; with
  everything ready, the panel shows HIDAPI/vgamepad **Incluída** (Bundled) and
  ViGEmBus **Em execução** (Running).
- **Portable executable (1.1.0):** `DS4-Studio-1.1.0.exe` (21,782,116 bytes,
  SHA-256 `50cdfe75…`) was built with PyInstaller 6.22.3 and validated from an
  isolated folder with invalid `PYTHONHOME`/`PYTHONPATH` and a `PATH` without
  Python. The windowed process started as `packaged:true`, version 1.1.0,
  served the UI, WebSocket, HIDAPI/vgamepad as **Incluída** and the ViGEmBus
  installer as available, with correct scrolling and no JavaScript errors. The
  official ViGEmBus installer was checked with Authenticode (signer Nefarius
  Software Solutions e.U.; status `Valid`); real UAC execution was not
  triggered during automation.

## Development

```powershell
# Development and test dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Automated tests (50)
.\.venv\Scripts\python.exe -m pytest -q

# Foreground server for development
.\.venv\Scripts\python.exe -m app.main --port 8765

# Build the portable executable (assets/DS4-Studio-1.1.0.exe)
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
```

The workflow [.github/workflows/tests.yml](.github/workflows/tests.yml) runs
`pytest` on `windows-latest` with Python 3.12.

Main structure:

```text
app/
  processing.py       normalization, radial deadzone, curve and validation
  config_store.py     configuration persistence and JSON backups
  ds4.py              hidapi layer, HID parser, NVS, flash mirror, commands
  virtual_pad.py      Xbox 360 output through vgamepad (XInput)
  dependencies.py     HIDAPI/vgamepad/ViGEmBus probe and embedded installer
  paths.py            source-mode and frozen-executable paths
  browser.py          Chrome/Edge discovery and app-window opening
  service.py          reader thread, commands, statistics and snapshot
  server.py           aiohttp: REST, 30 Hz WebSocket and static files
  main.py             server entry point
  static/             interface (plain HTML, CSS, JavaScript and icons)
  vendor/vigembus/    official ViGEmBus 1.22.0 installer + BSD-3-Clause license
launch.py             starts the local server and opens the app window
DS4 Studio.cmd        Windows launcher
ds4_studio.py         PyInstaller executable entry point
packaging/            build script and EXE version metadata
assets/               portable 1.1.0 executable and SHA-256 for publishing
tests/                50 tests (processing, ds4, config, service, server, dependencies)
docs/
  PROTOCOLO.md        input report, features, NVS and math model (Portuguese)
  screenshots/        images used in the documentation
upstream/ds4-tools/   preserved copy of the original project (in the public fork)
```

## Credits

- **[the_al](https://github.com/dualshock-tools)** and
  **[ds4-tools](https://github.com/dualshock-tools/ds4-tools)** — protocol
  research, calibration/NVS commands, flash mirror reads and the original
  scripts. This repository is a fork of that project (MIT).
- **[DualShock Calibration GUI](https://github.com/dualshock-tools/dualshock-tools.github.io)**
  — reference for firmware flow and behavior (MIT).
- **[trezor/cython-hidapi](https://github.com/trezor/cython-hidapi)** — HID
  access through `hidapi`.
- **[aio-libs/aiohttp](https://github.com/aio-libs/aiohttp)** — HTTP and
  WebSocket server.
- **[yannbouteiller/vgamepad](https://github.com/yannbouteiller/vgamepad)** and
  **[nefarius/ViGEmBus](https://github.com/nefarius/ViGEmBus)** — virtual Xbox
  360 controller.
- **[Microsoft Playwright](https://github.com/microsoft/playwright-python)** and
  **[pytest](https://github.com/pytest-dev/pytest)** — validation and tests.
- **[PyInstaller](https://pyinstaller.org/)** — portable executable packaging
  (GPLv2 with bootloader exception; see third-party credits).
- **Official ViGEmBus 1.22.0 installer** — Copyright (c) 2016-2020 Nefarius
  Software Solutions e.U., BSD-3-Clause license; redistributed unmodified in
  `app/vendor/vigembus/`, with its license preserved next to the binary.

Full credits, third-party license notices and trademark notes are in
[`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt).

## License

MIT. The parent `ds4-tools` project is Copyright (c) 2024 the_al; new
contributions and the DS4 Studio interface are Copyright (c) 2026 Miguel156.
See [`LICENSE`](LICENSE) and the original license preserved at
[`upstream/ds4-tools/LICENSE.txt`](upstream/ds4-tools/LICENSE.txt).

DS4 Studio is not affiliated with, sponsored or endorsed by Sony Interactive
Entertainment, Microsoft or Nefarius Software Solutions. DualShock, PlayStation,
Xbox and Windows are trademarks of their respective owners. Use at your own
risk; read the safety section before writing to controller memory.
