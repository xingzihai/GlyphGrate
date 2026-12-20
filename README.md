# GlyphGrate · 叠字光栅

一张 A4 白纸，一张 A4 透明片。固定白纸，转动、翻面或上移透明片，**同一个方框**里依次出现「春、夏、秋、冬」。

Two printed sheets reveal four glyphs in the same window. [English quick start](docs/english.md) · [打印与原理](docs/printing.md) · [MIT](LICENSE)

![深底版实测点阵示意。左边是底纸和透明片局部，右边是四种姿态的增强预览。](docs/overview.png)

图中左侧是两张打印稿的局部。右侧按叠印后的单元黑量增强对比并着色，实际打印只用黑墨。

## 先玩起来

**在屏幕上试**　下载 [离线演示](https://github.com/xingzihai/GlyphGrate/raw/refs/heads/main/examples/seasons/preview.html) 后用浏览器打开。也可以[下载整个项目](https://github.com/xingzihai/GlyphGrate/archive/refs/heads/main.zip)，解压后打开 `examples/seasons/preview.html`。试试拖动上移滑杆。把它停在一半，看看底纹还在不在，字去了哪里。

**在纸上试**　从下表选一行，只需打印两页。A 用白纸，B 用与打印机兼容的透明片。两张都选 A4、单面、实际大小 100%，关闭缩放与镜像。

| 样张 | 底纸 | 透明片 | 特点 |
|---|---|---|---|
| 深底 · A66649-D | [下载 A](examples/seasons/A-v4-dense.pdf) | [下载 B](examples/seasons/B-v4-dense.pdf) | 反差较高，建议第一次用这套 |
| 棋盘格 · A66649-C | [下载 A](examples/seasons/A-v4-check.pdf) | [下载 B](examples/seasons/B-v4-check.pdf) | 对齐后背景黑白 1∶1 逐格交替，字更淡 |

| 档位 | 从正放开始，移动透明片 | 显字 |
|---|---|---|
| 01 | 印面朝上，两个圆环套住 01 十字 | 春 |
| 02 | 在桌面上转 180°，圆环对准 02 | 夏 |
| 03 | 像翻书一样左右翻面，印面贴纸，圆环对准 03 | 秋 |
| 04 | 回到 01，笔直上移，改用两个方框对准 04 | 冬 |

微调到四边条纹中段同时变黑。建议从正上方看，边缘对不齐时先检查两张的横、竖标尺是否都是 100 mm。

## 换成自己的四个字

需要 Python 3.10 或更新版本。在项目根目录运行以下命令。

```sh
python -m pip install .
python -m glyphgrate
python -m glyphgrate 山水风月 --edition check
python -m glyphgrate ABCD --edition dense
```

默认「春夏秋冬」使用内置点阵。其他内容支持四个不同的常用汉字、英文字母或数字。程序会寻找本机字库，也可指定 `GLYPHGRATE_FONT` 指向 TTF、OTF 或 TTC 文件。字体集可通过 `GLYPHGRATE_FONT_INDEX` 指定从 0 开始的字面编号。

在 Debian 或 Ubuntu 上可安装 `fonts-noto-cjk` 和 `fonts-droid-fallback`。若没有中文标签字体，打印说明自动使用英文。可通过 `GLYPHGRATE_LABEL_FONT` 指定支持中文的 TrueType 字体。

每次生成都会在 `output/` 新建配对目录。即使输入相同，点阵也会重新随机生成，请始终使用同一批次、同一版本的 A 和 B。可以把下面的示例路径换成新目录，核验时同时换成对应四个字。

```sh
python -m glyphgrate.preview examples/seasons -o output-preview.html
python -m glyphgrate.verify examples/seasons 春夏秋冬
python -m unittest -v
```

离线演示包含两层点阵，持有它的人能查看全部四个字。测试覆盖所有 16 种笔画组合、固定读窗、过渡消隐及平移误差。安装 Poppler 的 `pdftoppm` 后还会逐点核对示例的 300 和 600 dpi 栅格化结果。

## 它如何工作

同一个 162.56 mm 方框包含 192 × 192 个小格。四个字的笔画分散在每个逻辑单元的不同位置。移动透明片会改变哪些黑格互相遮盖，单元的平均明暗随之变化。

从 01 竖直滑向 04 时，棋盘格在行程中点、深底在 25% 至 75% 的行程内具有全窗一致的单元黑量。这个结论假设两层等比例、无横偏、无转角。斜滑或转动途中仍可能有残影。样张通过了数字仿真，尚未实物试印。详见[容错数据与打印补偿](docs/printing.md)。

适合做光学小实验、卡片和解谜道具。拿到两张的人可以逐个看完所有字，请勿用于存储敏感信息。

## 许可

代码采用 [MIT 许可证](LICENSE)。示例 PDF 中的字体子集见[字体与第三方说明](docs/THIRD_PARTY.md)。
