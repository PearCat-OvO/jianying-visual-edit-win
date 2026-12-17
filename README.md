# 剪映可视化剪辑 · Windows

在 Codex 里说明剪辑需求，由具备电脑操作能力的桌面客户端在 Windows 剪映专业版中制作可编辑草稿。支持按定稿和分镜整理剧情、筛选拍次、检查镜头首尾帧、安排配音与字幕，并按对白和情绪变化调整剪映曲库音乐。默认保留本地草稿，只有明确要求时才导出。

**[下载 Windows 版 V2.0 安装包](https://github.com/PearCat-OvO/jianying-visual-edit-win/raw/refs/heads/main/jianying-visual-edit-win-v2.0.zip)**　·　[查看剪辑流程](SKILL.md)　·　[macOS 版](https://github.com/PearCat-OvO/jianying-visual-edit)

## 安装

1. 下载上方 Windows 版压缩包，右键选择“全部解压”。包内含中文安装说明和 `jianying-visual-edit-win` 文件夹。
2. 在文件资源管理器地址栏输入 `%USERPROFILE%`，进入 `.agents\skills`。若目录不存在，依次新建这两个文件夹。
3. 将整个 `jianying-visual-edit-win` 文件夹复制进去。确认 `SKILL.md` 位于 `%USERPROFILE%\.agents\skills\jianying-visual-edit-win\SKILL.md`。若从 GitHub 的 “Code → Download ZIP” 下载源码，请把解压出的 `jianying-visual-edit-win-main` 改名为 `jianying-visual-edit-win`，只安装一份。
4. 在 Codex 中新开对话，输入 `$jianying-visual-edit-win`。若未识别，检查目录层级并重启客户端。

## 先检查是否能操作剪映

打开 Windows 版剪映专业版，让它在当前桌面保持可见。在支持电脑操作的客户端中，确认应用权限允许操作剪映。只有文件读取或网页操作能力的会话可以先分析素材、准备字幕和剪点方案。

> $jianying-visual-edit-win 请检查能否看到剪映专业版，告诉我现在是首页还是草稿编辑器。检查可用的素材分析、字幕和试读工具，不新建、不改草稿、不导出。

## 剪辑示例

将路径换成自己的素材位置。剧本、分镜和录音可以一并提供。

> $jianying-visual-edit-win 请剪 D:\短剧素材\第一集。先判断题材，有定稿就按定稿走。检查动作、视线、道具和首尾帧，跳过重复与穿帮片段，保留原文件。只用剪映曲库，配乐沉静、有起伏，对白处收轻。添加可编辑字幕，完成后保留本地草稿，不导出。

已有草稿也可以只调整一个部分。

> $jianying-visual-edit-win 只调整当前正片的配乐，保留画面、原声、字幕和总时长。用剪映曲库的纯音乐，在重要对白前压低音量，结尾保留环境声。完成后停在片头，不导出。

## 工具与验证范围

- 通过剪映界面完成基础剪辑、库内选曲和导入已有字幕，无需额外安装分析工具。
- 批量转换字幕使用 Windows 版 Python 3.10 或更新版本。预览、取帧、音频分析与录音合成另需 FFmpeg 和 FFprobe，建议使用同一套 6 或更新版本。详见[本地工具与环境检查](references/local-media.md)。
- 可选的系统试读使用 Windows PowerShell 5.1、System.Speech 和已启用的本机音色。剪映曲库、朗读和授权范围以实际账号及曲目说明为准。
- 此版本的素材、逐帧对照、字幕、录音拼接和音乐分析工具已在 macOS 上用本地媒体验证。Windows 原生剪映界面和系统语音仍需真机验证。

部分剪辑思路参考了 [ClipSkills 中文说明](https://github.com/appergb/ClipSkills/blob/main/README.zh-CN.md)。本仓库不含剪映客户端、用户素材、音乐或工程文件。
