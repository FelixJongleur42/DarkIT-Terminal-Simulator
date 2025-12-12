"""
Create a looped version of `output/out6.avi` by concatenating it N times without re-encoding.

Usage:
  python loop_out6.py --count 10

This script uses ffmpeg's concat demuxer and `-c copy` so the video stream is not re-encoded.
It will not modify the original file and will create a unique output path if the destination exists.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile


def find_executable(name):
    return shutil.which(name) is not None


def make_unique_path(path):
    base, ext = os.path.splitext(path)
    i = 1
    candidate = path
    while os.path.exists(candidate):
        candidate = f"{base}_{i}{ext}"
        i += 1
    return candidate


def create_file_list(video_path, count, list_path):
    with open(list_path, 'w', encoding='utf-8') as f:
        for _ in range(count):
            # ffmpeg concat demuxer expects: file 'path'
            safe = video_path.replace("'", "\\'")
            f.write("file '{0}'\n".format(safe))


def loop_video(video, count, out):
    if not os.path.exists(video):
        print(f'ERROR: video not found: {video}', file=sys.stderr)
        return 2

    if not find_executable('ffmpeg'):
        print('ERROR: ffmpeg not found in PATH', file=sys.stderr)
        return 3

    out = make_unique_path(out)

    with tempfile.TemporaryDirectory() as td:
        list_path = os.path.join(td, 'inputs.txt')
        create_file_list(os.path.abspath(video), count, list_path)

        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat', '-safe', '0',
            '-i', list_path,
            '-c', 'copy',
            '-fflags', '+genpts',
            '-avoid_negative_ts', 'make_zero',
            out
        ]

        print('Running ffmpeg concat (no re-encoding)...')
        print(' '.join(cmd))
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(proc.stdout.decode('utf-8', errors='replace'))
        if proc.returncode != 0:
            print(f'ffmpeg failed with code {proc.returncode}', file=sys.stderr)
            return proc.returncode

    print(f'Looped file written to: {out}')
    return 0


def main():
    parser = argparse.ArgumentParser(description='Loop out6.avi multiple times without re-encoding')
    parser.add_argument('--video', default='output/out6.avi', help='Input video (default: output/out6.avi)')
    parser.add_argument('--count', type=int, default=10, help='Number of repetitions (default: 10)')
    parser.add_argument('--out', default='output/out6_loop10.avi', help='Output path (default: output/out6_loop10.avi)')
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    rc = loop_video(args.video, args.count, args.out)
    sys.exit(rc)


if __name__ == '__main__':
    main()
