"""按实际音频时长拼接逐句录音或 Windows 本地试读，生成字幕及可选的分角色单句文件。"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

sys.dont_write_bytecode = True
from cues_to_srt import convert

RATE = 48000


def timecode(frames):
    minutes, ms = divmod(round(frames * 1000 / RATE), 60000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02}.{ms % 1000:03}"


def read_mapping(path):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    if not rows or rows[0] != "speaker\tvoice":
        raise ValueError("音色表首行应为 speaker 和 voice，用制表符分隔")
    mapping = {}
    for i, row in enumerate(rows[1:], 2):
        if not row.strip():
            continue
        fields = [x.strip() for x in row.split("\t")]
        if len(fields) != 2 or not all(fields) or fields[0] in mapping:
            raise ValueError(f"音色表第 {i} 行有空项、重复角色或列数错误")
        mapping[fields[0]] = fields[1]
    if not mapping:
        raise ValueError("音色表未提供角色")
    return mapping


# 只执行固定脚本。台词、路径和音色名作为普通 JSON 数据传入，不拼到命令里。
SPEECH = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$payload = ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    if ($payload.list) {
        foreach ($item in $synth.GetInstalledVoices()) {
            if ($item.Enabled) {
                [Console]::WriteLine($item.VoiceInfo.Name + [char]9 + $item.VoiceInfo.Culture.Name)
            }
        }
    } else {
        $synth.Rate = [int]$payload.rate
        foreach ($job in $payload.jobs) {
            try {
                $synth.SelectVoice([string]$job.voice)
                $synth.SetOutputToWaveFile([string]$job.path)
                $synth.Speak([string]$job.text)
                $synth.SetOutputToNull()
            } catch {
                throw ('TSV line ' + $job.line + ' - ' + $_.Exception.Message)
            }
        }
    }
} finally {
    $synth.Dispose()
}
"""


def speech(payload):
    if os.name != "nt":
        raise ValueError("列出音色或试读需要 Windows PowerShell 5.1 与 System.Speech。录音模式可单独使用")
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    if not powershell.is_file():
        raise ValueError("未找到 Windows PowerShell 5.1，请改用录音模式")
    proc = subprocess.run(
        [str(powershell), "-NoProfile", "-NonInteractive", "-Command", SPEECH],
        input=json.dumps(payload, ensure_ascii=True).encode("ascii"), capture_output=True,
    )
    if proc.returncode:
        message = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"请检查 Windows 本地语音组件与音色。{message}")
    return proc.stdout.decode("utf-8-sig").splitlines()


def list_voices():
    installed = speech({"list": True})
    if not installed:
        raise ValueError("System.Speech 未找到已启用音色，请改用录音模式或剪映内的可用音色")
    return installed


def synthesize(lines, work, rate):
    available = {row.partition("\t")[0] for row in list_voices()}
    missing = sorted({line[-1] for line in lines} - available)
    if missing:
        raise ValueError("请按 --list-voices 第一列填写完整音色名，未找到 " + "、".join(missing))
    jobs = [
        {"line": i, "text": (spoken or text).replace(r"\n", " "), "voice": voice,
         "path": str(work / f"preview-{i}.wav")}
        for i, text, _, _, spoken, _, voice in lines
    ]
    speech({"list": False, "jobs": jobs, "rate": rate})


def parse_lines(args):
    rows = args.table.read_text(encoding="utf-8-sig").splitlines()
    base = ["subtitle", "audio", "pause_ms"]
    header = rows[0].split("\t") if rows else []
    if header[:3] != base or header[3:] not in ([], ["spoken"], ["speaker"], ["spoken", "speaker"]):
        raise ValueError("前 3 列须为 subtitle、audio、pause_ms，可依次追加 spoken、speaker，使用制表符")
    if args.voice_map and "speaker" not in header:
        raise ValueError("使用音色表时，请在逐句表中填写 speaker 列")
    if args.preview_voice and "speaker" in header:
        raise ValueError("分角色试读请用 --voice-map 指定各角色，避免串音色")
    mapping = read_mapping(args.voice_map) if args.voice_map else {}
    lines = []
    for i, row in enumerate(rows[1:], 2):
        if not row.strip():
            continue
        fields = [v.strip() for v in row.split("\t")]
        if len(fields) != len(header) or not fields[0] or not fields[2].isdecimal():
            raise ValueError(f"第 {i} 行请检查列数、字幕和非负整数停顿毫秒数")
        data = dict(zip(header, fields))
        spoken, speaker = data.get("spoken", ""), data.get("speaker", "")
        if "speaker" in data and not speaker:
            raise ValueError(f"第 {i} 行角色为空")
        if args.voice_map and speaker not in mapping:
            raise ValueError(f"第 {i} 行角色「{speaker}」未指定音色")
        voice = mapping.get(speaker, args.preview_voice)
        if spoken and not voice:
            raise ValueError(f"第 {i} 行 spoken 只用于试读，录音模式须留空")
        if bool(data["audio"]) == bool(voice):
            raise ValueError(f"第 {i} 行录音模式须填 audio，试读模式须留空")
        if int(fields[2]) > 60000:
            raise ValueError(f"第 {i} 行停顿超过 60 秒，长留白请在剪映里设置")
        source = (args.table.parent / fields[1]).resolve(strict=True) if fields[1] else None
        if source and not source.is_file():
            raise ValueError(f"第 {i} 行录音路径不是文件")
        lines.append((i, fields[0], source, int(fields[2]), spoken, speaker, voice))
    if not lines:
        raise ValueError("清单中没有有效台词")
    return lines, "speaker" in header or args.keep_lines


def build(args, work):
    lines, keep = parse_lines(args)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("未在 PATH 中找到 ffmpeg，无法统一录音采样率")
    if args.preview_voice or args.voice_map:
        synthesize(lines, work, args.rate or 0)
    marks = ["start\tend\tsubtitle"]
    manifest = ["start\tend\tsubtitle\tspeaker\tvoice\taudio\tpause_ms"]
    name = "试读" if args.preview_voice or args.voice_map else "旁白"
    result = work / "result"
    result.mkdir()
    if keep:
        (result / "单句").mkdir()
    with wave.open(str(result / (name + ".wav")), "wb") as track:
        track.setparams((1, 2, RATE, 0, "NONE", ""))
        for n, (i, text, source, pause, spoken, speaker, voice) in enumerate(lines, 1):
            relative = f"单句/{n:04d}.wav"
            part = result / relative if keep else work / f"{n}.wav"
            source = source or work / f"preview-{i}.wav"
            command = [ffmpeg, "-nostdin", "-n", "-v", "error", "-protocol_whitelist", "file",
                       "-i", str(source), "-map", "0:a:0", "-ac", "1", "-ar", str(RATE),
                       "-c:a", "pcm_s16le", str(part)]
            try:
                subprocess.run(command, check=True)
                with wave.open(str(part), "rb") as clip:
                    if clip.getparams()[:3] != (1, 2, RATE) or not clip.getnframes():
                        raise ValueError(f"第 {i} 行音频为空或格式异常")
                    start = timecode(track.tell())
                    while chunk := clip.readframes(RATE):
                        track.writeframesraw(chunk)
                    end = timecode(track.tell())
                    marks.append(f"{start}\t{end}\t{text}")
                    if keep:
                        manifest.append("\t".join([start, end, text, speaker, voice or "", relative, str(pause)]))
                    track.writeframesraw(b"\0\0" * (pause * RATE // 1000))
            except (subprocess.CalledProcessError, wave.Error, EOFError) as error:
                raise ValueError(f"第 {i} 行处理失败，请检查录音或本机音色。{error}") from error
        duration = timecode(track.tell())
    table = result / (name + ".tsv")
    table.write_text("\n".join(marks) + "\n", encoding="utf-8")
    (result / (name + ".srt")).write_text(convert(table), encoding="utf-8")
    if keep:
        (result / "单句位置.tsv").write_text("\n".join(manifest) + "\n", encoding="utf-8-sig")
    args.output.mkdir()
    for entry in result.iterdir():
        entry.rename(args.output / entry.name)
    print(f"{name}共 {len(lines)} 段，总长 {duration}，已保存 WAV、TSV 和 SRT 到 {args.output}")
    if keep:
        print("已保留单句音频与单句位置表，分轨时请避免叠播合成轨")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path, nargs="?", help="逐句录音或试读 TSV 清单")
    parser.add_argument("output", type=Path, nargs="?", help="尚不存在的输出目录")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list-voices", action="store_true", help="列出 Windows 本地可用音色名及语言")
    group.add_argument("--preview-voice", help="仅限本机试读，指定已安装的系统音色")
    group.add_argument("--voice-map", type=Path, help="分角色试读音色 TSV，列为 speaker、voice")
    parser.add_argument("--keep-lines", action="store_true", help="保留独立单句和位置表，含 speaker 列时自动启用")
    parser.add_argument("--rate", type=int, help="Windows 试读语速，-10 至 10，默认 0")
    args = parser.parse_args()
    if args.rate is not None and (not (args.preview_voice or args.voice_map) or not -10 <= args.rate <= 10):
        parser.error("--rate 仅适用于试读，取 -10 至 10 的整数")
    try:
        if args.list_voices:
            if args.table or args.output or args.keep_lines:
                parser.error("--list-voices 请单独使用")
            print("\n".join(list_voices()))
            return
        if not args.table or not args.output:
            parser.error("请指定逐句 TSV 清单与新输出目录")
        if args.output.exists():
            sys.exit("输出目录已存在，请换新名称")
        with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
            build(args, Path(work).resolve())
    except (ValueError, OSError) as error:
        sys.exit(f"人声准备失败，{error}")


if __name__ == "__main__":
    main()
