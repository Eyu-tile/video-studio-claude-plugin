//! vs-fx: animated word captions as a transparent overlay, for `vs wordcaps --engine fframes`.
//!
//! Reads a spec (JSON, path in VS_FX_SPEC) that `vs wordcaps` writes:
//!   {"aspect": "9:16", "fps": 30, "duration": 12.5, "media": "work/fx",   (folder with captions.json + the font)
//!    "mode": "highlight" | "word" | "reveal" | "karaoke", "font": "Inter", "size": 84, "weight": 800,
//!    "active": "#FFD400", "upcoming": "#FFFFFF", "spoken": "#FFFFFF", "outline": "#000000", "outline_width": 6,
//!    "box": [x, y, w, h]}                                                (pixels on the output frame)
//! then runs the fframes command line: `vs-fx render -o captions.mov` (ProRes 4444 with alpha).
use fframes::captions::{CaptionMode, CaptionRect, Captions};
use fframes::{AudioMap, Color, Duration, EncoderOptions, FFramesContext, Frame, MediaDirectory, RenderOptions, Svgr, Video,
              YuvMatrix, cli, svgr};
use std::process::ExitCode;

#[derive(serde::Deserialize, Clone)]
struct Spec {
    aspect: String,
    duration: f32,
    media: String,
    #[serde(default = "mode_default")]
    mode: String,
    #[serde(default = "font_default")]
    font: String,
    #[serde(default = "size_default")]
    size: usize,
    #[serde(default = "weight_default")]
    weight: u16,
    #[serde(default = "active_default")]
    active: String,
    #[serde(default = "white")]
    upcoming: String,
    #[serde(default = "white")]
    spoken: String,
    #[serde(default = "black")]
    outline: String,
    #[serde(default = "outline_w")]
    outline_width: f64,
    #[serde(default)]
    active_background: Option<String>,
    #[serde(rename = "box")]
    rect: [f64; 4],
}
fn mode_default() -> String { "highlight".into() }
fn font_default() -> String { "Inter".into() }
fn size_default() -> usize { 84 }
fn weight_default() -> u16 { 800 }
fn active_default() -> String { "#FFD400".into() }
fn white() -> String { "#FFFFFF".into() }
fn black() -> String { "#000000".into() }
fn outline_w() -> f64 { 6.0 }

fn captions(s: &Spec) -> Captions {
    let mode = match s.mode.as_str() {
        "word" => CaptionMode::Word,
        "reveal" => CaptionMode::Reveal,
        "karaoke" => CaptionMode::Karaoke,
        _ => CaptionMode::Highlight,
    };
    let mut c = Captions::from_media("captions.json", CaptionRect::new(s.rect[0], s.rect[1], s.rect[2], s.rect[3]))
        .font(s.font.clone(), s.size)
        .font_weight(s.weight)
        .mode(mode)
        .active_fill(s.active.clone())
        .upcoming_fill(s.upcoming.clone())
        .spoken_fill(s.spoken.clone())
        .outline(s.outline.clone(), s.outline_width);
    if let Some(bg) = &s.active_background {
        c = c.active_background(bg.clone(), 0.18 * s.size as f64);
    }
    c
}

macro_rules! aspect_video {
    ($name:ident, $w:expr, $h:expr) => {
        struct $name {
            spec: Spec,
            caps: Captions,
        }
        impl Video for $name {
            const FPS: usize = 30;
            const WIDTH: usize = $w;
            const HEIGHT: usize = $h;
            const BACKGROUND_COLOR: Color = Color::TRANSPARENT;
            fn duration(&self) -> Duration<'_> {
                Duration::Seconds(self.spec.duration)
            }
            fn audio(&self) -> AudioMap<'_> {
                AudioMap::none()
            }
            fn render_frame<'a>(&'a self, mut frame: Frame, ctx: &FFramesContext<'a, '_>) -> Svgr<'a> {
                let words = self.caps.render(&mut frame, ctx);
                svgr!(
                    <svg xmlns="http://www.w3.org/2000/svg" width={$w} height={$h} viewBox={format!("0 0 {} {}", $w, $h)}>
                        {words}
                    </svg>
                )
            }
        }
    };
}
aspect_video!(Vertical, 1080, 1920);
aspect_video!(Wide, 1920, 1080);
aspect_video!(Square, 1080, 1080);
aspect_video!(Portrait, 1080, 1350);

fn main() -> ExitCode {
    let path = match std::env::var("VS_FX_SPEC") {
        Ok(p) => p,
        Err(_) => {
            eprintln!("vs-fx: set VS_FX_SPEC to the spec JSON (vs wordcaps writes it)");
            return ExitCode::FAILURE;
        }
    };
    let spec: Spec = match std::fs::read_to_string(&path).map_err(|e| e.to_string()).and_then(|t| serde_json::from_str(&t).map_err(|e| e.to_string())) {
        Ok(s) => s,
        Err(e) => {
            eprintln!("vs-fx: {path}: {e}");
            return ExitCode::FAILURE;
        }
    };
    let folder = match MediaDirectory::read_folder(&spec.media) {
        Ok(m) => m,
        Err(e) => {
            eprintln!("vs-fx: {}: {e}", spec.media);
            return ExitCode::FAILURE;
        }
    };
    let media = match folder.process_media_source() {
        Ok(m) => m,
        Err(e) => {
            eprintln!("vs-fx: {}: {e}", spec.media);
            return ExitCode::FAILURE;
        }
    };
    let caps = captions(&spec);
    // ProRes 4444 with alpha in .mov: FFmpeg's own encoder (LGPL), no GPL codec, exact transparency.
    let opts = || RenderOptions {
        media: Some(&media),
        load_system_fonts: true,
        video_encoder_options: EncoderOptions {
            preferred_encoder: Some("prores_ks"),
            pixel_format: fframes::AVPixelFormat::AV_PIX_FMT_YUVA444P10LE,
            color_matrix: YuvMatrix::Bt709,
            ..Default::default()
        },
        audio_encoder_options: EncoderOptions { preferred_encoder: Some("aac"), ..Default::default() },
        ..Default::default()
    };
    match spec.aspect.as_str() {
        "16:9" => cli::new(&Wide { spec: spec.clone(), caps }, opts()).run(),
        "1:1" => cli::new(&Square { spec: spec.clone(), caps }, opts()).run(),
        "4:5" => cli::new(&Portrait { spec: spec.clone(), caps }, opts()).run(),
        _ => cli::new(&Vertical { spec: spec.clone(), caps }, opts()).run(),
    }
}
