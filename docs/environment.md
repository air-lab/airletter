# Development environment

Airletter is a GTK4 + libadwaita app written in Python. Most build
problems people hit on a fresh machine come down to **missing native
dev headers** — most often `cairo`, which `pycairo` needs to compile.

If you don't plan to build the project locally and only want to use the
**Flatpak** path, you can skip everything below: the Flatpak runtime
ships GTK4, libadwaita and PyGObject pre-built. See `README.md`.

## What you actually need

To run / develop locally with `uv sync`:

- Python 3.11+
- `pkg-config`
- A C compiler (gcc / clang)
- GTK4 + libadwaita (runtime + dev headers)
- gobject-introspection (runtime + dev headers)
- cairo + cairo-gobject (runtime + dev headers) — only if you opt into
  `pygobject[cairo]`; the default deps in `pyproject.toml` no longer
  pull `pycairo`.

Below are copy-paste commands per distro.

## Fedora / RHEL / Rocky / Alma

```bash
sudo dnf install -y \
    cairo-devel cairo-gobject-devel \
    pkg-config python3-devel gcc \
    gobject-introspection-devel \
    gtk4-devel libadwaita-devel
```

For the AppImage build script you additionally want:

```bash
sudo dnf install -y rsync wget file glib2 adwaita-icon-theme hicolor-icon-theme
```

## Ubuntu / Debian

```bash
sudo apt update
sudo apt install -y \
    libcairo2-dev \
    pkg-config python3-dev build-essential \
    libgirepository-2.0-dev gir1.2-girepository-3.0 \
    libgtk-4-dev libadwaita-1-dev
```

> On Ubuntu 22.04 the introspection package is named
> `libgirepository1.0-dev` instead of `libgirepository-2.0-dev`. Use
> whichever your release provides.

For the AppImage build script:

```bash
sudo apt install -y rsync wget file adwaita-icon-theme hicolor-icon-theme
```

## Arch / Manjaro

```bash
sudo pacman -S --needed \
    cairo pkgconf python base-devel \
    gobject-introspection \
    gtk4 libadwaita
```

`base-devel` provides gcc + the rest of the toolchain.

## openSUSE Tumbleweed / Leap

```bash
sudo zypper install -y \
    cairo-devel \
    pkg-config python3-devel gcc \
    gobject-introspection-devel \
    gtk4-devel libadwaita-devel
```

## Alpine

```bash
sudo apk add \
    cairo-dev \
    pkgconf python3-dev build-base \
    gobject-introspection-dev \
    gtk4.0-dev libadwaita-dev
```

## NixOS

Use a `nix-shell` with the matching libraries:

```bash
nix-shell -p \
    pkg-config python3 cairo \
    gobject-introspection gtk4 libadwaita
```

## macOS (Homebrew)

GTK4 + libadwaita do work on macOS but the experience is rough.
Recommended only for occasional testing.

```bash
brew install cairo pkg-config gobject-introspection gtk4 libadwaita
```

You may need to set:

```bash
export PKG_CONFIG_PATH="$(brew --prefix)/lib/pkgconfig:${PKG_CONFIG_PATH:-}"
```

## Windows

Use **MSYS2** (UCRT64 environment):

```bash
pacman -S --needed \
    mingw-w64-ucrt-x86_64-toolchain \
    mingw-w64-ucrt-x86_64-pkgconf \
    mingw-w64-ucrt-x86_64-python \
    mingw-w64-ucrt-x86_64-cairo \
    mingw-w64-ucrt-x86_64-gobject-introspection \
    mingw-w64-ucrt-x86_64-gtk4 \
    mingw-w64-ucrt-x86_64-libadwaita
```

Run `uv` and `airletter` from inside the UCRT64 shell so it sees the
right `pkg-config` paths.

## Troubleshooting

### `Run-time dependency cairo found: NO`

`pycairo` is being compiled and can't find `cairo.pc`. Either:

1. Install the cairo dev package for your distro (commands above), **or**
2. Make sure your `pyproject.toml` does not request the `cairo` extra
   (`pygobject[cairo]`). The default deps as of PyGObject 3.52 do not
   pull `pycairo` at all.

### `Package gobject-introspection-1.0 was not found`

Install `gobject-introspection-devel` (Fedora) /
`libgirepository-2.0-dev` (Debian) / equivalent.

### `uv sync` still fails after installing dev headers

```bash
uv cache clean
rm -rf .venv
uv sync
```

`uv` caches failed builds; clearing it forces a fresh attempt.
