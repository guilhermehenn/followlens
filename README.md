<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/marca/faixa-clara.png">
    <img src="docs/marca/faixa-escura.png" alt="FollowLens: two thin circles that overlap in a green lens, next to the name" width="100%">
  </picture>
</p>

[![CI](https://github.com/guilhermehenn/followlens/actions/workflows/ci.yml/badge.svg)](https://github.com/guilhermehenn/followlens/actions/workflows/ci.yml)
[![Latest version](https://img.shields.io/github/v/release/guilhermehenn/followlens?label=version&color=1E6E4A)](https://github.com/guilhermehenn/followlens/releases/latest)
[![Windows, macOS and Linux](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-14161A)](#get-started)
[![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-14161A)](#get-started)
[![MIT license](https://img.shields.io/badge/license-MIT-14161A)](LICENSE)

# FollowLens: who follows you and who you follow on Instagram

**English** · [Português](README.pt-BR.md)

**FollowLens** reads the file Instagram sends you with your own data and turns it into a single page with
four lists: followers you don't follow back, people you follow who don't follow you back, your Close Friends and your
pending requests.

It never asks for a password, never connects to Instagram and needs nothing but Python. Everything happens on your
computer. The interface is in Brazilian Portuguese.

[**Download FollowLens**](https://github.com/guilhermehenn/followlens/releases/latest/download/followlens.zip) · [All versions](https://github.com/guilhermehenn/followlens/releases) · [What changed (in Portuguese)](CHANGELOG.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/img/relatorio-claro.png">
    <img src="docs/img/relatorio-escuro.png" alt="FollowLens report: totals, the four lists as tabs, search, sorting and the profiles with their dates" width="820">
  </picture>
  <br><sub>Example with made-up profiles.</sub>
</p>

## Get started

### 1. Ask Instagram for your data

Open [Instagram's export page](https://accountscenter.instagram.com/info_and_permissions/dyi/) and create an export to
your device. Three settings need to change:

| Setting | Default | Change to |
| --- | --- | --- |
| Information | Everything | Only **Followers and following** |
| Date range | Last year | **All time** |
| Format | HTML | **JSON** |

Instagram e-mails you when the file is ready, usually within minutes. Download the ZIP within 4 days and keep it as it
is. Every screen, step by step, in Portuguese: [Como exportar os dados do Instagram](docs/como-exportar.md).

### 2. Open it in FollowLens

1. Install [Python 3.10 or newer](https://www.python.org/downloads/).
2. Download **[`followlens.zip`](https://github.com/guilhermehenn/followlens/releases/latest/download/followlens.zip)**
   and extract the whole folder.
3. Open the launcher for your system and press **Enter** to pick the ZIP from Instagram:

   | System | Launcher |
   | --- | --- |
   | Windows 10 and 11 | Double-click `FollowLens.bat`, or drag the ZIP onto it. If Windows warns you: More info › **Run anyway**. |
   | macOS | Double-click `FollowLens.command`. If it is blocked: System Settings › Privacy & Security › **Open Anyway**. |
   | Linux | `sh FollowLens.sh` |

4. Press **Enter** again to open the report. It is saved next to the ZIP.

Just want to take a look? Choose **4** in the menu, then press **Enter**, to see an example.

<p align="center">
  <img src="docs/img/terminal.png" alt="FollowLens menu in the terminal: pick the ZIP, pick the folder, how to export, see an example and exit" width="640">
</p>

## What you get

- **Four lists** with search, sorting and dates, in a page that works offline, on your phone and on paper.
- **Honest numbers:** a list missing from the export shows a dash, and a partial result is marked and explained.
- **One file:** the report carries its own styles, fonts and code, and is blocked from loading anything else.
- **Large accounts:** 50,000 profiles in under a second.

More options, keyboard shortcuts and troubleshooting, in Portuguese: [Como usar](docs/como-usar.md).

## Privacy

The ZIP and the report contain your full lists. Don't publish them or attach them to an issue. FollowLens makes no
network requests. The browser only opens Instagram when you click a profile or the export page.
More in the [security policy](SECURITY.md).

## Development

```sh
python3 src --demo --abrir
python3 -m unittest discover -s tests
python3 tools/build.py
```

Only the standard library is needed. How the code is organized and how a version is published: [CONTRIBUTING](CONTRIBUTING.md).

## License

[MIT](LICENSE). The Inter font is under the [SIL Open Font License 1.1](src/followlens/web/OFL.txt).

Independent project, not affiliated with Meta or Instagram.
