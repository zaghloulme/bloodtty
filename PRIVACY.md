# Privacy

Bloodtty does not include analytics, telemetry, or crash reporting. On macOS
it checks for updates by default against the official signed appcast feed
(and exposes a manual **Check for Updates…** action); you can turn automatic
checks off in **Settings → Behavior** or with `auto-update = "off"`. On Linux,
updates are handled by apt, Flatpak, AppImage metadata, or your package
manager. It does not transfer information to any other networked system unless
you explicitly request it.

- Local terminal sessions run the shell you choose and communicate only with
  that shell on your machine.
- Remote sessions (`--ws`) connect only to the URL you pass.
- `+ssh` runs the system `ssh` client with the destination you pass.
- Configuration, scrollback, clipboard contents, and themes remain on your
  machine. There is no Bloodtty cloud service.
- Websites opened from terminal links are opened in your default browser using
  the system URL handler.

Third-party components included with Bloodtty have their own licenses and
notices; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
