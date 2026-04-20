import os
import sys
from typing import Dict, List, Tuple

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

try:
    import markdown
except ImportError:
    markdown = None

try:
    import pypandoc
except ImportError:
    pypandoc = None


class FileDropListWidget(QListWidget):
    def __init__(self, allowed_exts: Tuple[str, ...], parent=None):
        super().__init__(parent)
        self.allowed_exts = tuple(ext.lower() for ext in allowed_exts)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)
        self.setMinimumHeight(260)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if not event.mimeData().hasUrls():
            event.ignore()
            return

        paths = []
        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue
            local_path = os.path.normpath(url.toLocalFile())
            if local_path.lower().endswith(self.allowed_exts):
                paths.append(local_path)

        if not paths:
            joined = " / ".join(self.allowed_exts)
            QMessageBox.information(self, "提示", f"未检测到支持的文件类型：{joined}")
            event.ignore()
            return

        self.add_file_paths(paths)
        event.acceptProposedAction()

    def add_file_paths(self, paths: List[str]):
        existing = {self.item(i).text() for i in range(self.count())}
        for path in paths:
            if path not in existing and os.path.isfile(path):
                self.addItem(QListWidgetItem(path))

    def file_paths(self) -> List[str]:
        return [self.item(i).text() for i in range(self.count())]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Markdown 批量转换工具 作者:@微信公众号：小庄-Python学习")
        self.resize(980, 720)
        self.output_dir = os.getcwd()
        self._pandoc_checked = False
        self._setup_ui()
        self._apply_styles()

    def _setup_ui(self):
        root = QWidget(self)
        self.setCentralWidget(root)

        page = QVBoxLayout(root)
        page.setContentsMargins(22, 18, 22, 18)
        page.setSpacing(12)

        title = QLabel("Markdown 批量转换")
        title.setObjectName("titleLabel")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        page.addWidget(title)

        subtitle = QLabel("拖拽或选择文件，勾选需要的格式（可同时勾选 PDF + Word）")
        subtitle.setObjectName("subtitleLabel")
        page.addWidget(subtitle)

        format_card = QFrame()
        format_card.setObjectName("card")
        format_layout = QHBoxLayout(format_card)
        format_layout.setContentsMargins(14, 12, 14, 12)
        format_layout.setSpacing(20)
        format_layout.addWidget(QLabel("转换格式："))

        self.chk_pdf = QCheckBox("导出 PDF")
        self.chk_word = QCheckBox("导出 Word")
        self.chk_pdf.setChecked(True)
        self.chk_word.setChecked(True)
        format_layout.addWidget(self.chk_pdf)
        format_layout.addWidget(self.chk_word)
        format_layout.addStretch(1)
        page.addWidget(format_card)

        self.file_list = FileDropListWidget((".md", ".markdown"), self)
        self.file_list.setObjectName("dropList")
        self.file_list.setToolTip("将 Markdown 文件拖到这里")
        page.addWidget(self.file_list)

        top_buttons = QHBoxLayout()
        top_buttons.setSpacing(8)
        self.btn_add = QPushButton("添加文件")
        self.btn_remove = QPushButton("移除选中")
        self.btn_clear = QPushButton("清空列表")
        top_buttons.addWidget(self.btn_add)
        top_buttons.addWidget(self.btn_remove)
        top_buttons.addWidget(self.btn_clear)
        top_buttons.addStretch(1)
        page.addLayout(top_buttons)

        out_card = QFrame()
        out_card.setObjectName("card")
        out_row = QHBoxLayout(out_card)
        out_row.setContentsMargins(14, 12, 14, 12)
        out_row.setSpacing(8)
        out_row.addWidget(QLabel("输出目录："))
        self.out_dir_input = QLineEdit(self.output_dir)
        self.out_dir_input.setReadOnly(True)
        self.out_dir_input.setObjectName("outDirInput")
        self.btn_output_dir = QPushButton("选择目录")
        self.btn_reset_dir = QPushButton("默认目录")
        out_row.addWidget(self.out_dir_input, 1)
        out_row.addWidget(self.btn_output_dir)
        out_row.addWidget(self.btn_reset_dir)
        page.addWidget(out_card)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        page.addWidget(self.progress_bar)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(10)
        self.status_label = QLabel("就绪")
        self.status_label.setObjectName("statusLabel")
        self.btn_convert = QPushButton("开始转换")
        self.btn_convert.setObjectName("convertBtn")
        self.btn_convert.setMinimumHeight(42)
        bottom_row.addWidget(self.status_label, 1)
        bottom_row.addWidget(self.btn_convert)
        page.addLayout(bottom_row)

        self.btn_add.clicked.connect(self.choose_files)
        self.btn_remove.clicked.connect(self.remove_selected)
        self.btn_clear.clicked.connect(self.clear_files)
        self.btn_output_dir.clicked.connect(self.choose_output_dir)
        self.btn_reset_dir.clicked.connect(self.reset_output_dir)
        self.btn_convert.clicked.connect(self.convert_files)

    def _apply_styles(self):
        self.setStyleSheet(
            """
            QWidget {
                background: #f6f8fc;
                color: #1f2937;
                font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
                font-size: 13px;
            }
            QLabel#titleLabel {
                color: #0f172a;
                padding: 2px 0;
            }
            QLabel#subtitleLabel {
                color: #64748b;
                margin-bottom: 4px;
            }
            QFrame#card {
                background: #ffffff;
                border: 1px solid #e5e7eb;
                border-radius: 10px;
            }
            QListWidget#dropList {
                background-color: #ffffff;
                border: 2px dashed #cbd5e1;
                border-radius: 10px;
                padding: 6px;
                outline: none;
            }
            QListWidget#dropList:focus {
                border: 2px dashed #60a5fa;
            }
            QListWidget::item {
                padding: 8px;
                border-radius: 6px;
            }
            QListWidget::item:selected {
                background: #dbeafe;
                color: #1e3a8a;
            }
            QLineEdit#outDirInput {
                border: 1px solid #d1d5db;
                border-radius: 8px;
                background: #f9fafb;
                padding: 7px 10px;
            }
            QCheckBox {
                spacing: 8px;
                font-size: 14px;
                color: #111827;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 5px;
                border: 1px solid #94a3b8;
                background: #ffffff;
            }
            QCheckBox::indicator:checked {
                background: #2563eb;
                border: 1px solid #2563eb;
            }
            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 8px 14px;
                color: white;
                background: #3b82f6;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #2563eb;
            }
            QPushButton:pressed {
                background: #1d4ed8;
            }
            QPushButton#convertBtn {
                padding: 10px 22px;
                background: #16a34a;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton#convertBtn:hover {
                background: #15803d;
            }
            QPushButton#convertBtn:pressed {
                background: #166534;
            }
            QPushButton:disabled {
                background: #cbd5e1;
                color: #f8fafc;
            }
            QProgressBar {
                border: none;
                height: 16px;
                border-radius: 8px;
                text-align: center;
                background: #e2e8f0;
                color: #0f172a;
                font-weight: 600;
            }
            QProgressBar::chunk {
                border-radius: 8px;
                background: #22c55e;
            }
            QLabel#statusLabel {
                color: #64748b;
                font-size: 12px;
            }
            """
        )

    def choose_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择 Markdown 文件",
            "",
            "Markdown Files (*.md *.markdown);;All Files (*.*)",
        )
        if files:
            normalized = [os.path.normpath(f) for f in files]
            self.file_list.add_file_paths(normalized)

    def remove_selected(self):
        items = self.file_list.selectedItems()
        for item in items:
            self.file_list.takeItem(self.file_list.row(item))

    def clear_files(self):
        self.file_list.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        self.status_label.setText("就绪")

    def choose_output_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "选择输出目录", self.output_dir)
        if directory:
            self.output_dir = os.path.normpath(directory)
            self.out_dir_input.setText(self.output_dir)

    def reset_output_dir(self):
        self.output_dir = os.getcwd()
        self.out_dir_input.setText(self.output_dir)

    def _selected_formats(self) -> List[str]:
        selected = []
        if self.chk_pdf.isChecked():
            selected.append("pdf")
        if self.chk_word.isChecked():
            selected.append("word")
        return selected

    def _ensure_word_dependencies(self) -> bool:
        if pypandoc is None:
            QMessageBox.critical(self, "缺少依赖", "未安装 pypandoc，请先执行：\n\npip install pypandoc")
            return False

        if self._pandoc_checked:
            return True

        try:
            pypandoc.get_pandoc_version()
            self._pandoc_checked = True
            return True
        except OSError:
            reply = QMessageBox.question(
                self,
                "依赖缺失",
                "系统未检测到 Pandoc，Word 转换依赖该工具。\n是否尝试自动下载 Pandoc？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if reply != QMessageBox.Yes:
                return False

            self.status_label.setText("正在下载 Pandoc，请稍候...")
            QApplication.processEvents()
            try:
                pypandoc.download_pandoc()
                QMessageBox.information(self, "成功", "Pandoc 下载成功。")
                self._pandoc_checked = True
                return True
            except Exception as exc:
                QMessageBox.critical(self, "错误", f"Pandoc 下载失败：\n{exc}\n请手动下载安装。")
                return False

    def set_ui_enabled(self, enabled: bool):
        self.btn_add.setEnabled(enabled)
        self.btn_remove.setEnabled(enabled)
        self.btn_clear.setEnabled(enabled)
        self.btn_output_dir.setEnabled(enabled)
        self.btn_reset_dir.setEnabled(enabled)
        self.btn_convert.setEnabled(enabled)
        self.chk_pdf.setEnabled(enabled)
        self.chk_word.setEnabled(enabled)
        self.file_list.setEnabled(enabled)

    def convert_files(self):
        paths = self.file_list.file_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先添加至少一个 Markdown 文件。")
            return

        formats = self._selected_formats()
        if not formats:
            QMessageBox.warning(self, "提示", "请至少勾选一种输出格式。")
            return

        if "pdf" in formats and markdown is None:
            QMessageBox.critical(self, "缺少依赖", "未安装 markdown 库，请先执行：\n\npip install markdown")
            return

        if "word" in formats and not self._ensure_word_dependencies():
            return

        total_tasks = len(paths) * len(formats)
        done_tasks = 0
        success: Dict[str, int] = {"pdf": 0, "word": 0}
        failed = []

        self.set_ui_enabled(False)
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.status_label.setText("正在转换...")
        QApplication.processEvents()

        for file_path in paths:
            for fmt in formats:
                try:
                    if fmt == "pdf":
                        self._convert_one_pdf(file_path)
                    else:
                        self._convert_one_word(file_path)
                    success[fmt] += 1
                except Exception as exc:
                    failed.append(f"[{fmt.upper()}] {file_path}\n  错误：{exc}")

                done_tasks += 1
                percent = int((done_tasks / total_tasks) * 100)
                self.progress_bar.setValue(percent)
                self.status_label.setText(
                    f"处理中... {done_tasks}/{total_tasks} | PDF 成功 {success['pdf']} | Word 成功 {success['word']}"
                )
                QApplication.processEvents()

        self.set_ui_enabled(True)

        msg_lines = [
            "转换任务结束！",
            f"PDF 成功: {success['pdf']}",
            f"Word 成功: {success['word']}",
            f"失败: {len(failed)}",
            "",
            f"输出目录: {self.output_dir}",
        ]
        if failed:
            self.status_label.setText("部分转换失败")
            err_msg = "\n\n".join(failed[:8])
            if len(failed) > 8:
                err_msg += f"\n\n... 另有 {len(failed) - 8} 条错误未显示"
            QMessageBox.warning(self, "部分转换失败", "\n".join(msg_lines) + "\n\n" + err_msg)
        else:
            self.status_label.setText("全部转换成功")
            QMessageBox.information(self, "转换完成", "\n".join(msg_lines))

        self.progress_bar.hide()

    def _convert_one_pdf(self, md_path: str):
        text = self._read_text(md_path)
        html = markdown.markdown(
            text,
            extensions=["extra", "fenced_code", "tables", "toc"],
            output_format="html5",
        )
        html = self._wrap_html(html)

        pdf_name = os.path.splitext(os.path.basename(md_path))[0] + ".pdf"
        pdf_path = os.path.join(self.output_dir, pdf_name)
        self._html_to_pdf(html, pdf_path)

    def _convert_one_word(self, md_path: str):
        docx_name = os.path.splitext(os.path.basename(md_path))[0] + ".docx"
        docx_path = os.path.join(self.output_dir, docx_name)
        pypandoc.convert_file(md_path, "docx", format="markdown", outputfile=docx_path)

    @staticmethod
    def _read_text(path: str) -> str:
        encodings = ["utf-8", "utf-8-sig", "gbk", "gb2312"]
        for enc in encodings:
            try:
                with open(path, "r", encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue

        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    def _wrap_html(body: str) -> str:
        return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <style>
    body {{
      font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
      line-height: 1.6;
      font-size: 12pt;
      color: #222;
      margin: 0;
      padding: 0;
    }}
    h1, h2, h3, h4, h5, h6 {{
      margin-top: 1.1em;
      margin-bottom: 0.5em;
    }}
    pre {{
      background: #f5f5f5;
      padding: 10px;
      border-radius: 4px;
      overflow-x: auto;
    }}
    code {{
      font-family: Consolas, "Courier New", monospace;
      background: #f3f3f3;
      padding: 2px 4px;
      border-radius: 3px;
    }}
    table {{
      border-collapse: collapse;
      width: 100%;
      margin: 8px 0;
    }}
    th, td {{
      border: 1px solid #ccc;
      padding: 6px 8px;
      text-align: left;
    }}
    blockquote {{
      border-left: 4px solid #ddd;
      margin: 8px 0;
      padding-left: 10px;
      color: #555;
    }}
  </style>
</head>
<body>
{body}
</body>
</html>
""".strip()

    @staticmethod
    def _html_to_pdf(html: str, pdf_path: str):
        doc = QTextDocument()
        doc.setHtml(html)
        doc.setDocumentMargin(32)

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(pdf_path)
        printer.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
        doc.print_(printer)


def main():
    app = QApplication(sys.argv)
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
