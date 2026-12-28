<p align="center"><img src="docs_vita/openlara.png" alt="OpenLara"></p>
<p align="center"><img src="docs_vita/openlara2.png" alt="OpenLara 2"></p>

# OpenLara for PS Vita

Tomb Raider and Tomb Raider II on the PS Vita, running natively at 960x544 and 60 fps.

This is the Vita version of [XProger's OpenLara](https://github.com/XProger/OpenLara), made faster and prettier:

- **60 fps** (50 or more when deep water fills the screen), at the Vita's full resolution, with smooth edges (4x multisampling), shadows and dynamic light.
- **Real water**: waves, refraction and reflections, rewritten for the Vita's GPU.
- **The skies of Tomb Raider II**, with their clouds and hills.
- **The braid in Tomb Raider I**: Core Design left an unfinished one on the disc. Here Lara has it in the whole game.
- **Two apps**: OpenLara and OpenLara 2 live side by side, each with its own game and its own saves.

## Install

1. Download `OpenLara1.vpk` (Tomb Raider) or `OpenLara2.vpk` (Tomb Raider II) from the [latest release](../../releases/latest) and install it with VitaShell.
2. Copy the files of your own PlayStation disc to the Vita:
   - Tomb Raider: the folders `PSXDATA`, `DELDATA`, `DEMODATA` and `FMV` in `ux0:data/OPENLARA1`
   - Tomb Raider II: the folders `DATA`, `PIX`, `PIXUS` and `FMV` in `ux0:data/OPENLARA2`

You need a Vita with HENkaku or Enso. No game files are included.

The music on the disc is made of audio tracks: put them in the `audio/1` folder, as `track_02.ogg` and so on.

With a pad (a PS TV, or a PC with [Vita on the PC](https://github.com/marcellomassardo-collab/vita-pc)), L2 and R2 are the side steps, as on the PlayStation.

## HD textures (optional)

<p align="center"><img src="docs_vita/hd.jpg" alt="The same place with the original and the HD textures"></p>

The game can show textures four times sharper, still at 60 fps. They are made on a PC from your own game, so there are none to download:

1. On the Vita, make the folder `HD` and, inside it, the folder `dump`: `ux0:data/OPENLARA1/HD/dump` (or `OPENLARA2`).
2. Play. Every level you open writes its textures in `dump`, once.
3. Copy the `.raw` files to a PC and run [docs_vita/hd_textures.py](docs_vita/hd_textures.py), which uses [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/releases). It needs a graphics card with Vulkan and takes a minute or two for each level:
   `python hd_textures.py <folder of realesrgan-ncnn-vulkan> <folder with the .raw files> <folder for the .hd files>`
4. Copy the `.hd` files to `ux0:data/OPENLARA1/HD` (or `OPENLARA2`).

They take up to 50 MB for each level, and levels take about three seconds more to load. To go back, rename the `HD` folder.

## Build

With VitaSDK: `cmake -S src/platform/psv -B build && cmake --build build`. It makes both packages.

The licence is the same as OpenLara's (BSD 2-Clause). The original README follows.

With the help of [Claude Code](https://claude.com/claude-code) :)

---

# OpenLara
Classic Tomb Raider open-source engine

[WebGL build with demo level](http://xproger.info/projects/OpenLara/)

[Standalone version](https://github.com/XProger/OpenLara/releases/tag/latest)

[Roadmap](https://github.com/XProger/OpenLara/issues/353)

[![License](https://img.shields.io/badge/License-BSD%202--Clause-orange.svg)](https://opensource.org/licenses/BSD-2-Clause)  

## Links
[![Twitter](https://badgen.net/badge/icon/twitter?icon=twitter&label)](https://twitter.com/XProger_san)
[![Discord](https://badgen.net/badge/icon/discord?icon=discord&label)](https://discord.gg/EF8JaQB)
[![Telegram](https://badgen.net/badge/icon/telegram?icon=telegram&label)](https://t.me/openlara)
* [YouTube channel](https://www.youtube.com/c/TimurGagiev)
* [Tomb Raider Forums thread](http://www.tombraiderforums.com/showthread.php?t=216618)

## Screenshots
![Waterfall](http://xproger.info/projects/OpenLara/shots/waterfall.jpg)
![Double-aim](http://xproger.info/projects/OpenLara/shots/multi-aim.jpg)
![Caustics](http://xproger.info/projects/OpenLara/shots/caustics.jpg)
![Cutscene](http://xproger.info/projects/OpenLara/shots/cut1.jpg)
![Cistern](http://xproger.info/projects/OpenLara/shots/flipmap.jpg)
![Opera](http://xproger.info/projects/OpenLara/shots/tr2_opera.jpg)
![Unwater](http://xproger.info/projects/OpenLara/shots/tr2_unwater1.jpg)
![Temple](http://xproger.info/projects/OpenLara/shots/tr3_temple.jpg)
