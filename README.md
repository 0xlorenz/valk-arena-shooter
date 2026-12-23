# valk-arena-shooter

A fast 1v1 arena shooter in the style of the classic arena games, written in [Valk](https://valk-lang.dev) on top of SDL3's GPU API. One arena, three weapons, one opponent that plays by the same rules as you.

![The opponent](design/in-game/bot.png)

| | |
| --- | --- |
| ![Shock combo](design/in-game/shock-combo.png) | ![Flak cannon](design/in-game/flak-gallery.png) |

## Running it

You need:

- `vman`, the package manager of [Valk](https://valk-lang.dev); it installs the right Valk version for you
- `glslc` (from shaderc) to compile the shaders
- SDL3
- a graphics card with Vulkan support

```sh
vman use         # install/switch to correct valk version
vman install     # fetch the packages
make run         # compile shaders, build and start
```

Developed and tested on Linux.

## Controls

| | |
| --- | --- |
| WASD | move |
| double-tap a direction | dodge |
| Space | jump |
| 1 / 2 / 3 or mouse wheel | shock rifle / rocket launcher / flak cannon |
| left / right mouse button | primary / secondary fire |
| F11 | fullscreen |
| Esc | release the mouse |

Fire a shock orb with the right button and hit it with the left one: that is the shock combo.

## The code

| | |
| --- | --- |
| `src/game` | movement, weapons, HUD, and the bot: `nav.valk` finds its way, `bot.valk` decides, `body.valk` animates |
| `src/world` | the arena: collision, lights and materials |
| `src/gfx`, `shaders` | renderer |
| `src/audio` | sound mixer |
| `tools/art` | scripts that generate every model, texture and sound, see [its README](tools/art/README.md) |
| `design` | concept art and screenshots |

```sh
make test        # unit tests plus simulated matches against the bot
make lint
```

## Credits

- Textures and prop models: [Poly Haven](https://polyhaven.com), CC0
- Sounds: layered from CC0 recordings, listed in [recordings.txt](tools/art/recordings.txt)
- HUD font: [Oxanium](https://github.com/sevmeyer/oxanium), [SIL Open Font License](tools/art/fonts/OFL.txt)

## License

[MIT](LICENSE). The third-party material listed under Credits keeps its own license.
