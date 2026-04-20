# Markdown 批量转换工具（PDF / Word）

一个基于 **PyQt5** 的桌面工具，支持将 Markdown 文件批量转换为 **PDF** 和 **Word（.docx）**。  
你可以自由勾选转换格式（可同时勾选），一次点击即可完成多文件、多格式输出。

## 功能特性

- 拖拽导入：支持将 `.md` / `.markdown` 文件直接拖进列表。
- 批量处理：一次导入多个 Markdown 文件并统一转换。
- 格式勾选：`PDF`、`Word` 可单选或多选。
- 输出目录可选：支持自定义输出目录，也可一键恢复默认目录。
- 进度可视化：实时进度条 + 状态文本显示任务进展。
- 失败汇总：转换异常统一汇总展示，便于排查。
- 依赖友好提示：
  - PDF 需要 `markdown`；
  - Word 需要 `pypandoc` + 系统可用 `pandoc`（支持提示自动下载）。

## 界面预览（结构）

- 顶部标题区：工具名称与简要说明
- 格式卡片区：勾选 `导出 PDF` / `导出 Word`
- 文件列表区：拖拽、选择、移除、清空
- 输出目录区：选择目录 / 默认目录
- 底部操作区：状态信息 + `开始转换` 按钮

## 环境要求

- Python `3.8+`（推荐 `3.10+`）
- Windows / macOS / Linux（本项目当前在 Windows 环境下开发与测试）

## 安装依赖

### 1）安装 Python 依赖

```bash
pip install -r requirements.txt
```

`requirements.txt` 内容：

```txt
PyQt5>=5.15
markdown>=3.4
pypandoc>=1.13
```

### 2）安装 Pandoc（Word 转换必须）

`pypandoc` 只是 Python 封装，真正的文档转换器是 **pandoc**。  
如果你勾选了 Word 导出，程序会自动检测 pandoc：

- 检测到：可直接转换
- 未检测到：会弹窗询问是否自动下载

也可以手动安装 pandoc：

- 官方地址：<https://pandoc.org/installing.html>

## 快速开始

在项目目录执行：

```bash
python main_md_to_pdf_word.py
```

推荐启动流程：

1. 点击 `添加文件`（或直接拖拽 `.md` 文件）  
2. 勾选输出格式（PDF / Word，可同时勾选）  
3. 选择输出目录（不选则默认当前工作目录）  
4. 点击 `开始转换`  
5. 查看转换结果弹窗与状态栏

## 使用说明（详细）

### 文件导入

- 支持 `.md`、`.markdown`
- 自动去重（同一路径不会重复添加）
- 支持多选删除和一键清空

### 输出目录

- 点击 `选择目录` 指定目标输出路径
- 点击 `默认目录` 恢复为程序当前工作目录（`os.getcwd()`）

### 格式勾选策略

- 仅勾选 PDF：只生成 `.pdf`
- 仅勾选 Word：只生成 `.docx`
- 同时勾选：同一 Markdown 会产出两种格式

### 进度计算方式

总任务数 = `文件数 × 勾选格式数`  
例如：10 个文件 + 勾选 PDF/Word 两种格式 => 总任务数为 20。

## 转换原理

### Markdown -> PDF

1. 读取 Markdown 文本（自动尝试多编码）
2. 使用 `markdown` 库转为 HTML
3. 注入内置 CSS（标题、表格、代码块、引用样式）
4. 用 `QTextDocument + QPrinter` 输出 PDF

### Markdown -> Word

1. 组织目标输出 `.docx` 路径
2. 调用 `pypandoc.convert_file(..., "docx")`
3. 由 pandoc 完成转换

## 编码兼容

读取 Markdown 文件时，程序会按以下编码依次尝试：

- `utf-8`
- `utf-8-sig`
- `gbk`
- `gb2312`

如果都失败，则使用 `utf-8` + `errors="replace"` 兜底，尽可能避免中断。

## 常见问题（FAQ）

### 1）点击转换后提示缺少 markdown

安装命令：

```bash
pip install markdown
```

### 2）Word 转换失败，提示找不到 pandoc

- 先确认是否安装了 `pypandoc`
- 再安装 pandoc，或在程序弹窗中选择自动下载

### 3）部分文件失败，怎么定位问题？

- 程序会弹出失败汇总（最多显示前若干条）
- 常见原因：文件损坏、路径权限不足、pandoc 环境异常、文件内容极端格式导致转换器报错

### 4）生成文件在哪里？

- 默认：当前工作目录（通常是你运行 Python 命令时所在目录）
- 自定义：你在界面中选择的输出目录

## 项目结构

```txt
MD_2_PDF_WORD/
├─ main_md_to_pdf_word.py   # 主程序（合并版，勾选式 UI）
├─ md_to_pdf_gui.py         # 旧版 PDF GUI
├─ md_to_word_gui.py        # 旧版 Word GUI
├─ requirements.txt
└─ README.MD
```

## 开发建议

- 若需提升大批量转换性能，可将任务改为后台线程池（避免主线程长时间占用）。
- 若需更稳定的 Word 生态，可增加 `pandoc` 路径配置项（手动指定可执行文件位置）。
- 若需更强样式控制，可将 PDF CSS 改为外部配置文件，支持主题切换。

## 免责声明

- 本工具尽力保留 Markdown 内容结构，但不同转换器对复杂样式支持程度不同。
- 涉及第三方依赖（如 pandoc）时，其版本变化可能影响输出结果细节。

## 致谢

- [PyQt5](https://pypi.org/project/PyQt5/)
- [Python-Markdown](https://python-markdown.github.io/)
- [pypandoc](https://pypi.org/project/pypandoc/)
- [Pandoc](https://pandoc.org/)
