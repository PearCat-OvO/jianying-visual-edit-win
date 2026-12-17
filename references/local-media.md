# 本地素材与字幕工具

以下示例在 Windows 原生 PowerShell 中，从当前这份 SKILL.md 所在目录运行。用真实路径替换示例，不假定存在 D 盘。音视频仅作本地分析、准备，实际剪辑通过剪映界面完成。将分析和上轨素材分别放在项目的独立目录。输出使用新名称，提前准备好父目录。

## 按需检查环境

| 工作 | 需要什么 |
|---|---|
| 操作剪映界面、库内选曲、直接导入录音和已有字幕 | 能操作目标应用的 Windows 桌面会话、可见的剪映专业版。无需先安装下面的辅助工具 |
| 字幕转换、逐句核对、按字幕或已知 BPM 规划避让 | 以下辅助工具使用 Windows 版 Python 3.10 或更新版，无需第三方 Python 库 |
| 素材参数、六格预览、逐帧与接缝图、静音和黑场检测、录音转换、本地音乐起音分析 | 按功能调用 PATH 内的 ffprobe.exe、ffmpeg.exe，建议同一套 FFmpeg 6 或更新版，取帧需要支持 `-fps_mode` |
| 可选的本机试读 | 另需 Windows PowerShell 5.1、System.Speech 和已启用的匹配语言音色。以本机列出的名称为准 |

```powershell
py -3 -X utf8 -c "import sys; print(sys.platform, sys.version, sys.executable)"
Get-Command -Name ffmpeg.exe,ffprobe.exe -CommandType Application
ffmpeg.exe -hide_banner -version
ffprobe.exe -hide_banner -version
```

`py` 不可用时，将各示例的 `py -3` 换成已核实的 `python` 或 `& '实际路径\python.exe'`，保留 `-X utf8`。正常 Windows 解释器会显示 win32。若会话在 WSL 内，先区分 Windows 程序和子系统路径，Windows 文件对话框需要盘符路径。缺工具可在剪映中预览、逐帧和手工校验，照常完成可做的部分。

含空格、方括号及中文的路径以单引号包住，路径内的单引号写两次。带 `#` 的帧号作命令参数时也加引号，例如 `--start '#11' --stop '#35'`。表格用 UTF-8 或带 BOM 的 UTF-8，列之间用制表符，支持 Windows 换行。不要把 PowerShell 5.1 默认重定向生成的 UTF-16 文件直接当作 UTF-8 表格。

## 看清镜头再剪

```powershell
py -3 -X utf8 .\scripts\shot_sheet.py 'D:\项目\素材\窗边.mov' 'D:\项目\预览\窗边.jpg'
```

输出时长、按旋转信息校正后的画面尺寸、是否有音轨以及一张六格预览图。用看图工具打开索引图，时间从源视频第一帧算起，极短片可能重复显示同一帧。选定片段后回剪映核对动作起止和速度。长镜头中很短的动作可能落在采样间隔里。有音轨也可能是静音。若工具不可用，直接在剪映素材区拖动预览。可对导出成片做相同抽查。

## 用已对齐的字幕制作 SRT

用 Python 处理 UTF-8 TSV。每条占一行，列之间用实际制表符。时间为 `时:分:秒.毫秒`，字幕内用字面量 `\n` 断行。可以增加分镜列，空字幕行跳过，时间必须递增且不重叠。以下是教学示例，实际用最终人声的时间码。

```tsv
start	end	subtitle	shot
00:00:00.250	00:00:02.150	玻璃上还有雨滴。	窗边水滴
00:00:02.400	00:00:04.700	阳光已经照进来了。	拉开窗帘
```

```powershell
py -3 -X utf8 .\scripts\cues_to_srt.py 'D:\项目\分镜.tsv' 'D:\项目\字幕-v01.srt'
```

遇到已有 SRT，先核对其起点、编码和内容，正确时直接导入。没有可靠时间码时先按人声定位，避免把按字数估算的字幕当作已同步。

## 分句录音或本地试读

适用于每句已有单独录音的情况，或用户希望先听试读、估算时长。若用户要保留每句的独立可编辑音频，直接将各句导入剪映分段排布。已有整条配音时在剪映中对齐字幕。

按下表固定列顺序准备文件，音频路径相对于清单所在目录，也可用绝对路径。`pause_ms` 为该段结束后额外留白的毫秒数，原录音自带的静音仍会保留。末行通常填 0。

```tsv
subtitle	audio	pause_ms
玻璃上还有雨滴。	录音\第一句.wav	250
阳光已经照进来了。	录音\第二句.m4a	0
```

```powershell
py -3 -X utf8 .\scripts\voice_track.py 'D:\项目\录音.tsv' 'D:\项目\旁白-v01'
```

输出目录应为新名字，父目录须已存在。通过 FFmpeg 将每句第一条音频流转为 48 kHz 单声道 WAV 并拼接，按实际采样数输出同名 TSV 和 SRT。每句时间覆盖该文件的全部音频，含首尾静音。导入后检查首音和停顿，必要时微调字幕边界。

需要本地试读时，先用 `--list-voices` 查看桌面语音引擎实际返回的完整音色名和语言，示例中音色名须换成第一列的真实值。若无适合的中文音色，优先使用已有录音或获准使用的剪映朗读。保留三列，把每行中间的 audio 留空，即用两个相邻的制表符分隔字幕和停顿。只传朗读正文。

```powershell
py -3 -X utf8 .\scripts\voice_track.py --list-voices
py -3 -X utf8 .\scripts\voice_track.py 'D:\项目\试读.tsv' 'D:\项目\试读-v01' --preview-voice '本机音色全名'
```

可追加第四列 `spoken` 单独控制本机试读的读法。留空时读原字幕，四列格式下空值也保留末尾制表符。每句的停顿由 pause_ms 控制，`--rate` 取 −10 至 10 的整数，默认 0，负值放慢、正值加快，中文实际语速以生成时长为准。对照两次结果需使用不同的新目录。

```tsv
subtitle	audio	pause_ms	spoken
今天是12月17日		450	今天是十二月十七日
```

```powershell
py -3 -X utf8 .\scripts\voice_track.py 'D:\项目\试读.tsv' 'D:\项目\试读-v02' --preview-voice '本机音色全名' --rate -1
```

系统合成音用于本地试读。正式成片用用户指定或具备相应用途授权的音源。更换配音后按新时长重对字幕和切点，试读文件与正式音轨分开。

## 多角色试读与逐句编辑

在逐句表末尾追加 `speaker`。不需要改读音时可以省去整列 `spoken`。本例用两个本机音色示范角色分配，按实际角色和已安装音色填写。

```tsv
subtitle	audio	pause_ms	spoken	speaker
还有3分钟。		350	还有三分钟。	小满
等我。		100		小雨
等你。		0		小满
```

另外准备音色表。每个角色只填一次，缺少音色或角色时先补齐再试读。

```tsv
speaker	voice
小满	本机音色全名一
小雨	本机音色全名二
```

```powershell
py -3 -X utf8 .\scripts\voice_track.py 'D:\项目\对话.tsv' 'D:\项目\多人试读-v01' --voice-map 'D:\项目\角色.tsv' --rate -1
```

使用分角色录音时，在逐句表中填好 audio，留空或省去 spoken，保留 speaker，运行录音模式，省去音色表与语速参数。填了 speaker 就会附带 `单句/` 和 `单句位置.tsv`，三列或四列的单人模式可加 `--keep-lines` 保留单句。合成轨供顺序核对。需要分轨时按位置表导入单句，合成轨与单句选用其中一套。位置从第 0 秒算起，移到片中须加上对白起点。抢话或跨场重叠按[声音设计](sound-design.md)在剪映分轨放置，重新对齐字幕与口型。
