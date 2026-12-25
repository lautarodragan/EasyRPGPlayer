# The probe

Drives the Player from a script: jump to a map, set a switch, hold a button,
run a number of frames, look at the picture. It is the libretro core with a few
C functions more, `src/platform/libretro/probe.cpp`, and `probe.py`, which
loads the core in Python. There is no window, no sound and no waiting: it runs
as fast as it can. It is not part of EasyRPG, only of this fork.

    git submodule update --init builds/libretro/libretro-common
    cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DPLAYER_TARGET_PLATFORM=libretro \
          -DBUILD_SHARED_LIBS=ON -DPLAYER_BUILD_LIBLCF=ON
    cmake --build build -j

    builds/libretro/probe/probe.py build/easyrpg_libretro.so <game folder> <map> <x> <y> out.png

`probe.py` says at its top how to use it as a module. Tried on Linux only.

To only see a map, the Player as it comes is enough:

    easyrpg-player --project-path <game folder> --new-game --start-map-id <map> --start-position <x> <y>
