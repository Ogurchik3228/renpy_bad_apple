init python in BadApple:
    import time, struct
    from store import config
    BA_W, BA_H = config.screen_width, config.screen_height
    BPATH = "badapple.bad" # relative path to struct around game/
    START_BLOCK = 9 # Size of each block
    PALS = [{"void": "#000000", "bg": "#ffffff", "fg": "#000000", "accent": "#ffd23f"}, # list of colors, which applied to render Solids, through "C" clicks
        {"void": "#000000", "bg": "#00140a", "fg": "#3cff7a", "accent": "#3cff7a"},
        {"void": "#000000", "bg": "#140a00", "fg": "#ffb43a", "accent": "#ffb43a"},
        {"void": "#000000", "bg": "#001020", "fg": "#7fd8ff", "accent": "#7fd8ff"},
        {"void": "#000000", "bg": "#100014", "fg": "#ff5fd8", "accent": "#ff5fd8"}]
    ba = None
    def pal():
        if ba is None:
            return PALS[0]
        return PALS[ba["pal"] % len(PALS)]
    def load():
        st = {"error": "", "data": b"", "offsets": (), "frame": 0, "pos": 0.0, "duration": 0.0, "frame_dur": 1.0 / 30.0, "frame_count": 0, "gw": 160, "gh": 120, "bs": START_BLOCK, "pal": 0,
"invert": False, "muted": False, "loop": False, "playing": False, "audio_name": "", "audio_started": False, "internal_clock": 0.0, "internal_base": time.time(), "runs": [], "runs_key": -1}
        try:
            if not renpy.loadable(BPATH):
                st["error"] = "there's no apple"
                return st
            f = renpy.file(BPATH)
            data = f.read()
            f.close()
        except Exception:
            st["error"] = "bad apple was eaten"
            return st
        if len(data) < 20 or data[:4] != b"BAP1":
            st["error"] = "bad apple is not a bad apple"
            return st
        try:
            ver, gw, gh, frame_us, frame_count, alen = struct.unpack_from("<HHHIIH", data, 4)
        except Exception:
            st["error"] = "apple not look like an apple"
            return st
        if ver != 1 or gw <= 0 or gh <= 0 or frame_count <= 0 or frame_us <= 0:
            st["error"] = "apple is too small"
            return st
        apos = 20
        if apos + alen > len(data):
            st["error"] = "good apple"
            return st
        audio = data[apos:apos + alen].decode("utf-8", "replace")
        offpos = apos + alen
        if offpos + frame_count * 4 > len(data):
            st["error"] = "too much worms"
            return st
        try:
            offsets = struct.unpack_from("<%dI" % frame_count, data, offpos)
        except Exception:
            st["error"] = "it's worm"
            return st
        frames_start = offpos + frame_count * 4
        if not offsets or offsets[0] < frames_start or offsets[-1] >= len(data):
            st["error"] = "bad apple is falling down"
            return st
        frame_dur = frame_us / 1000000.0
        max_bs = max(1, min(BA_W // gw, BA_H // gh))
        bs = max(1, min(START_BLOCK, max_bs))
        st.update({"data": data, "offsets": offsets, "gw": gw, "gh": gh, "frame_us": frame_us, "frame_count": frame_count, "frame_dur": frame_dur, "duration": frame_count * frame_dur, "bs": bs, "audio_name": audio if audio and renpy.loadable(audio) else ""})
        return st
    def runs():
        if ba is None or ba["error"]:
            return []
        fr = ba["frame"]
        if ba["runs_key"] == fr:
            return ba["runs"]
        if fr < 0 or fr >= ba["frame_count"]:
            fr = 0
            ba["frame"] = 0
        off = ba["offsets"][fr]
        data = ba["data"]
        if off + 2 > len(data):
            runs = []
        else:
            rc = struct.unpack_from("<H", data, off)[0]
            off += 2
            size = rc * 6
            if off + size > len(data):
                runs = []
            else:
                vals = struct.unpack_from("<%dH" % (rc * 3), data, off)
                runs = [(vals[i], vals[i + 1], vals[i + 2]) for i in range(0, rc * 3, 3)]
        ba["runs"] = runs
        ba["runs_key"] = fr
        return runs
    def canvas():
        bs = ba["bs"]; cw = ba["gw"] * bs; ch = ba["gh"] * bs
        return (BA_W - cw) // 2, (BA_H - ch) // 2, cw, ch
    def current_pos():
        if not ba["playing"]:
            return ba["pos"]
        if ba["audio_name"] and ba["audio_started"]:
            p = renpy.music.get_pos(channel="music")
            if p is not None:
                ba["pos"] = p
                ba["internal_clock"] = p
                ba["internal_base"] = time.time()
                return p
        p = ba["internal_clock"] + (time.time() - ba["internal_base"])
        ba["pos"] = p
        return p
    def set_frame(p):
        fr = int(p / ba["frame_dur"])
        if fr < 0:
            fr = 0
        if fr >= ba["frame_count"]:
            fr = ba["frame_count"] - 1
        ba["frame"] = fr
    def tick():
        if ba is None or ba["error"] or not ba["playing"]:
            return
        p = current_pos()
        if p >= ba["duration"]:
            if ba["loop"]:
                seek(0.0)
            else:
                ba["playing"] = False
                ba["pos"] = ba["duration"]
                ba["frame"] = ba["frame_count"] - 1
                if ba["audio_name"] and ba["audio_started"]:
                    renpy.music.set_pause(True, channel="music")
            return
        ba["pos"] = p
        set_frame(p)
    def play_audio(t, pause_after=False):
        if not ba["audio_name"]:
            return
        try:
            if t <= 0.001:
                renpy.music.play(ba["audio_name"], channel="music", loop=False)
            else:
                renpy.music.play("<from %.3f>%s" % (t, ba["audio_name"]), channel="music", loop=False)
            ba["audio_started"] = True
            renpy.music.set_volume(0.0 if ba["muted"] else 1.0, channel="music")
            if pause_after:
                renpy.music.set_pause(True, channel="music")
        except Exception:
            ba["audio_name"] = ""
            ba["audio_started"] = False
    def play():
        if ba is None or ba["error"]:
            return
        ba["playing"] = True
        ba["internal_clock"] = ba["pos"]
        ba["internal_base"] = time.time()
        play_audio(ba["pos"])
    def pause():
        if ba is None or ba["error"]:
            return
        ba["pos"] = current_pos()
        ba["internal_clock"] = ba["pos"]
        ba["playing"] = False
        if ba["audio_name"] and ba["audio_started"]:
            renpy.music.set_pause(True, channel="music")
    def seek(t):
        if ba is None or ba["error"] or ba["duration"] <= 0.0:
            return
        t = max(0.0, min(float(t), ba["duration"] - 0.001))
        ba["pos"] = t
        ba["internal_clock"] = t
        ba["internal_base"] = time.time()
        set_frame(t)
        if ba["audio_name"]:
            play_audio(t, pause_after=not ba["playing"])
    def seek_rel(d):
        if ba is None or ba["error"]:
            return
        seek(current_pos() + d)
    def toggle():
        if ba is None or ba["error"]:
            return
        if ba["playing"]:
            pause()
        else:
            if ba["pos"] >= ba["duration"] - ba["frame_dur"]:
                ba["playing"] = True
                seek(0.0)
            else:
                ba["playing"] = True
                ba["internal_clock"] = ba["pos"]
                ba["internal_base"] = time.time()
                if ba["audio_name"] and ba["audio_started"]:
                    renpy.music.set_pause(False, channel="music")
                else:
                    play_audio(ba["pos"])
    def restart():
        if ba is None or ba["error"]:
            return
        ba["playing"] = True
        seek(0.0)
    def block(d):
        if ba is None or ba["error"]:
            return
        max_bs = max(1, min(BA_W // ba["gw"], BA_H // ba["gh"]))
        ba["bs"] = max(1, min(max_bs, ba["bs"] + d))
    def palette():
        if ba is not None:
            ba["pal"] = (ba["pal"] + 1) % len(PALS)
    def invert():
        if ba is not None:
            ba["invert"] = not ba["invert"]
    def mute():
        if ba is None or ba["error"]:
            return
        ba["muted"] = not ba["muted"]
        if ba["audio_name"]:
            renpy.music.set_volume(0.0 if ba["muted"] else 1.0, channel="music")
    def loop():
        if ba is not None:
            ba["loop"] = not ba["loop"]
    def stop():
        if ba is None:
            return
        ba["playing"] = False
        if ba["audio_name"] and ba["audio_started"]:
            renpy.music.stop(channel="music")
screen badapple():
    if BadApple.ba is None or BadApple.ba["error"]:
        add Solid("#000000", xysize=(BadApple.BA_W, BadApple.BA_H)) pos (0, 0)
    else:
        $ p = BadApple.pal()
        add Solid(p["void"], xysize=(BadApple.BA_W, BadApple.BA_H)) pos (0, 0)
        $ cx, cy, cw, ch = BadApple.canvas()
        $ bg = p["fg"] if BadApple.ba["invert"] else p["bg"]
        $ fg = p["bg"] if BadApple.ba["invert"] else p["fg"]
        $ bs = BadApple.ba["bs"]
        add Solid(bg, xysize=(cw, ch)) pos (cx, cy)
        for x, y, l in BadApple.runs():
            add Solid(fg, xysize=(l * bs, bs)) pos (cx + x * bs, cy + y * bs)
        if BadApple.ba["duration"] > 0.0:
            $ pw = int(BadApple.BA_W * BadApple.ba["pos"] / BadApple.ba["duration"])
            if pw > 0:
                add Solid(p["accent"], xysize=(pw, 2)) pos (0, BadApple.BA_H - 2)
        if BadApple.ba["playing"]:
            timer BadApple.ba["frame_dur"] repeat True action Function(BadApple.tick)
    key "K_SPACE" action Function(BadApple.toggle)
    key "K_LEFT" action Function(BadApple.seek_rel, -5.0)
    key "K_RIGHT" action Function(BadApple.seek_rel, 5.0)
    key "K_UP" action Function(BadApple.block, 1)
    key "K_DOWN" action Function(BadApple.block, -1)
    key "K_c" action Function(BadApple.palette)
    key "K_i" action Function(BadApple.invert)
    key "K_m" action Function(BadApple.mute)
    key "K_l" action Function(BadApple.loop)
    key "K_r" action Function(BadApple.restart)
    key "K_ESCAPE" action Return()
label start:
    $ BadApple.ba = BadApple.load()
    if BadApple.ba["error"]:
        return
    $ BadApple.play()
    call screen badapple
    $ BadApple.stop()
    return