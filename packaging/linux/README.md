# Linux AppImage

## Build locally

```bash
bash packaging/linux/build-appimage.sh
```

Needs `python3`, `python3-venv` and `curl`. Install `libxcb-cursor0` (Debian/Ubuntu) or
`xcb-util-cursor` (Fedora/Arch) first so it gets bundled into the AppImage.
Result: `dist/PokopiaEditor-x86_64.AppImage`.

```bash
chmod +x dist/PokopiaEditor-x86_64.AppImage
./dist/PokopiaEditor-x86_64.AppImage
```

If the AppImage complains about FUSE, install `libfuse2` (`libfuse2t64` on Ubuntu 24.04),
or run it with `--appimage-extract-and-run`.

## Automatic builds

`.github/workflows/appimage.yml` merges the original repository into `main` every day,
builds the AppImage and attaches it to the `latest` release of the fork.

If the merge has a conflict the workflow fails. Resolve it by hand:

```bash
git fetch upstream
git merge upstream/main
# fix the conflicts, then
git commit
git push
```
