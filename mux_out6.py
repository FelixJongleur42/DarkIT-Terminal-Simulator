"""
Simple script to mux the generated ambient WAV into `output/out6.avi`.

Defaults:
 - video: `output/out6.avi`
 - audio: `output/matrix_ambient.wav`
 - output: `output/out6_with_matrix_ambient.avi`

This script will not modify the original files. It uses `ffmpeg` and
copies the video stream while encoding audio as PCM so the resulting AVI
contains the new audio track.
"""
import argparse
import os
import shutil
import subprocess
import sys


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


def mux(video, audio, out):
    if not os.path.exists(video):
        print(f'ERROR: video not found: {video}', file=sys.stderr)
        return 2
    if not os.path.exists(audio):
        print(f'ERROR: audio not found: {audio}', file=sys.stderr)
        return 2

    if not find_executable('ffmpeg'):
        print('ERROR: ffmpeg not found in PATH', file=sys.stderr)
        return 3

    out = make_unique_path(out)

    cmd = [
        'ffmpeg', '-y',
        '-i', video,
        '-i', audio,
        '-map', '0:v:0',
        '-map', '1:a:0',
        '-c:v', 'copy',
        '-c:a', 'pcm_s16le',
        '-shortest',
        out
    ]

    print('Running ffmpeg to mux audio into video...')
    print(' '.join(cmd))
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(proc.stdout.decode('utf-8', errors='replace'))
    if proc.returncode != 0:
        print(f'ffmpeg failed with code {proc.returncode}', file=sys.stderr)
        return proc.returncode

    print(f'Muxed output written to: {out}')
    return 0


def main():
    parser = argparse.ArgumentParser(description='Mux matrix ambient WAV into out6.avi')
    parser.add_argument('--video', default='output/out6.avi', help='Path to input video (default: output/out6.avi)')
    parser.add_argument('--audio', default='output/matrix_ambient.wav', help='Path to input audio WAV (default: output/matrix_ambient.wav)')
    parser.add_argument('--out', default='output/out6_with_matrix_ambient.avi', help='Path to write muxed output')
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    rc = mux(args.video, args.audio, args.out)
    sys.exit(rc)


if __name__ == '__main__':
    main()
