# Security

## Reporting a vulnerability

Email [security contact address] with a description, the version (`vs version`) and steps to reproduce.
Please do not open a public issue. We acknowledge reports within 3 working days and aim to ship a fix for
confirmed high-severity issues within 30 days.

## How Video Studio handles your data

- **Footage and projects stay on your machine.** Video Studio uploads nothing unless you use a feature
  that does so by design: publishing a review or timeline page, an add-on (AI generation, voice, Drive
  delivery, social posting), or a link you ask it to fetch.
- **Keys** are entered through a hidden prompt (`vs keys ask` / `vs keys set`), stored in
  `~/.config/video-studio/` with mode 0600, outside your projects, and never printed in full.
- **Social posting** never posts without your approval of the exact plan.
- **Paid generation** (AI generation add-on) shows which account will be billed (`vs higgsfield current`)
  before anything is generated.
- **No telemetry** is sent by Video Studio. The third-party HyperFrames CLI has its own telemetry, which you
  can switch off (see CONFIGURATION.md).

## Supported versions

Security fixes are released for the current major version.
