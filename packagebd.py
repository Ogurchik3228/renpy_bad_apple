#!/usr/bin/env python3
import argparse, io, struct, subprocess, sys
from array import array
from pathlib import Path
MAGIC = b"BAP1"
VERSION = 1
def read_exact(stream, size):
    buf = bytearray()
    while len(buf) < size:
        chunk = stream.read(size - len(buf))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)
def pack_frame(raw, gw, gh, thr):
    flat = array("H")
    for y in range(gh):
        row = raw[y * gw:(y + 1) * gw]
        x = 0
        while x < gw:
            if row[x] < thr:
                sx = x
                x += 1
                while x < gw and row[x] < thr:
                    x += 1
                length = x - sx
                if sx > 65535 or y > 65535 or length > 65535:
                    raise SystemExit("grid too large for uint16")
                flat.extend((sx, y, length))
            else:
                x += 1
    rc = len(flat) // 3
    if rc > 65535:
        raise SystemExit("too many runs in one frame, reduce grid")
    if sys.byteorder != "little":
        flat.byteswap()
    return struct.pack("<H", rc) + flat.tobytes()
def run_ffmpeg(cmd):
    try:
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except FileNotFoundError:
        return False, "ffmpeg not found"
    return res.returncode == 0, res.stderr.decode("utf-8", "replace")
def extract_audio(input_path, output_dir, base_name):
    attempts = [("ogg", ["libvorbis", "-q:a", "5"]), ("mp3", ["libmp3lame", "-q:a", "5"]), ("wav", ["pcm_s16le"])]
    for ext, codec in attempts:
        name = base_name + "_audio." + ext
        path = output_dir / name
        cmd = ["ffmpeg -hide_banner -loglevel error -y -i", str(input_path), "-vn -c:a"] + codec + [str(path)]
        ok, err = run_ffmpeg(cmd)
        if ok and path.exists() and path.stat().st_size > 0:
            return name
        if path.exists():
            path.unlink()
    return ""
def main():
    ap = argparse.ArgumentParser(description="Bad Apple frames format\nPacking coords and length of rectangles into file from video, like RLE.")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--grid", default="160x120")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--threshold", type=int, default=128)
    ap.add_argument("--audio-name", default="")
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()
    grid = args.grid.lower().replace("×", "x").replace("*", "x")
    gw, gh = (int(v) for v in grid.split("x", 1))
    if gw <= 0 or gh <= 0:
        raise SystemExit("bad grid")
    if gw > 65535 or gh > 65535:
        raise SystemExit("grid too bad")
    if args.fps <= 0:
        raise SystemExit("bad fps")
    input_path = Path(args.input).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if args.no_audio:
        audio_name = ""
    elif args.audio_name:
        audio_name = args.audio_name
    else:
        audio_name = extract_audio(input_path, output_path.parent, output_path.stem)
    frame_size = gw * gh
    frame_us = int(round(1000000.0 / args.fps))
    vf = f"scale={gw}:{gh}: flags=area, format=gray, fps={args.fps}"
    cmd = ["ffmpeg -hide_banner -loglevel error -i", str(input_path), "-map 0:v:0 -vf", vf, "-f rawvideo -pix_fmt gray -an -sn -"]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise SystemExit("ffmpeg not found, add ffmpeg to PATH")
    blob = io.BytesIO()
    offsets = []
    while True:
        raw = read_exact(proc.stdout, frame_size)
        if raw is None:
            break
        offsets.append(blob.tell())
        blob.write(pack_frame(raw, gw, gh, args.threshold))
    proc.stdout.close()
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit("ffmpeg failed: " + err)
    if not offsets:
        raise SystemExit("no frames badded")
    frame_count = len(offsets)
    audio_bytes = audio_name.encode("utf-8")
    header_size = 20 + len(audio_bytes) + 4 * frame_count
    with open(output_path, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<HHHIIH", VERSION, gw, gh, frame_us, frame_count, len(audio_bytes)))
        f.write(audio_bytes)
        for off in offsets:
            f.write(struct.pack("<I", header_size + off))
        f.write(blob.getvalue())
    print("packed {} frames, grid {}x{}, audio {}".format(frame_count, gw, gh, audio_name or "none"))
if __name__ == "__main__":
    main()