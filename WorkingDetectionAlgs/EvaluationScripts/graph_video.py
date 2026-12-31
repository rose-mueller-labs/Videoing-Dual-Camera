'''
Acclimation graphs for one video at a time, from the high-pass tracker's CSV.

USAGE
  python graph_video.py CO1d78.mov
  python graph_video.py CO1d78.mov CO2d78.mov CO3d78.mov   # batch
  python graph_video.py --all                              # every CSV in the results folder
  python graph_video.py CO1d78.mov --offset 90             # recording started 90 s after aspiration
  python graph_video.py CO1d78.mov --fps 240               # override the fps in the video file

Per video it saves
  {video}_acclimation.png : fly count, % of flies moving, median speed, ID timeline
  {video}_acclimation.csv : the binned numbers behind the first three panels
'''

import argparse
import csv
import os

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

BASE = "/Volumes/Crucial X9/Cameras-Calit2IRT/BlueVideo_Detection" # update the base path
SUFFIX = "_fft_velocity_hungarian_pathing.csv" # suffix should be same from the original FFT tracking script.


def load_tracks(csv_path):
    """Returns (frames, {id: {frame: (x, y)}})"""
    frames, tracks = [], {}
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        id_cols = [c for c in reader.fieldnames if c.startswith('ID_')]
        for row in reader:
            fr = int(row['frame'])
            frames.append(fr)
            for col in id_cols:
                cell = (row[col] or '').strip()
                if cell:
                    x, y = cell.strip('()').split('!')
                    tracks.setdefault(col, {})[fr] = (float(x), float(y))
    return frames, tracks


def get_fps(video_path):
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    return fps if fps > 0 else None


def speed_samples(tracks, fps, step_sec):
    """
    (time_sec, speed_px_per_sec) measured over a fixed TIME step, so different fps are comparable.
    A sample needs the same ID at both ends of the step.
    """
    step = max(1, round(step_sec * fps))
    times, speeds = [], []
    for pos in tracks.values():
        for fr in range(min(pos), max(pos) + 1, step):
            end = fr + step
            if fr in pos and end in pos:
                dist = np.hypot(pos[end][0] - pos[fr][0], pos[end][1] - pos[fr][1])
                times.append(end / fps)
                speeds.append(dist / (step / fps))
    return np.array(times), np.array(speeds)


def process(name, args):
    csv_path = os.path.join(args.results, name + SUFFIX)
    if not os.path.exists(csv_path):
        print(f"[MISSING] {csv_path}")
        return

    fps = args.fps or get_fps(os.path.join(args.videos, name))
    if not fps:
        print(f"[NO FPS] can't read fps for {name}, pass --fps")
        return

    frames, tracks = load_tracks(csv_path)
    if not frames:
        print(f"[EMPTY] {csv_path}")
        return

    duration = (max(frames) + 1) / fps
    bin_sec = args.bin or max(1.0, round(duration / 120))

    counts = {fr: 0 for fr in frames}
    for pos in tracks.values():
        for fr in pos:
            counts[fr] += 1

    frame_bins = (np.array(frames) / fps // bin_sec).astype(int)
    count_vals = np.array([counts[fr] for fr in frames])
    t_speed, speeds = speed_samples(tracks, fps, args.step)
    speed_bins = (t_speed // bin_sec).astype(int)

    rows = []
    for b in np.unique(frame_bins):
        s = speeds[speed_bins == b]
        rows.append({
            'time_sec': args.offset + b * bin_sec,
            'avg_flies_detected': round(float(count_vals[frame_bins == b].mean()), 2),
            'percent_moving': round(float((s > args.moving).mean() * 100), 2) if len(s) else np.nan,
            'median_speed_px_s': round(float(np.median(s)), 2) if len(s) else np.nan,
        })

    os.makedirs(args.out, exist_ok=True)
    stem = os.path.join(args.out, f"{name}_acclimation")
    with open(stem + '.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    x = [(r['time_sec'] + min(bin_sec / 2, duration / 2)) / 60 for r in rows]
    fig, axes = plt.subplots(4, 1, figsize=(12, 12), sharex=True,
                             gridspec_kw={'height_ratios': [1, 1, 1, 1.6]})
    panels = [('avg_flies_detected', 'Flies detected'),
              ('percent_moving', '% of flies moving'),
              ('median_speed_px_s', 'Median speed (px/s)')]
    for ax, (key, label) in zip(axes, panels):
        ax.plot(x, [r[key] for r in rows], marker='.')
        ax.set_ylabel(label)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.3)

    ordered = sorted(tracks.values(), key=min)
    for i, pos in enumerate(ordered):
        present = np.array(sorted(pos))
        # split into unbroken runs so gaps show as gaps
        for run in np.split(present, np.where(np.diff(present) > 1)[0] + 1):
            start = args.offset + run[0] / fps
            end = args.offset + (run[-1] + 1) / fps
            axes[3].hlines(i, start / 60, end / 60, linewidth=1.5)
    axes[3].set_ylabel('ID (by first appearance)')
    axes[3].set_xlabel('Minutes since aspiration' if args.offset else 'Minutes into video')

    axes[0].set_title(f"{name}  |  {fps:.2f} fps  |  {bin_sec:g} s bins  |  moving = > {args.moving:g} px/s  |  {len(tracks)} IDs")
    fig.tight_layout()
    fig.savefig(stem + '.png', dpi=150)
    plt.close(fig)
    print(f"Saved {stem}.png and .csv ({duration:.1f} s of video)")


def main():
    p = argparse.ArgumentParser(description="Acclimation graphs, one set per video")
    p.add_argument('names', nargs='*', help="video file names, e.g. CO1d78.mov")
    p.add_argument('--all', action='store_true', help="every tracker CSV in --results")
    p.add_argument('--videos', default=f"{BASE}/TestingSet", help="folder with the videos")
    p.add_argument('--results', default=f"{BASE}/TestingOutput", help="folder with tracker CSVs")
    p.add_argument('--out', default=f"{BASE}/TestingEval", help="where graphs go")
    p.add_argument('--fps', type=float, help="override the video's fps")
    p.add_argument('--bin', type=float, help="bin width in seconds (default: automatic)")
    p.add_argument('--step', type=float, default=0.25, help="time step for speed, seconds")
    p.add_argument('--moving', type=float, default=20, help="speed above this counts as moving, px/s")
    p.add_argument('--offset', type=float, default=0, help="seconds between aspiration and video start")
    args = p.parse_args()

    names = [os.path.basename(n) for n in args.names]
    if args.all:
        names = sorted(f[:-len(SUFFIX)] for f in os.listdir(args.results)
                       if f.endswith(SUFFIX) and not f.startswith('.'))
    if not names:
        p.error("give at least one video name, or --all")

    for name in names:
        process(name, args)


if __name__ == '__main__':
    main()