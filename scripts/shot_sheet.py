"""用 FFprobe 和 FFmpeg 生成六格预览，标注相对于视频首帧的实际帧时间。"""
import argparse
import bisect
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from boundary_frames import extract, frame_clock, jpeg, run


def timestamp(seconds):
    total, ms = divmod(round(seconds * 1000), 1000)
    minutes, sec = divmod(total, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours:02}:{minute:02}:{sec:02}.{ms:03}"


def process(source, output):
    if output.suffix.lower() not in {".jpg", ".jpeg"}:
        raise ValueError("输出请使用 .jpg 或 .jpeg 扩展名")
    if output.exists() or output.is_symlink():
        raise ValueError("文件已存在，请换一个新文件名")
    source = source.resolve(strict=True)
    if not source.is_file():
        raise ValueError("请指定本地视频文件")
    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                           "-of", "json", str(source)]))
    streams = info.get("streams", [])
    audio = any(s.get("codec_type") == "audio" for s in streams)
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if not video:
        raise ValueError("未找到可预览的视频轨")
    rotation = next((s["rotation"] for s in video.get("side_data_list", []) if "rotation" in s),
                    video.get("tags", {}).get("rotate", 0))
    width, height = video["width"], video["height"]
    if round(float(rotation)) % 180 == 90:
        width, height = height, width
    w, h = (270, 480) if height > width else (480, 270)
    if min(width, height) / max(width, height) > 0.8:
        w, h = 400, 400

    # 取各等长区间中点正在显示的帧。极短片可重复显示同一帧，保留真实时间。
    clock, _, _ = frame_clock(source)
    ids = [bisect.bisect_right(clock, clock[-1] * (2 * n + 1) / 12) - 1 for n in range(6)]
    frames = extract(source, sorted(set(ids)), width=w, height=h)
    labels = [timestamp(clock[i]) for i in ids]
    duration = info.get("format", {}).get("duration")
    total = timestamp(float(duration)) if duration and duration != "N/A" else timestamp(clock[-1])
    jpeg([frames[i] for i in ids], output, columns=3, labels=labels, width=w, height=h)
    print(f"时长 {total}  画面 {timestamp(clock[-1])}  尺寸 {width}×{height}  音轨 {'有' if audio else '无'}")
    print("源帧时间", *labels)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="源视频路径")
    parser.add_argument("output", type=Path, help="新建的六格预览图路径 (.jpg)")
    args = parser.parse_args()
    try:
        process(args.source, args.output)
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, OverflowError) as error:
        sys.exit(f"生成预览失败，{error}")
