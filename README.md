<img align="left" style="vertical-align: middle" width="120" height="120" src="data/icons/hicolor/scalable/apps/me.dusansimic.DynamicWallpaper.svg">

# Dynamic Wallpaper

Create light and dark wallpaper pairs for GNOME

🎨 Icon designed by [Rokwallaby](https://github.com/Rokwallaby).

![Light screenshot](data/screenshots/main.png#gh-light-mode-only)
![Dark screenshot](data/screenshots/main-dark.png#gh-dark-mode-only)

## 💻 Installation

Dynamic Wallpaper is [available on Flathub](https://flathub.org/apps/details/me.dusansimic.DynamicWallpaper).

<a href='https://flathub.org/apps/details/me.dusansimic.DynamicWallpaper'><img width='240' alt='Download on Flathub' src='https://flathub.org/assets/badges/flathub-badge-en.png'/></a>

## 🧪 Development builds

CI builds a Flatpak bundle for each run. Download the `dynamic-wallpaper-devel.flatpak`
artifact from [GitHub Actions](https://github.com/dusansimic/dynamic-wallpaper/actions)
(artifacts are kept for 90 days) and install it:

```bash
flatpak install --user dynamic-wallpaper-devel.flatpak
```

It installs as `me.dusansimic.DynamicWallpaper.Devel`, next to the Flathub app.

## 🛠️ Development

Requirements: [mise](https://mise.jdx.dev) and [podman](https://podman.io).

```bash
mise install      # install Python, uv, ruff, ty and typos
mise run setup    # install Python packages, pull the SDK container
mise run lint
mise run test
mise run flatpak  # builds _dist/dynamic-wallpaper-devel.flatpak
mise run ci       # everything CI runs
```

| Task | What it does |
| ---- | ------------ |
| `fmt` | Format Python and Blueprint files |
| `lint` | Run all linters (`lint:py`, `lint:blp`) |
| `test` | Run pytest |
| `meson:test` | Configure with meson and run meson tests (metainfo, desktop file) |
| `i18n:update` | Regenerate the POT file and update PO files |
| `flatpak` | Build the Devel Flatpak bundle |
| `flathub:lint` | Run `flatpak-builder-lint` |
| `ci` | Run everything CI runs |

Builds, Blueprint tools and meson run in the GNOME 51 SDK container through
`build-aux/sdk.sh`, so you do not need to install them on your host.

### Building without Flatpak

```bash
meson setup _build && meson compile -C _build && meson install -C _build
```

Requirements: Python 3.14 or newer, PyGObject, GTK 4.10 or newer (`Gtk.FileDialog`),
libadwaita 1.8 or newer (`Adw.ShortcutsDialog`), meson, blueprint-compiler and gettext.

## 🌍 Translations

Translations live in `po/`. After you change user-visible strings, run
`mise run i18n:update` to refresh the POT and PO files. See
[TRANSLATORS.md](TRANSLATORS.md) for the list of translators.

## 📁 Where files are stored

Each wallpaper pair is written to:

- `~/.local/share/backgrounds/<name>/` (the images)
- `~/.local/share/gnome-background-properties/<name>.xml` (the description)

To remove a pair, delete both. A manager for existing pairs is planned for a later
version.

## 📜 License

This app is licensed under GPL-2.0-or-later.
