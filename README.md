# Bad Apple!! Solid Edition

This is a Ren'Py project that renders the "Bad Apple!!" music video using only `Solid()` objects. No images, no sprites, no external displayables. Just thousands of colored rectangles drawn in real-time.

It's made for fun.

## How it works

The core idea is simple:
1. We take the original video.
2. We convert every frame into a low-resolution grid (e.g., 160x120 cells).
3. For each cell, we check if it's "black" or "white".
4. We compress consecutive black cells horizontally into single runs (RLE - Run-Length Encoding).
5. These runs are saved into a custom binary file called `.bad`.
6. During playback, Ren'Py reads this file and draws one `Solid()` per run.

So instead of storing megabytes of pixel data, we store just coordinates and lengths. The audio is kept separate as a standard `.ogg` or `.mp3` file.

## File Structure

```text
game/
├── ... # All other Ren'Py stuff
├── script.rpy # Main code for rendering and controls
├── badapple.bad # Custom packed video data (frames + offsets)
└── badapple_audio.ogg # Extracted audio track
packagebd.py # Python script to generate .bad from any video
README.md # You are here
```

## Controls

While playing, you can interact with the renderer:

*   **SPACE**: Play/Pause toggle.
*   **LEFT / RIGHT ARROWS**: Seek backward/forward by 5 seconds.
*   **UP / DOWN ARROWS**: Change block size. Larger blocks mean fewer Solids but lower resolution. Smaller blocks mean more detail but heavier load.
*   **C**: Cycle color palettes (White/Black, Green, Amber, Blue, Pink).
*   **I**: Invert colors (swap background and foreground). Useful if your monitor burns out or you hate white backgrounds.
*   **M**: Mute/unmute audio.
*   **L**: Toggle loop mode. If off, it stops at the end. If on, it restarts immediately.
*   **R**: Restart from beginning.
*   **ESC**: Exit the scene and return to menu/skipping.

There is also a thin progress bar at the bottom of the screen showing current position relative to total duration. Clicking anywhere does nothing special except maybe confusing you.

## Generating the Video Data

You can create the `.bad` file yourself from a source video (like an MKV or MP4). This requires Python and FFmpeg installed on your system.

### Prerequisites

*   Install FFmpeg: `sudo apt install ffmpeg` (or equivalent for your OS).
*   Make sure `python` is available.

### Command Line Usage

Run the packing script like this:

```bash
python packagebd.py input_video game/badapple.bad --grid 160x120 --fps 30 --threshold 128
```

Arguments explained:

*   `input_video`: Your source video file. Can be anything FFmpeg supports.
*   `game/badapple.bad`: Output path for the packed frame data. Must match what's defined in `script.rpy` variable `BPATH`.
*   `--grid 160x120`: Resolution of the logical grid. Higher numbers = more detail = slower performance. Default: 160x120.
*   `--fps 30`: Target framerate for timing calculation. Used to calculate frame duration internally.
*   `--threshold 128`: Brightness cutoff for deciding "black vs white". Values below threshold become filled solids; above remain empty/background. Adjust based on contrast preference.
*   Audio extraction happens automatically unless specified otherwise. Script tries OGG first, then MP3, finally WAV. Result named similarly to output basename plus `_audio.ext`.

Example full command generating everything needed:

```bash
python packagebd.py ~/Downloads/badapple_official.mp4 game/badapple.bad \
    --grid 160x120 \
    --fps 30 \
    --threshold 128
```

After running successfully, you'll see something like:

```text
packed 6572 frames, grid 160x120, audio badapple_audio.ogg
```