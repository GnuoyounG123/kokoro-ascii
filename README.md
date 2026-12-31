# 第二只杯子 · KOKORO

> 每天下午四点，07 都要数一遍屋里有几个人。<br>
> 每次它把杯数改成一，博士都会在下一秒改回二。

一部在 Windows 终端里演出的中文字符短片。金色是博士留下的记录，青色是 07 今天写下的字。

[下载最终版 MP4](./The-Second-Cup.mp4?raw=true) · [阅读带时间码的剧本（含剧透）](./docs/script.txt)

**04:42.80**　·　1920 × 1080　·　20 fps　·　八章

![两只杯子放在桌上，博士叫 07 来喝茶。](docs/preview.png)

## 在终端观看

使用 Windows Terminal 和 Python 3.10 或更高版本。播放器只用 Python 标准库，音轨和频谱数据已经放在仓库里。

1. 下载并解压整个仓库，或使用 Git 克隆到本地。
2. 在项目目录打开 Windows Terminal，运行 `.\play.cmd`。
3. 按空格播放。推荐使用至少 110 列、34 行的窗口。按 `Alt + Enter` 可切换全屏。

| 按键 | 功能 |
| --- | --- |
| 空格 | 播放或暂停 |
| ← / → | 后退或前进 5 秒 |
| 1–8 | 跳到对应章节 |
| R | 从头重看 |
| Q / Esc | 退出 |

窗口小于 64 列或 23 行时，播放会暂停，放大后自动恢复。无法使用启动脚本时，可在项目目录直接运行 `python player.py`。

## 制作与检查

`film.py` 保存八章剧本、打字节奏和舞台布局。独立的 `motion.py` 在空白字符格绘制钟面、水纹和两条回信波形。`player.py` 读取 `tea.wav` 的实时播放位置，让文字跟随音轨。`env.json` 提供每秒 20 帧的频谱数据。

运行 `python check.py` 可逐帧比对原剧本与最终版，并抽查不同窗口尺寸下的字符边界。

重新渲染需要 Windows 的 Consolas 和微软雅黑字体、Pillow、NumPy，以及已加入 PATH 的 FFmpeg。以下命令在项目目录执行。

```powershell
python -m pip install Pillow numpy
python render.py
python render.py render
```

预览图和重新生成的成片写入 `build/`，仓库根目录的最终版保持原样。

## 音乐与灵感

音乐为トラボルタP feat. 鏡音リン《ココロ》。终端演出形式受 [world.execute-me-ascii](https://github.com/yym8224961/world.execute-me-ascii) 启发。

本仓库用于私人存档。音乐权利归原权利人所有。
