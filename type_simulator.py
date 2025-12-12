#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Non-interactive terminal typing simulator for the `QUOTES` array in `slides.sh`.
Usage example:
  python type_simulator.py --slides slides.sh --delay 0.04 --pause 0.8

Run this in a dedicated terminal window and use `ffmpeg` (gdigrab) or OBS to record.
"""

import sys
import time
import re
import argparse


def extract_quotes(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'declare -a QUOTES=\(\n(.*?)\n\)', text, re.S)
    if not m:
        return []
    block = m.group(1)
    # find all double-quoted strings in the block
    quotes = re.findall(r'"([^"]*?)"', block)
    return [q.replace('\\n', '\n') for q in quotes]


def type_line(s, char_delay=0.04, cursor='_'):
    # hide real cursor (ANSI)
    sys.stdout.write('\x1b[?25l')
    sys.stdout.flush()
    for ch in s:
        sys.stdout.write(ch)
        # draw synthetic cursor
        sys.stdout.write(cursor)
        sys.stdout.flush()
        time.sleep(char_delay)
        # erase cursor
        sys.stdout.write('\b')
        sys.stdout.flush()
    sys.stdout.write('\n')
    sys.stdout.flush()


def blink_cursor(times=6, interval=0.35, cursor='_'):
    for _ in range(times):
        sys.stdout.write(cursor)
        sys.stdout.flush()
        time.sleep(interval)
        # erase by overwriting with space then backspace
        sys.stdout.write('\b \b')
        sys.stdout.flush()
        time.sleep(interval)


def main():
    p = argparse.ArgumentParser(description='Type simulator for QUOTES in slides.sh')
    p.add_argument('--slides', default='slides.sh', help='path to slides.sh containing QUOTES')
    p.add_argument('--delay', type=float, default=0.04, help='delay between characters (s)')
    p.add_argument('--pause', type=float, default=0.8, help='pause between quotes (s)')
    p.add_argument('--blink-times', type=int, default=6, help='how many cursor blinks after each quote')
    p.add_argument('--blink-interval', type=float, default=0.35, help='cursor blink half-period (s)')
    p.add_argument('--cursor', default='_', help='character to use as synthetic cursor')
    args = p.parse_args()

    quotes = extract_quotes(args.slides)
    if not quotes:
        print('Keine QUOTES gefunden in', args.slides, file=sys.stderr)
        sys.exit(2)

    try:
        for q in quotes:
            type_line(q, char_delay=args.delay, cursor=args.cursor)
            blink_cursor(times=args.blink_times, interval=args.blink_interval, cursor=args.cursor)
            time.sleep(args.pause)
    except KeyboardInterrupt:
        pass
    finally:
        # show real cursor again
        sys.stdout.write('\x1b[?25h')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
