#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render terminal-style typing animation directly to frames and (optionally) to MP4.

Usage:
  python render_terminal_video.py --slides slides.sh --out video.mp4 --fps 30

This script:
 - reads `QUOTES` from the provided `slides.sh`
 - applies wrapping rules (max 30 chars, prefer spaces, fall back to '-')
 - simulates typing with a blinking cursor
 - renders each frame (720x480 default) with a terminal chrome and writes PNG frames
 - optionally calls ffmpeg to assemble frames into an MP4 (if `--ffmpeg` given)

Requirements: Pillow

"""

import argparse
import os
import re
import shutil
import sys
import math
import random
from PIL import Image, ImageDraw, ImageFont


def extract_quotes(path):
    # Read the file and treat every non-empty line as one slogan/message.
    # This deliberately only supports the plain text format (one message per line).
    with open(path, encoding='utf-8') as f:
        lines = [l.strip() for l in f.readlines()]
    quotes = [l for l in lines if l]
    return quotes


def wrap_text(text, maxlen=24):
    # We want to break after commas, periods and colons, but NOT break inside a run of dots like '...'.
    # Strategy:
    # - First, insert newlines after punctuation except when the punctuation is a '.' that is followed by another '.'
    # - Then split on those newlines and wrap each part to maxlen characters,
    #   taking care not to split inside a run of dots (i.e. if the split point would cut a sequence of dots,
    #   move the whole run to the next line).
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ',:.' and not (ch == '.' and i + 1 < n and text[i+1] == '.'):
            out.append(ch)
            out.append('\n')
            i += 1
        else:
            out.append(ch)
            i += 1
    text = ''.join(out)
    parts = text.split('\n')
    out_lines = []
    for part in parts:
        s = part.strip()
        while s:
            if len(s) <= maxlen:
                out_lines.append(s)
                break
            prefix = s[:maxlen]
            # find last space in prefix
            pos = prefix.rfind(' ')
            if pos != -1:
                out_lines.append(s[:pos])
                s = s[pos+1:].lstrip()
                continue
            # no space: find last hyphen
            hy = prefix.rfind('-')
            if hy != -1:
                # include hyphen at EOL (like awk did)
                out_lines.append(s[:hy+1])
                s = s[hy+1:]
                continue
            # hard break: but avoid splitting inside a run of dots like '...'
            if prefix.endswith('.') and len(s) > maxlen and s[maxlen] == '.':
                # find start of the dot run that reaches into the prefix
                run_start = maxlen - 1
                while run_start >= 0 and s[run_start] == '.':
                    run_start -= 1
                run_start += 1
                if run_start > 0:
                    out_lines.append(s[:run_start])
                    s = s[run_start:].lstrip()
                    continue
                # else run starts at 0 (unlikely for short maxlen), fall back to hard break
            out_lines.append(prefix)
            s = s[maxlen:]
    return out_lines


def get_adjacent_key(ch):
    """Return a plausible adjacent key for a given character based on QWERTY layout.
    Preserve case of input character.
    """
    lower = ch.lower()
    rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    neighbors = []
    for ri, row in enumerate(rows):
        if lower in row:
            idx = row.index(lower)
            # same row neighbors
            if idx - 1 >= 0:
                neighbors.append(row[idx - 1])
            if idx + 1 < len(row):
                neighbors.append(row[idx + 1])
            # row above
            if ri - 1 >= 0:
                up = rows[ri - 1]
                if idx < len(up):
                    neighbors.append(up[idx])
                if idx - 1 >= 0 and idx - 1 < len(up):
                    neighbors.append(up[idx - 1])
            # row below
            if ri + 1 < len(rows):
                down = rows[ri + 1]
                if idx < len(down):
                    neighbors.append(down[idx])
                if idx + 1 < len(down):
                    neighbors.append(down[idx + 1])
            break

    if not neighbors:
        # fallback to nearby letters
        choices = list("asdfghjklqwertyuiopzxcvbnm")
        pick = random.choice(choices)
    else:
        pick = random.choice(neighbors)

    if ch.isupper():
        return pick.upper()
    return pick


def load_font(preferred=None, size=36):
    candidates = []
    if preferred:
        candidates.append(preferred)
    # Common Windows and fallback fonts
    candidates += [
        'C:\\Windows\\Fonts\\consolas.ttf',
        'C:\\Windows\\Fonts\\consola.ttf',
        'C:\\Windows\\Fonts\\cour.ttf',
        'C:\\Windows\\Fonts\\Courier New.ttf',
        'C:\\Windows\\Fonts\\courbd.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf'
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_frame(lines, width, height, font, title='dark_it', cursor_pos=None, cursor_style='block', theme='green', style='window', cursor_visible=True):
    # theme colors
    if theme == 'green':
        bg_color = (6, 6, 6)
        title_bar = (20, 20, 20)
        text_color = (160, 255, 160)
        accent = (70, 200, 110)
    else:
        bg_color = (12, 12, 12)
        title_bar = (30, 30, 30)
        text_color = (220, 220, 220)
        accent = (100, 100, 255)

    img = Image.new('RGB', (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # Draw window chrome for 'window' style; for 'terminal' style keep minimal chrome
    if style == 'window':
        draw.rectangle([0, 0, width, 36], fill=title_bar)
        draw.text((10, 6), title, font=font, fill=accent)
        draw.ellipse((width-90, 10, width-74, 26), fill=(255,80,80))
        draw.ellipse((width-70, 10, width-54, 26), fill=(255,200,80))
        draw.ellipse((width-50, 10, width-34, 26), fill=(80,200,120))
        left = 28
        top = 48
    else:
        # Terminal style: small border and no titlebar
        border = 6
        draw.rectangle([0, 0, width, height], outline=(30,30,30))
        left = 18
        top = 18

    line_spacing = int(font.size * 1.2)

    # compute start y to vertically center the block
    block_h = len(lines) * line_spacing
    y = top + max(0, (height - top - block_h) // 2)

    for i, line in enumerate(lines):
        draw.text((left, y + i * line_spacing), line, font=font, fill=text_color)

    # draw synthetic cursor if given (cursor_pos is (line_index, col_index))
    if cursor_pos is not None and cursor_visible:
        li, ci = cursor_pos
        if li >= 0 and li < len(lines):
            line = lines[li]
            prefix = line[:ci]
            px = left + draw.textlength(prefix, font=font)
            py = y + li * line_spacing
            if cursor_style == 'block':
                cw = max(2, int(font.size * 0.6))
                ch = int(font.size * 0.9)
                draw.rectangle([px, py, px + cw, py + ch], fill=text_color)
            elif cursor_style == 'underline':
                cw = max(2, int(font.size * 0.6))
                uy = py + int(font.size * 0.9)
                draw.rectangle([px, uy, px + cw, uy + 2], fill=text_color)
            elif cursor_style == 'bar':
                bw = max(2, int(font.size * 0.2))
                bh = int(font.size * 0.9)
                draw.rectangle([px, py, px + bw, py + bh], fill=text_color)

    # if cursor_pos is given but not visible, draw a subtle outline to avoid hard flicker
    if cursor_pos is not None and not cursor_visible:
        li, ci = cursor_pos
        if li >= 0 and li < len(lines):
            line = lines[li]
            prefix = line[:ci]
            px = left + draw.textlength(prefix, font=font)
            py = y + li * line_spacing
            if cursor_style == 'block':
                cw = max(2, int(font.size * 0.6))
                ch = int(font.size * 0.9)
                draw.rectangle([px, py, px + cw, py + ch], outline=text_color)
            elif cursor_style == 'underline':
                cw = max(2, int(font.size * 0.6))
                uy = py + int(font.size * 0.9)
                draw.rectangle([px, uy, px + cw, uy + 2], outline=text_color)
            elif cursor_style == 'bar':
                bw = max(2, int(font.size * 0.2))
                bh = int(font.size * 0.9)
                draw.rectangle([px, py, px + bw, py + bh], outline=text_color)

    return img


def assemble_frames_and_optional_ffmpeg(frames_dir, out, fps, call_ffmpeg, ffmpeg_opts=None):
    # use ffmpeg to assemble if requested and available
    if not call_ffmpeg:
        print('Frames written to', frames_dir)
        return
    base = f"ffmpeg -y -framerate {fps} -i {os.path.join(frames_dir, 'frame%06d.png')}"
    if ffmpeg_opts:
        cmd = f"{base} {ffmpeg_opts} {out}"
    else:
        cmd = f"{base} -c:v libx264 -pix_fmt yuv420p {out}"
    print('Running:', cmd)
    rc = os.system(cmd)
    if rc != 0:
        print('ffmpeg failed (exit code', rc, ')')
    else:
        print('Wrote video to', out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--slides', default='slogans.txt')
    p.add_argument('--out', default='out.mp4')
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--width', type=int, default=480)
    p.add_argument('--height', type=int, default=272)
    p.add_argument('--font', default=None)
    p.add_argument('--fontsize', type=int, default=32)
    p.add_argument('--char-delay', type=float, default=0.10, help='mean seconds per character')
    p.add_argument('--jitter', type=float, default=0.07, help='random jitter added/subtracted to char delay')
    p.add_argument('--typo-rate', type=float, default=0.06, help='probability to introduce a typo for a given character')
    p.add_argument('--max-quotes', type=int, default=0, help='limit number of quotes to render (0 = all)')
    p.add_argument('--pause', type=float, default=0.8)
    p.add_argument('--blink-times', type=int, default=6)
    p.add_argument('--blink-visible', type=float, default=0.6, help='seconds cursor stays visible during blink cycle')
    p.add_argument('--blink-off', type=float, default=0.25, help='seconds cursor stays hidden (outline shown) during blink cycle')
    p.add_argument('--frames-dir', default='render_frames')
    p.add_argument('--style', choices=['window','terminal'], default='terminal', help='Visual style: window (with titlebar) or terminal (minimal chrome)')
    p.add_argument('--cursor-style', choices=['block','underline','bar'], default='block', help='Cursor drawing style')
    p.add_argument('--theme', choices=['green','light'], default='green', help='Color theme')
    p.add_argument('--ffmpeg', action='store_true', help='Run ffmpeg after rendering frames to assemble video')
    p.add_argument('--ffmpeg-opts', default=None, help='Extra ffmpeg options to use when assembling frames (string). Example: "-c:v mpeg4 -vtag xvid -f avi"')
    args = p.parse_args()

    quotes = extract_quotes(args.slides)
    if not quotes:
        print('Keine QUOTES gefunden in', args.slides)
        sys.exit(2)

    if os.path.exists(args.frames_dir):
        shutil.rmtree(args.frames_dir)
    os.makedirs(args.frames_dir, exist_ok=True)

    font = load_font(args.font, size=args.fontsize)

    fps = args.fps
    frame_duration = 1.0 / fps
    frames = 0

    for qi, quote in enumerate(quotes):
        if args.max_quotes and qi >= args.max_quotes:
            break
        lines = wrap_text(quote, maxlen=24)
        # full text as lines; we will reveal characters across the joined lines with '\n'
        joined = '\n'.join(lines)

        # Build an action list (type/backspace/pause) with optional typos
        actions = []
        for ch in joined:
            if ch == '\n':
                # type newline
                delay = max(0.01, random.uniform(args.char_delay - args.jitter, args.char_delay + args.jitter))
                actions.append(('type', ch, delay))
                continue

            # decide typo
            if ch.isalpha() and random.random() < args.typo_rate:
                # introduce a typo: neighboring key or random letter
                typo_char = get_adjacent_key(ch)
                typo_delay = max(0.01, random.uniform(args.char_delay - args.jitter, args.char_delay + args.jitter))
                back_delay = max(0.01, args.char_delay * 0.45)
                corr_delay = max(0.01, random.uniform(args.char_delay - args.jitter, args.char_delay + args.jitter))
                actions.append(('type', typo_char, typo_delay))
                # small pause to mimic noticing mistake
                actions.append(('pause', None, max(0.01, args.char_delay * 0.6)))
                actions.append(('backspace', 1, back_delay))
                actions.append(('type', ch, corr_delay))
            else:
                delay = max(0.01, random.uniform(args.char_delay - args.jitter, args.char_delay + args.jitter))
                actions.append(('type', ch, delay))

        # simulate actions: apply action then render resulting state for action delay
        visible = ''
        for act, val, dly in actions:
            if act == 'type':
                visible += val
            elif act == 'backspace':
                # remove val characters
                n = val
                visible = visible[:-n] if n > 0 else visible
            elif act == 'pause':
                pass

            # render frames for this action's duration
            frames_for_action = max(1, int(math.ceil(dly / frame_duration)))
            for _ in range(frames_for_action):
                vis_lines = visible.split('\n') if visible else ['']
                last_line = vis_lines[-1]
                cursor_pos = (len(vis_lines)-1, len(last_line))
                img = render_frame(vis_lines, args.width, args.height, font, title=f"slide {qi+1}/{len(quotes)}", cursor_pos=cursor_pos, cursor_style=args.cursor_style, theme=args.theme, style=args.style)
                fname = os.path.join(args.frames_dir, f'frame{frames:06d}.png')
                img.save(fname)
                frames += 1

        # after typing completed, blink cursor
        # improved blink: show outline when "off" instead of removing cursor completely
        vis_frames = max(1, int(math.ceil(args.blink_visible * fps)))
        off_frames = max(1, int(math.ceil(args.blink_off * fps)))
        for _ in range(args.blink_times):
            # visible period
            for _ in range(vis_frames):
                cursor_pos = (len(lines)-1, len(lines[-1]))
                img = render_frame(lines, args.width, args.height, font, title=f"slide {qi+1}/{len(quotes)}", cursor_pos=cursor_pos, cursor_style=args.cursor_style, theme=args.theme, style=args.style, cursor_visible=True)
                fname = os.path.join(args.frames_dir, f'frame{frames:06d}.png')
                img.save(fname)
                frames += 1
            # off (outline) period
            for _ in range(off_frames):
                cursor_pos = (len(lines)-1, len(lines[-1]))
                img = render_frame(lines, args.width, args.height, font, title=f"slide {qi+1}/{len(quotes)}", cursor_pos=cursor_pos, cursor_style=args.cursor_style, theme=args.theme, style=args.style, cursor_visible=False)
                fname = os.path.join(args.frames_dir, f'frame{frames:06d}.png')
                img.save(fname)
                frames += 1

        # pause some frames
        pause_frames = int(math.ceil(args.pause * fps))
        for _ in range(pause_frames):
            img = render_frame(lines, args.width, args.height, font, title=f"slide {qi+1}/{len(quotes)}", cursor_pos=None, cursor_style=args.cursor_style, theme=args.theme, style=args.style)
            fname = os.path.join(args.frames_dir, f'frame{frames:06d}.png')
            img.save(fname)
            frames += 1

    print('Rendered', frames, 'frames to', args.frames_dir)
    assemble_frames_and_optional_ffmpeg(args.frames_dir, args.out, fps, args.ffmpeg, ffmpeg_opts=args.ffmpeg_opts)


if __name__ == '__main__':
    main()
