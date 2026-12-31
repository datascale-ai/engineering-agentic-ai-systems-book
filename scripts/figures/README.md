# 第14—17章与第33—35章的中文 SVG 图源

本目录保存第14—17章和第33—35章部分中文图件的生成脚本与绘制记录。
场景插画配合各章的案例，用工作桌、档案柜、政策书、修理台、办公室和研究旅程呈现章节主题。

在仓库根目录运行：

```bash
python3 scripts/figures/build_d_figures.py
python3 scripts/figures/build_d_illustrations.py
```

两份脚本只依赖 Python 标准库，分别生成 12 张机制图和 7 张场景插画。第14章的两张机制图、图33.2、图33.4、图34.5 和图34.6 等直接维护正文引用的 SVG 源文件。
`d_figure_manifest.json` 记录脚本生成的机制图的节点与连线，`d_illustration_manifest.json` 记录插画主题、图中文字、分组、路径和来源。

生成文件位于 `docs/images/chNN/`，正文通过相对路径引用。重新生成前请在临时工作副本中核对输出。脚本会覆盖同名文件，部分图在生成后还经过出版排版调整。

登记表保留绘图时的编号与位置。最新图号、图题和章节位置以[图表目录](../../docs/zh/figures_tables.md)为准。`figure_register.csv` 和 `table_register.csv` 记录编号、名称、许可、源路径及正文位置。`figure_labels_zh.csv` 为图中文字提供独立编号，英文配图在书稿目录中单独维护。

插画由原生路径、形状、可编辑文字与分组构成，无嵌入位图或外部素材，沿用仓库的 MIT 许可。
中文字体依次使用 Noto Sans CJK SC、苹方、微软雅黑和系统无衬线字体；出版导出时应统一字体并核对换字后的排版。

本地预览可用 `rsvg-convert -o preview.png 图文件.svg`，整站检查使用 `uv run --frozen mkdocs build --clean --strict`。
