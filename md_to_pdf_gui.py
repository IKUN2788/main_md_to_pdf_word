import os
import sys
from typing import List

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QAbstractItemView,
)
from PyQt5.QtGui import QTextDocument

try:
    import markdown
except ImportError:
    markdown = None


class DropListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)
        self.setMinimumHeight(220)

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
            if url.isLocalFile():
                local_path = os.path.normpath(url.toLocalFile())
                if local_path.lower().endswith((".md", ".markdown")):
                    paths.append(local_path)

        if not paths:
            QMessageBox.information(self, "提示", "未检测到 Markdown 文件（.md / .markdown）。")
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
        self.setWindowTitle("Markdown 转 PDF 工具 (PyQt5)")
        self.resize(900, 620)
        self._setup_ui()

    def _setup_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)
        central.setLayout(main_layout)

        title = QLabel("拖拽或选择 Markdown 文件，批量导出为 PDF")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)

        tip = QLabel("支持单个/多个文件，支持拖拽添加（.md / .markdown）")
        tip.setStyleSheet("color: #666;")
        main_layout.addWidget(tip)

        self.file_list = DropListWidget(self)
        self.file_list.setToolTip("将 Markdown 文件拖到这里")
        main_layout.addWidget(self.file_list)

        button_row = QHBoxLayout()
        button_row.setSpacing(8)
        main_layout.addLayout(button_row)

        self.btn_add = QPushButton("添加文件")
        self.btn_remove = QPushButton("移除选中")
        self.btn_clear = QPushButton("清空列表")
        button_row.addWidget(self.btn_add)
        button_row.addWidget(self.btn_remove)
        button_row.addWidget(self.btn_clear)
        button_row.addStretch(1)

        out_row = QHBoxLayout()
        out_row.setSpacing(8)
        main_layout.addLayout(out_row)

        self.lbl_output_dir = QLabel(f"输出目录：{os.getcwd()}")
        self.btn_output_dir = QPushButton("选择输出目录")
        out_row.addWidget(self.lbl_output_dir, 1)
        out_row.addWidget(self.btn_output_dir)

        self.btn_convert = QPushButton("开始转换为 PDF")
        self.btn_convert.setMinimumHeight(40)
        main_layout.addWidget(self.btn_convert)

        self.btn_add.clicked.connect(self.choose_files)
        self.btn_remove.clicked.connect(self.remove_selected)
        self.btn_clear.clicked.connect(self.file_list.clear)
        self.btn_output_dir.clicked.connect(self.choose_output_dir)
        self.btn_convert.clicked.connect(self.convert_files)

        self.output_dir = os.getcwd()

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

    def choose_output_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "选择输出目录", self.output_dir)
        if directory:
            self.output_dir = os.path.normpath(directory)
            self.lbl_output_dir.setText(f"输出目录：{self.output_dir}")

    def convert_files(self):
        paths = self.file_list.file_paths()
        if not paths:
            QMessageBox.warning(self, "提示", "请先添加至少一个 Markdown 文件。")
            return

        if markdown is None:
            QMessageBox.critical(
                self,
                "缺少依赖",
                "未安装 markdown 库，请先执行：\n\npip install markdown",
            )
            return

        success = 0
        failed = []

        for md_path in paths:
            try:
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
                success += 1
            except Exception as exc:
                failed.append(f"{md_path}\n  错误：{exc}")

        if not failed:
            QMessageBox.information(
                self,
                "转换完成",
                f"全部转换成功，共 {success} 个文件。\n输出目录：{self.output_dir}",
            )
            return

        err_msg = "\n\n".join(failed[:10])
        extra = "" if len(failed) <= 10 else f"\n\n... 另有 {len(failed) - 10} 个错误未显示"
        QMessageBox.warning(
            self,
            "部分转换失败",
            f"成功：{success}\n失败：{len(failed)}\n\n{err_msg}{extra}",
        )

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
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
