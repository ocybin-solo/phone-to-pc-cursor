# Touch Cursor

Use a phone or tablet as a customizable mouse, scroll wheel, button pad and keyboard for your PC.

Open a web page on your phone, touch the screen, and the cursor on your computer moves. Around your fingers you can place your own buttons: mouse clicks, keyboard keys, a scroll strip, a WASD D-pad, or a ring of edge buttons. It works over Wi-Fi or a USB-tethered connection, and nothing needs to be installed on the phone.

> Early-stage project. It works well for browsing and for simple games, and some rough edges remain (see [Known issues](#known-issues)).

<!-- Add screenshots or a short GIF here, e.g. the landscape and portrait starter layouts -->

## How it works

```
 phone browser  ──(touches, over WebSocket)──▶  receiver.py on your PC  ──▶  real mouse / keyboard events
   index.html                                    (also serves index.html)
```

A browser page cannot move your computer's cursor by itself, so a small Python program (`receiver.py`) runs on the PC. It serves the touch page to your phone and turns the touch messages into mouse and keyboard input.

## Quick start

You need Python 3.9 or newer on the computer you want to control.

```bash
pip install -r requirements.txt
python receiver.py
```

The receiver prints a link such as `http://192.168.1.20:8765/?t=abc123` and, if `qrcode` is installed, a QR code. Open that link on your phone. The phone and PC must be on the same network (or the phone connected by USB tethering).

Options:

| Option | Meaning |
| --- | --- |
| `--port 8765` | Port to listen on |
| `--token mysecret` | Use a fixed pairing code instead of a random one |

On Windows, allow Python through the firewall for **private networks** when asked.

## Using it

- **Cursor finger.** Touch a mouse area and drag to move the cursor like a laptop trackpad. A quick tap clicks. Optional trackball mode keeps the cursor gliding after a flick.
- **Mouse areas.** If your layout has no mouse area, touching anywhere moves the cursor. Once you add one (a rectangle, or the center of a wheel), only touches that start inside it move the cursor, so a missed tap near your buttons does nothing. A touch that began inside can slide outside without losing control.
- **Buttons.** Left, right and middle click, any keyboard key, a scroll-wheel strip (with optional glide) and a button that opens the phone keyboard. Buttons hold only while a finger is on them: slide off to release, slide on to press. One finger can hold several overlapping buttons, which is how the WASD D-pad gets diagonals.
- **Button positions.** Each button either follows the cursor finger, stays where that finger first landed, or is fixed on the screen. A "stay pressed" option keeps a button down after the finger slides off.
- **Wheel.** A circular mouse area with 0 to 16 edge buttons around it. A rectangular mouse area can also get a frame of edge buttons.
- **Keyboard and voice typing.** The ⌨ button opens the phone's keyboard. Typed text, and the keyboard's microphone dictation, is typed on the PC. The canvas slides up while the keyboard is open.
- **Layout editor.** The ⚙ button opens the menu. The whole screen is shown as a small mock, so you can place buttons anywhere, including fixed positions on the far side of the screen.
- **Presets.** A preset stores separate portrait and landscape layouts plus its pointer settings. Presets are saved on the PC, in `touch-cursor-state.json` next to `receiver.py`, so they survive changes of phone, browser or IP address. A **Starter mouse** preset is included.
- **Flip 180°.** A per-device setting for holding the phone upside down.

## Limitations

- **Linux:** needs an X11 session. Wayland does not allow this kind of input injection.
- **macOS:** give your terminal Accessibility permission (System Settings, Privacy & Security).
- **Windows:** with display scaling, cursor speed may feel different; adjust the speed slider.
- **Games:** some games and anti-cheat systems ignore or flag synthetic input.
- **Phone browser:** the page is served over plain `http`, so the screen-wake-lock feature is unavailable. iPhone Safari does not support fullscreen for web pages; use Add to Home Screen.
- **Bluetooth:** acting as a native Bluetooth mouse is not supported. The connection uses your network.

## Security

The receiver lets whoever opens its link control your mouse and keyboard.

- Each run uses a random pairing code, and every request must include it.
- Traffic is plain `http` / `ws`, not encrypted. Use it on networks you trust, and do not expose the port to the internet.
- Stop the receiver (`Ctrl+C`) when you are done.

## Troubleshooting

- **Page will not load:** make sure the phone and PC are on the same network, that guest or "client isolation" Wi-Fi is not in use, and that the firewall allows the port. With USB tethering the PC may have a different IP address; the receiver prints every address it finds.
- **"No pairing code":** open the full link including `?t=...`, not just the address.
- **Typing or keys do nothing on Linux:** check you are on X11, not Wayland.

## Known issues

- Reported: Flip 180° may not work correctly on some devices.
- Layouts are stored in screen pixels at the size of the device they were made on, so a layout moved to a very different phone may need adjusting.

## Project layout

| File | Purpose |
| --- | --- |
| `index.html` | The touch page (no build step, no dependencies) |
| `receiver.py` | Serves the page and injects mouse and keyboard input |
| `requirements.txt` | Python dependencies |

## License

MIT. See [LICENSE](LICENSE).

Third-party libraries used by the receiver keep their own licenses: aiohttp (Apache-2.0), pynput (LGPL-3.0) and qrcode (BSD).
