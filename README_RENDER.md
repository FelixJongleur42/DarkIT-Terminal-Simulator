Render terminal-style typing animation to MP4

Quick steps

1) Install requirements (use a virtualenv if desired)

```powershell
python -m pip install -r requirements.txt
```

2) Render frames and assemble to MP4 (two-step)

```powershell
# render frames
python .\render_terminal_video.py --slides .\slides.sh --frames-dir .\render_frames --fps 30 --width 720 --height 480 --fontsize 36

# assemble with ffmpeg (requires ffmpeg in PATH)
ffmpeg -y -framerate 30 -i .\\render_frames\\frame%06d.png -c:v libx264 -pix_fmt yuv420p out.mp4
```

3) One-step: render and run ffmpeg automatically

```powershell
python .\render_terminal_video.py --slides .\slides.sh --fps 30 --width 720 --height 480 --fontsize 36 --ffmpeg --out out.mp4
```

Notes & tips

- The script uses a simple wrap implementation matching the `wrap_text` behavior in `slides.sh` (max 30 chars, prefer space breaks, fall back to `-`, then hard-break).
- By default the script looks for common Windows fonts (Consola/Arial). Provide `--font "C:\\Windows\\Fonts\\arial.ttf"` to force a specific font.
- Tweak `--char-delay` (seconds per character) and `--pause` (seconds between quotes) for different typing speeds.
- If you prefer an authentic terminal look, increase `--fontsize` and `--width`/`--height` accordingly; the default is 720x480.
- If you want a transparent background or different colors, edit `render_terminal_video.py` theme variables.
