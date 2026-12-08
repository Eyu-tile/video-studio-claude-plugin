# vs-fx: word captions with fframes (optional)

`vs wordcaps --engine fframes` uses this binary to draw word-by-word captions (fframes captions: highlight, word,
reveal, karaoke) into a transparent ProRes 4444 overlay that `vs render` composites. Without it, `vs wordcaps` uses
the built-in libass styles.

Build (once, about 20 minutes the first time: FFmpeg is compiled from source without GPL parts):

```bash
# needs Rust 1.100+ (rustup update stable), a C toolchain, nasm and the libvpx headers (apt install libvpx-dev)
cargo build --release          # -> target/release/vs-fx, found automatically by vs wordcaps
```

Check: `vs wordcaps --status`. Licences: fframes (MIT), FFmpeg (LGPL-2.1), libvpx (BSD-3-Clause); see
`THIRD_PARTY_NOTICES.md`. Do not enable fframes' `h264`, `h265` or `libav-agree-gpl` features in a build you
distribute.
