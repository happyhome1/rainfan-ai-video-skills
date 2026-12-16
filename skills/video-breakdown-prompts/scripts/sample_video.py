#!/usr/bin/env python3
"""Sample actual decoded frames for inspection. Extraction is not visual review."""
import argparse
from bisect import bisect_left
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def run(args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True, timeout=60)

def timeline_from_frames(frames):
    result = []
    for index, frame in enumerate(frames):
        raw = frame.get("best_effort_timestamp_time")
        try:
            pts = float(raw)
        except (TypeError, ValueError):
            raise ValueError("Missing frame PTS; average FPS is not a substitute.") from None
        if not math.isfinite(pts) or (result and pts <= result[-1]["pts"]):
            raise ValueError("Frame PTS must be finite and strictly increasing.")
        duration = frame.get("duration_time", frame.get("pkt_duration_time"))
        try:
            duration = float(duration)
            if not math.isfinite(duration) or duration <= 0:
                duration = None
        except (TypeError, ValueError):
            duration = None
        result.append({"decoder_index": index, "pts": pts, "pts_text": str(raw), "duration": duration})
    if not result:
        raise ValueError("No decoded video frames.")
    origin = Decimal(result[0]["pts_text"])
    for row in result:
        row["time"] = float(Decimal(row["pts_text"]) - origin)
    return result

def choose_frames(timeline, start, end, fps=6.0, all_frames=False, max_frames=96):
    if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
        raise ValueError("Require finite 0 <= start < end.")
    if not math.isfinite(fps) or fps <= 0 or max_frames < 1:
        raise ValueError("FPS and max-frames must be positive.")
    eligible = [row for row in timeline if start <= row["time"] < end]
    if not eligible:
        raise ValueError("No source frame starts inside the requested interval.")
    if all_frames:
        selected = eligible
    else:
        count = math.ceil((end - start) * fps)
        if count > 100000:
            raise ValueError("Sampling interval is too large; split it into batches.")
        times = [row["time"] for row in eligible]
        picked = {0, len(eligible) - 1}
        for k in range(count):
            requested = start + k / fps
            right = bisect_left(times, requested)
            candidates = [i for i in (right - 1, right) if 0 <= i < len(times)]
            picked.add(min(candidates, key=lambda i: (abs(times[i] - requested), i)))
        selected = [eligible[i] for i in sorted(picked)]
    if len(selected) > max_frames:
        raise ValueError(f"Selected {len(selected)} frames exceeds limit {max_frames}; shorten the interval. No frames were discarded.")
    return selected

def extract(video, output, start=0.0, end=None, fps=6.0, all_frames=False,
            max_frames=96, sheets=False):
    ffprobe, ffmpeg = shutil.which("ffprobe"), shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        raise ValueError("FFprobe and FFmpeg must already be available.")
    video, output = video.resolve(), output.resolve()
    if not video.is_file():
        raise ValueError("Input must be an existing local video.")
    if output.exists():
        raise ValueError("Output directory exists; choose a new directory.")
    if output == video or video in output.parents:
        raise ValueError("Output must not replace the source.")
    source_hash = file_hash(video)
    metadata = json.loads(run([
        ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)
    ]).stdout)
    videos = [s for s in metadata.get("streams", [])
              if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")]
    if not videos:
        raise ValueError("No primary video stream.")
    decoded = json.loads(run([
        ffprobe, "-v", "error", "-select_streams", "V:0", "-show_frames",
        "-show_entries", "frame=best_effort_timestamp_time,duration_time,pkt_duration_time",
        "-of", "json", str(video)
    ]).stdout).get("frames", [])
    timeline = timeline_from_frames(decoded)
    last = timeline[-1]
    visual_end = last["time"] + last["duration"] if last["duration"] is not None else None
    available_end = visual_end if visual_end is not None else math.nextafter(last["time"], math.inf)
    if end is None:
        end = available_end
    if not math.isfinite(end) or end > available_end + 0.000001:
        raise ValueError(f"Requested end exceeds decoded video range ({available_end:.6f}s).")
    selected = choose_frames(timeline, start, end, fps, all_frames, max_frames)
    frames_dir = output / "frames"
    frames_dir.mkdir(parents=True)
    expression = "+".join(f"eq(n\\,{row['decoder_index']})" for row in selected)
    run([
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", str(video), "-map", "0:V:0", "-vf", "select=" + expression,
        "-fps_mode", "vfr", "-frames:v", str(len(selected)), "-q:v", "2",
        str(frames_dir / "frame_%04d.jpg")
    ])
    images = sorted(frames_dir.glob("frame_*.jpg"))
    if len(images) != len(selected):
        raise ValueError("Extracted image count differs from selected frame count.")
    evidence = []
    for index, (row, path) in enumerate(zip(selected, images), 1):
        evidence.append({
            "id": f"F{index:04}", "decoder_index": row["decoder_index"],
            "source_pts": row["pts"], "source_pts_text": row["pts_text"], "time_seconds": row["time"],
            "path": path.relative_to(output).as_posix(), "sha256": file_hash(path),
            "visual_reviewed": False
        })
    contact_sheets = []
    if sheets:
        run([
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
            "-framerate", "1", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.jpg"),
            "-vf", "scale=320:-2,tile=4x6", "-fps_mode", "vfr", "-q:v", "3",
            str(output / "sheet_%03d.jpg")
        ])
        pages = sorted(output.glob("sheet_*.jpg"))
        if len(pages) != math.ceil(len(evidence) / 24):
            raise ValueError("Unexpected contact-sheet count; inspect the raw frame index.")
        for page, path in enumerate(pages):
            contact_sheets.append({
                "path": path.name, "frame_ids": [r["id"] for r in evidence[page * 24:(page + 1) * 24]],
                "columns": 4, "rows": 6, "visual_reviewed": False
            })
    if file_hash(video) != source_hash:
        raise ValueError("Source changed during extraction; do not use this batch.")
    manifest = {
        "source": {"path": str(video), "sha256": source_hash,
                   "container_duration": metadata.get("format", {}).get("duration"),
                   "video_stream": videos[0], "audio_track_count": sum(
                       s.get("codec_type") == "audio" for s in metadata.get("streams", []))},
        "time_origin_pts": timeline[0]["pts"], "last_frame_time": last["time"],
        "visual_end_seconds": visual_end, "requested_range": [start, end],
        "sampling": {"fps": None if all_frames else fps, "all_frames": all_frames,
                     "max_frames": max_frames, "boundary_frames_included": True},
        "frames": evidence, "contact_sheets": contact_sheets,
        "visual_reviewed": False, "audio_reviewed": False,
        "notes": "Frame times are source PTS normalized to the first video frame. Sampling and sheets do not prove review."
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Inspection index", "", "Extraction only; record actual review separately.", "",
             "| ID | Source seconds | Decoder frame | Sheet | Row | Column | Image |",
             "|---|---:|---:|---|---:|---:|---|"]
    for index, row in enumerate(evidence):
        page = f"sheet_{index // 24 + 1:03}.jpg" if sheets else "-"
        lines.append(f"| {row['id']} | {row['time_seconds']:.6f} | {row['decoder_index']} | {page} | {(index % 24) // 4 + 1} | {index % 4 + 1} | {row['path']} |")
    (output / "inspection-index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return manifest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--fps", type=float, default=6.0)
    parser.add_argument("--all-frames", action="store_true")
    parser.add_argument("--max-frames", type=int, default=96)
    parser.add_argument("--sheets", action="store_true")
    args = parser.parse_args()
    try:
        result = extract(args.video, args.out, args.start, args.end, args.fps,
                         args.all_frames, args.max_frames, args.sheets)
    except (ValueError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print(f"Sampling failed: {exc if isinstance(exc, ValueError) else type(exc).__name__}", file=sys.stderr)
        return 1
    print(f"Extracted {len(result['frames'])} real frames and {len(result['contact_sheets'])} sheets; visual/audio review remains false.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
