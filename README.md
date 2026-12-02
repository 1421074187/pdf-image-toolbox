# PDF 与图片工具箱 · PDF & Image Toolbox

[English](#english)

## 中文

Windows 桌面工具箱，支持 PDF 合并、指定页提取、PDF 转 PNG，以及图片拼接。

### 下载和使用

1. 在 [GitHub Releases](https://github.com/1421074187/pdf-image-toolbox/releases/latest) 的 **Assets** 中下载 `PDFImageToolbox-windows-x64.zip`。
2. 解压整个 ZIP，保留 `工具箱v1.3.exe` 旁边的 `_internal` 文件夹。
3. 双击 `工具箱v1.3.exe`，在左侧选择工具，再通过按钮或拖拽导入文件。

| 工具 | 怎么用 |
| --- | --- |
| PDF 合并 | 选中多个 PDF，按导入顺序合并并保存。 |
| PDF 拆分 | 输入页码或范围，例如 `1, 3-5`，将选中的页面保存成一个 PDF。 |
| PDF 转图片 | 输入页码范围，或留空转换全部页面。每页保存为独立 PNG。 |
| 图片拼接 | 导入 PNG 或 JPEG，在垂直、水平和网格中选择排布。 |

### 从源码运行和打包

在项目目录使用 Windows x64 Python 3.11：

```powershell
py -3.11 -m pip install -r requirements.txt
py -3.11 main.py
py -3.11 -m pip install PyInstaller==6.18.0
py -3.11 -m PyInstaller PDFImageToolbox.spec
```

打包输出位于 `dist/工具箱v1.3/`。现有 Windows 包包含表中的四项功能。带 AI 抠图的源码入口为 `main1.py`，需要另装 `rembg[cpu]==2.0.72`，首次使用抠图可能需要联网下载模型。仓库以 [AGPL-3.0](LICENSE) 发布。依赖许可和源码见 [第三方说明](THIRD-PARTY.md)。

## English

A Windows desktop toolbox for merging PDFs, extracting selected pages, exporting PDF pages to PNG, and stitching images.

### Download and use

1. Download `PDFImageToolbox-windows-x64.zip` from **Assets** on [GitHub Releases](https://github.com/1421074187/pdf-image-toolbox/releases/latest).
2. Extract the entire ZIP and keep the `_internal` folder beside `工具箱v1.3.exe`.
3. Double-click `工具箱v1.3.exe`, choose a tool in the sidebar, and select or drag in your files.

| Tool | How to use it |
| --- | --- |
| Merge PDFs | Select multiple PDFs to merge them in the order imported. |
| Extract PDF pages | Enter pages or ranges such as `1, 3-5` to save the selected pages as one PDF. |
| Export PDF pages to PNG | Enter a page range or leave it empty to export every page. Each page is saved as a separate PNG. |
| Stitch images | Import PNG or JPEG files, then choose a vertical, horizontal, or grid layout. |

### Run and build from source

Use 64-bit Windows Python 3.11 in the project folder:

```powershell
py -3.11 -m pip install -r requirements.txt
py -3.11 main.py
py -3.11 -m pip install PyInstaller==6.18.0
py -3.11 -m PyInstaller PDFImageToolbox.spec
```

The build generates `dist/工具箱v1.3/`. The current Windows package ships the four tools above. The separate `main1.py` entry point adds AI background removal and requires `rembg[cpu]==2.0.72`. The first use of background removal may need an internet connection to fetch the model. The repository is published under the [AGPL-3.0](LICENSE). See the [third-party notices](THIRD-PARTY.md) for dependency licenses and source details.
