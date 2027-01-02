# Plymouth themes

Boot splash themes for [Plymouth](https://www.freedesktop.org/wiki/Software/Plymouth/).
Each theme is one folder, ready to copy.

| Theme | Preview |
|---|---|
| [**sakura-long**](sakura-long): Japanese cherry blossoms falling on a dark grey background | ![sakura-long](previews/sakura-long.gif) |
| [**sakura-outline**](sakura-outline): the same blossoms, as white outlines only | ![sakura-outline](previews/sakura-outline.gif) |
| [**sakura-bloom**](sakura-bloom): one large outlined blossom that fills with white | ![sakura-bloom](previews/sakura-bloom.gif) |
| [**fuji**](fuji): Mount Fuji and a pagoda drawn with white dots, with a sun that turns red | ![fuji](previews/fuji.gif) |
| [**sakura-pulse**](sakura-pulse): waves of light through a cherry blossom made of dots, which fills with red | ![sakura-pulse](previews/sakura-pulse.gif) |
| [**nami**](nami): a sea of traditional Japanese waves made of dots, from which a red sun rises | ![nami](previews/nami.gif) |
| [**daruma**](daruma): a rocking Japanese lucky doll, which gets its second eye when the computer has started | ![daruma](previews/daruma.gif) |

## Install

Plymouth must already be installed and enabled (`splash` on the kernel command line).
With `sakura-long` as an example:

```sh
git clone https://github.com/willy059/plymouth-theme.git
cd plymouth-theme
sudo cp -r sakura-long /usr/share/plymouth/themes/
sudo plymouth-set-default-theme -R sakura-long
```

`-R` rebuilds the initramfs. Wait for it to finish before you reboot.

## Try a theme without rebooting

Once the theme is copied, from a desktop terminal:

```sh
./test.sh sakura-long
```

The screen switches to the theme for a few seconds, then returns to the desktop.

## Uninstall

Choose another theme first (`plymouth-set-default-theme --list` shows them), then remove the folder:

```sh
sudo plymouth-set-default-theme -R bgrt
sudo rm -r /usr/share/plymouth/themes/sakura-long
```

## About the themes

### sakura-long and sakura-outline

- 1920x1080 at 30 images per second, with a matching password prompt.
  The blossoms are hidden while a password is typed.
- Plymouth does not stretch the animation: it fills a 1080p screen and is centred on larger
  ones, where the blossoms fade out before the edges. 4K is untested.
- They keep the screen for about 6.5 seconds (measured on one computer), including about
  1.5 seconds of plain grey while the images load. A faster boot waits for the end.
- They use about 1.2 GB of memory while they are shown. Not recommended with 4 GB or less.
- The images are drawn by `sources/sakura-long/generate.py` (Python 3, NumPy, Pillow);
  add `outline` after the command for `sakura-outline`.
  Use `END` to change the duration, and keep `LOOP = 60`: Plymouth always plays the loop in
  2 seconds and skips images if there are more.

### sakura-bloom

- One blossom of about 500 pixels in the centre of the screen, at 30 images per second, with
  a matching password prompt. The blossom is hidden while a password is typed.
- A soft light goes round the petals during the boot. Once the system is ready, the petals
  fill with white one by one: this always plays in full, it does not measure the progress.
- It keeps the screen for about 6 seconds (measured on one computer). A faster boot waits
  for the end.
- It uses about 250 MB of memory while it is shown, much less than the other sakura themes.
- The images are drawn by `sources/sakura-bloom/generate.py` (Python 3, NumPy, Pillow).
  The size, line width and duration are at the top of the file. Keep `LOOP = 60`.

### fuji

- Made for 2560x1440, at 30 images per second, with a matching password prompt. The clouds
  stop twinkling while a password is typed.
- Plymouth does not resize it. On a 1080p screen the edges are cropped: the top of the spire
  and most of the tree on the right are lost. On larger screens it is centred, with plain grey
  around it. 4K is untested.
- The dots of the clouds twinkle during the boot. Once the system is ready, the sun and its
  rays turn red from the centre outwards: this always plays in full, it does not measure the
  progress. The sun stays white on shutdown and reboot.
- It keeps the screen for about 5 seconds (measured on one computer). A faster boot waits for
  the end.
- It uses about 480 MB of memory while it is shown.
- The drawing was generated with ChatGPT from a [photo](https://unsplash.com/photos/aqZ3UAjs_M4)
  by Tianshu Liu on Unsplash. The photo itself is not included.
- `sources/fuji/generate.py` (Python 3, NumPy, OpenCV, Pillow) cleans the drawing and animates
  it. Keep `LOOP = 60`.

### sakura-pulse

- 1000x1000 at 30 images per second, centred on plain grey, with a matching password prompt.
  The blossom is hidden while a password is typed. It fits whole on 1080p and 1440p screens;
  on larger ones it looks smaller. 4K is untested.
- The dots never move: only their size and brightness change. Once the system is ready, the
  blossom fills with red: this always plays in full, it does not measure the progress. It
  stays white on shutdown and reboot.
- It keeps the screen for about 4.5 seconds (measured on one computer). A faster boot waits
  for the end.
- It uses about 490 MB of memory while it is shown.
- The images are drawn by `sources/sakura-pulse/generate.py` (Python 3, NumPy, SciPy, Pillow).
  Keep `LOOP = 60`.

### nami

- 1000x1000 at 30 images per second, centred on plain grey, with a matching password prompt.
  The sea is hidden while a password is typed. It fits whole on 1080p and 1440p screens; on
  larger ones it looks smaller. 4K is untested.
- The dots never move: only their size and brightness change. Once the system is ready, the
  sun rises and is reflected in the sea: this always plays in full, it does not measure the
  progress. There is no sunrise on shutdown and reboot.
- It keeps the screen for about 5 seconds (measured on one computer). A faster boot waits
  for the end.
- It uses about 510 MB of memory while it is shown.
- The images are drawn by `sources/nami/generate.py` (Python 3, NumPy, SciPy, Pillow).
  Keep `LOOP = 60`.

### daruma

- A daruma is a Japanese roly-poly doll: one eye is painted when making a wish, the other when
  it comes true. Here, the wish is that the computer starts.
- 1000x1000 at 30 images per second, centred on plain grey, with a matching password prompt.
  The doll is hidden while a password is typed. It fits whole on 1080p and 1440p screens; on
  larger ones it looks smaller. 4K is untested.
- Once the system is ready, the doll turns red and its second eye is painted: this always plays
  in full, it does not measure the progress. It stays white on shutdown and reboot.
- It keeps the screen for about 4.5 seconds (measured on one computer). A faster boot waits
  for the end.
- It uses about 510 MB of memory while it is shown.
- The images are drawn by `sources/daruma/generate.py` (Python 3, NumPy, SciPy, Pillow).
  Keep `LOOP = 60`.

## License

The themes, their sources and their previews are under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), by willy059.
You can use, change and share them, even commercially, if you:

- credit `willy059` with a link to this repository, and say what you changed;
- share your modified versions under the same license.

Each theme folder has its own `LICENSE` file: keep it when you share a theme.

Earlier versions, up to commit `3016615`, were published under CC0 1.0 and remain so.
