#!/usr/bin/env python3
"""EasyRPG Player as a libretro core, driven from Python, frame by frame.

    probe.py <core.so> <game folder> <map> <x> <y> <out.png>

starts a new game, jumps to a cell of a map and saves what is seen. As a module:

    core = Core("easyrpg_libretro.so", "game/")
    core.new_game()
    core.teleport(298, 8, 12)
    core.lib.px_set_switch(3101, 1)
    core.run(60, "right")            # 60 frames with the button held
    core.image().save("out.png")

The px_ functions are in src/platform/libretro/probe.cpp. One Core a process.
Needs Pillow. RPG_RTP_PATH, RPG2K_RTP_PATH... say where the RTP is, as always.
"""
import ctypes as C
import os
import sys
import tempfile

from PIL import Image

BUTTONS = {"b": 0, "y": 1, "select": 2, "start": 3, "up": 4, "down": 5, "left": 6,
           "right": 7, "a": 8, "x": 9, "l": 10, "r": 11}
MAP_SCENE = 2


class Variable(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class FrameTime(C.Structure):
    _fields_ = [("callback", C.c_void_p), ("reference", C.c_int64)]


ENVIRONMENT = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VIDEO = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
SAMPLE = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
SAMPLES = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL = C.CFUNCTYPE(None)
INPUT = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
TICK = C.CFUNCTYPE(None, C.c_int64)


class Core:
    def __init__(self, core, game, save=None):
        """`save` is where the game saves: a new temporary folder by default."""
        self._save = os.fsencode(save or tempfile.mkdtemp(prefix="easyrpg-probe-"))
        self._held, self._frame, self._tick, self._variables = set(), None, None, {}
        self.lib = lib = C.CDLL(os.path.abspath(core))
        # Kept in the object: the core calls them for as long as it lives.
        self._callbacks = [
            ENVIRONMENT(self._environment), VIDEO(self._video), SAMPLE(lambda left, right: None),
            SAMPLES(lambda data, frames: frames), POLL(lambda: None), INPUT(self._input)]
        for name in ("px_bgm", "px_ev_sprite", "px_hero_sprite", "px_picture"):
            getattr(lib, name).restype = C.c_char_p
        lib.retro_load_game.restype = C.c_bool
        lib.retro_set_environment(self._callbacks[0])
        lib.retro_init()
        for name, callback in zip(("video_refresh", "audio_sample", "audio_sample_batch",
                                   "input_poll", "input_state"), self._callbacks[1:]):
            getattr(lib, "retro_set_" + name)(callback)
        database = os.path.join(os.path.abspath(game), "RPG_RT.ldb")
        if not lib.retro_load_game(C.byref(GameInfo(os.fsencode(database), None, 0, None))):
            raise RuntimeError(f"the core does not load {database}")

    def _environment(self, command, data):
        command &= 0xFFFF
        if command in (9, 31):  # the system's and the saves' folders
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._save
        elif command == 21:  # the frame time's callback, without which no time passes
            self._tick = TICK(C.cast(data, C.POINTER(FrameTime))[0].callback)
        elif command == 16:  # the options, each at its default
            options, i = C.cast(data, C.POINTER(Variable)), 0
            while options[i].key:
                self._variables[options[i].key] = options[i].value.split(b"; ")[1].split(b"|")[0]
                i += 1
        elif command == 15:  # an option's value
            option = C.cast(data, C.POINTER(Variable))
            if option[0].key not in self._variables:
                return False
            option[0].value = self._variables[option[0].key]
        elif command in (3, 17):  # duplicated frames, yes; options changed, no
            C.cast(data, C.POINTER(C.c_bool))[0] = command == 3
        elif command not in (10, 37):  # the pixel format and the geometry
            return False
        return True

    def _video(self, data, width, height, pitch):
        if data:
            self._frame = data, width, height, pitch

    def _input(self, port, device, index, button):
        return int(port == 0 and button in self._held)

    def run(self, frames=1, *buttons):
        """Runs frames, of a sixtieth of a second, with the buttons held."""
        self._held = {BUTTONS[b] for b in buttons}
        for _ in range(frames):
            if self._tick:
                self._tick(16667)
            self.lib.retro_run()

    def new_game(self, limit=1500):
        """From the title into the first map, confirming whatever is asked."""
        for frame in range(limit):
            if self.lib.px_ready() and self.lib.px_scene() == MAP_SCENE:
                return
            self.run(1, *(["a"] if frame > 60 and frame % 30 < 3 else []))
        raise RuntimeError(f"no map after {limit} frames")

    def teleport(self, map_id, x, y, frames=200):
        """Jumps, and runs until the map is seen."""
        self.lib.px_teleport(map_id, x, y)
        self.run(frames)

    def image(self):
        data, width, height, pitch = self._frame
        return Image.frombuffer("RGB", (width, height), C.string_at(data, pitch * height),
                                "raw", "BGRX", pitch, 1).copy()


if __name__ == "__main__":
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    core = Core(sys.argv[1], sys.argv[2])
    core.new_game()
    core.teleport(*map(int, sys.argv[3:6]))
    core.image().save(sys.argv[6])
    print("map", core.lib.px_map(), "at", core.lib.px_x(), core.lib.px_y(), "busy", core.lib.px_busy())
