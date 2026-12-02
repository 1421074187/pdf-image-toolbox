import customtkinter as ctk
from tkinter import filedialog, messagebox
import fitz  # PyMuPDF
from PIL import Image
from rembg import remove
import os
import threading
import math
from tkinterdnd2 import DND_FILES, TkinterDnD

# --- 导入启动画面支持 (如果未打包运行会跳过) ---
try:
    import pyi_splash
except ImportError:
    pass

# 1. 设置外观模式
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


# ---- 图片智能居中裁切 ----
def resize_and_crop_center(image: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """
    将图片等比例缩放并居中裁切，以适应目标尺寸，绝不拉伸。
    """
    img_ratio = image.width / image.height
    target_ratio = target_w / target_h

    if img_ratio > target_ratio:
        # 图片比目标更宽。以高度为基准缩放，裁掉两边。
        new_height = target_h
        new_width = int(new_height * img_ratio)
        resized_img = image.resize((new_width, new_height), Image.LANCZOS)
        left = (new_width - target_w) // 2
        return resized_img.crop((left, 0, left + target_w, target_h))
    else:
        # 图片比目标更高。以宽度为基准缩放，裁掉上下。
        new_width = target_w
        new_height = int(new_width / img_ratio)
        resized_img = image.resize((new_width, new_height), Image.LANCZOS)
        top = (new_height - target_h) // 2
        return resized_img.crop((0, top, target_w, top + target_h))


# 2. 定义各个功能页面的基类
class ToolFrame(ctk.CTkFrame):
    """所有功能页面的通用模板"""

    def __init__(self, master, title, desc):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # 标题
        self.title_label = ctk.CTkLabel(self, text=title, font=("Microsoft YaHei UI", 24, "bold"))
        self.title_label.grid(row=0, column=0, padx=30, pady=(30, 5), sticky="w")

        # 描述
        self.desc_label = ctk.CTkLabel(self, text=desc, text_color="gray70", font=("Microsoft YaHei UI", 14))
        self.desc_label.grid(row=1, column=0, padx=30, pady=(0, 20), sticky="w")

        # 具体工作区域
        self.work_area = ctk.CTkFrame(self, fg_color=("gray90", "gray16"))
        self.work_area.grid(row=2, column=0, padx=30, pady=(0, 30), sticky="nsew")

        # --- 拖拽核心逻辑 ---
        self.work_area.drop_target_register(DND_FILES)
        self.work_area.dnd_bind('<<Drop>>', self.on_drop)

        self.drag_hint = ctk.CTkLabel(self.work_area, text="⤵️ 将文件拖拽到这里", text_color="gray50")
        self.drag_hint.place(relx=0.5, rely=0.9, anchor="center")

    def on_drop(self, event): pass

    def parse_dropped_files(self, event_data): return self.master.tk.splitlist(event_data)


# 3. 定义具体功能页面
class PDFMergeFrame(ToolFrame):
    def __init__(self, master):
        super().__init__(master, "PDF 合并", "将多个 PDF 文件按顺序合并成一个新文件。")
        self.files = []
        self.btn_select = ctk.CTkButton(self.work_area, text="📂 选择多个 PDF 文件", height=40,
                                        command=self.select_files)
        self.btn_select.pack(pady=(40, 10), padx=20, fill="x")
        self.lbl_status = ctk.CTkLabel(self.work_area, text="尚未选择文件")
        self.lbl_status.pack(pady=5)
        self.btn_run = ctk.CTkButton(self.work_area, text="🚀 开始合并", height=50, command=self.run_process,
                                     state="disabled", fg_color="green")
        self.btn_run.pack(pady=20, padx=20, fill="x")

    def on_drop(self, event):
        raw_files = self.parse_dropped_files(event.data)
        valid_files = [f for f in raw_files if f.lower().endswith('.pdf')]
        if valid_files:
            self.files = valid_files
            self.lbl_status.configure(text=f"已就绪：拖入了 {len(self.files)} 个文件")
            self.btn_run.configure(state="normal")
        else:
            messagebox.showwarning("格式错误", "请拖入 PDF 文件")

    def select_files(self):
        file_paths = filedialog.askopenfilenames(filetypes=[("PDF Files", "*.pdf")])
        if file_paths:
            self.files = file_paths
            self.lbl_status.configure(text=f"已就绪：共 {len(self.files)} 个文件")
            self.btn_run.configure(state="normal")

    def run_process(self):
        save_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if not save_path: return
        try:
            doc = fitz.open()
            for path in self.files:
                with fitz.open(path) as mfile: doc.insert_pdf(mfile)
            doc.save(save_path)
            messagebox.showinfo("成功", "PDF 合并已完成！")
        except Exception as e:
            messagebox.showerror("错误", str(e))


class PDFSplitFrame(ToolFrame):
    def __init__(self, master):
        super().__init__(master, "PDF 拆分", "提取 PDF 中的特定页面（如 1, 3-5）。")
        self.file_path = ""
        self.btn_select = ctk.CTkButton(self.work_area, text="📂 选择 PDF 文件", height=40, command=self.select_file)
        self.btn_select.pack(pady=(40, 10), padx=20, fill="x")
        self.lbl_file = ctk.CTkLabel(self.work_area, text="尚未选择文件")
        self.lbl_file.pack(pady=5)
        self.entry_range = ctk.CTkEntry(self.work_area, placeholder_text="输入页码 (例如: 1, 3-5)", height=40)
        self.entry_range.pack(pady=10, padx=20, fill="x")
        self.btn_run = ctk.CTkButton(self.work_area, text="✂️ 提取页面", height=50, command=self.run_process,
                                     state="disabled", fg_color="green")
        self.btn_run.pack(pady=20, padx=20, fill="x")

    def on_drop(self, event):
        raw_files = self.parse_dropped_files(event.data)
        valid_files = [f for f in raw_files if f.lower().endswith('.pdf')]
        if valid_files:
            self.file_path = valid_files[0]
            self.lbl_file.configure(text=os.path.basename(self.file_path))
            self.btn_run.configure(state="normal")

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.file_path = path
            self.lbl_file.configure(text=os.path.basename(path))
            self.btn_run.configure(state="normal")

    def run_process(self):
        page_range_str = self.entry_range.get()
        if not page_range_str: return
        save_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")])
        if not save_path: return
        try:
            doc = fitz.open(self.file_path)
            new_doc = fitz.open()
            pages_to_keep = set()
            for part in page_range_str.split(','):
                part = part.strip()
                if '-' in part:
                    start, end = map(int, part.split('-'))
                    for p in range(start, end + 1): pages_to_keep.add(p - 1)
                else:
                    pages_to_keep.add(int(part) - 1)
            for p_idx in sorted(list(pages_to_keep)):
                if 0 <= p_idx < len(doc): new_doc.insert_pdf(doc, from_page=p_idx, to_page=p_idx)
            new_doc.save(save_path)
            messagebox.showinfo("成功", "PDF 拆分完成！")
        except Exception as e:
            messagebox.showerror("错误", str(e))


class PDFToImgFrame(ToolFrame):
    def __init__(self, master):
        super().__init__(master, "PDF 转图片", "将 PDF 的全部或特定页面导出为高清图片。")
        self.file_path = ""
        self.btn_select = ctk.CTkButton(self.work_area, text="📂 选择 PDF 文件", height=40, command=self.select_file)
        self.btn_select.pack(pady=(40, 10), padx=20, fill="x")
        self.lbl_file = ctk.CTkLabel(self.work_area, text="尚未选择文件")
        self.lbl_file.pack(pady=5)

        # 页码选择
        self.range_frame = ctk.CTkFrame(self.work_area, fg_color="transparent")
        self.range_frame.pack(pady=10, fill="x", padx=20)
        ctk.CTkLabel(self.range_frame, text="页码范围 (留空则转全部):", width=140, anchor="w").pack(side="left")
        self.entry_range = ctk.CTkEntry(self.range_frame, placeholder_text="如: 1, 3-5 (留空默认全部)")
        self.entry_range.pack(side="left", fill="x", expand=True)

        self.btn_run = ctk.CTkButton(self.work_area, text="🖼️ 转换为图片", height=50, command=self.run_process,
                                     state="disabled", fg_color="green")
        self.btn_run.pack(pady=20, padx=20, fill="x")

    def on_drop(self, event):
        raw_files = self.parse_dropped_files(event.data)
        valid_files = [f for f in raw_files if f.lower().endswith('.pdf')]
        if valid_files:
            self.file_path = valid_files[0]
            self.lbl_file.configure(text=os.path.basename(self.file_path))
            self.btn_run.configure(state="normal")

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if path:
            self.file_path = path
            self.lbl_file.configure(text=os.path.basename(path))
            self.btn_run.configure(state="normal")

    def run_process(self):
        folder = filedialog.askdirectory(title="选择保存图片的文件夹")
        if not folder: return
        page_range_str = self.entry_range.get().strip()

        def task():
            try:
                doc = fitz.open(self.file_path)
                pages_to_process = []
                if not page_range_str:
                    pages_to_process = list(range(len(doc)))
                else:
                    page_indices = set()
                    for part in page_range_str.split(','):
                        part = part.strip()
                        if '-' in part:
                            start, end = map(int, part.split('-'))
                            for p in range(start, end + 1): page_indices.add(p - 1)
                        else:
                            page_indices.add(int(part) - 1)
                    pages_to_process = sorted([p for p in page_indices if 0 <= p < len(doc)])

                base = os.path.splitext(os.path.basename(self.file_path))[0]
                for p_num in pages_to_process:
                    pix = doc[p_num].get_pixmap(dpi=300)
                    pix.save(os.path.join(folder, f"{base}_page_{p_num + 1}.png"))
                messagebox.showinfo("成功", f"转换完成！\n共 {len(pages_to_process)} 张图片。")
            except Exception as e:
                messagebox.showerror("错误", str(e))

        threading.Thread(target=task).start()


class ImageStitchFrame(ToolFrame):
    def __init__(self, master):
        super().__init__(master, "图片拼接", "支持多种拼接模式和尺寸处理方式。")
        self.files = []

        self.btn_select = ctk.CTkButton(self.work_area, text="📂 选择图片 (支持多选)", height=40,
                                        command=self.select_files)
        self.btn_select.pack(pady=(20, 5), padx=20, fill="x")
        self.lbl_status = ctk.CTkLabel(self.work_area, text="尚未选择文件")
        self.lbl_status.pack(pady=(0, 10))

        self.options_container = ctk.CTkFrame(self.work_area, fg_color="transparent")
        self.options_container.pack(pady=5, fill="x", padx=20)

        # 1. 拼接模式
        ctk.CTkLabel(self.options_container, text="1. 拼接方向:", font=("", 12, "bold")).pack(anchor="w")
        self.stitch_mode = ctk.StringVar(value="vertical")
        ctk.CTkRadioButton(self.options_container, text="垂直 (长图)", variable=self.stitch_mode, value="vertical",
                           command=self.toggle_options).pack(anchor="w", pady=2)
        ctk.CTkRadioButton(self.options_container, text="水平 (宽图)", variable=self.stitch_mode, value="horizontal",
                           command=self.toggle_options).pack(anchor="w", pady=2)
        ctk.CTkRadioButton(self.options_container, text="网格 (矩阵)", variable=self.stitch_mode, value="grid",
                           command=self.toggle_options).pack(anchor="w", pady=2)

        self.grid_settings = ctk.CTkFrame(self.options_container, fg_color="transparent")
        ctk.CTkLabel(self.grid_settings, text="   ↳ 每行张数:", width=80, anchor="w").pack(side="left")
        self.entry_cols = ctk.CTkEntry(self.grid_settings, width=50)
        self.entry_cols.pack(side="left")
        self.entry_cols.insert(0, "3")

        # 2. 尺寸处理
        ctk.CTkLabel(self.options_container, text="\n2. 尺寸不一时:", font=("", 12, "bold")).pack(anchor="w",
                                                                                                  pady=(10, 0))
        self.resize_mode = ctk.StringVar(value="original")
        ctk.CTkRadioButton(self.options_container, text="保留全貌 (居中补白)", variable=self.resize_mode,
                           value="original").pack(anchor="w", pady=2)
        ctk.CTkRadioButton(self.options_container, text="统一尺寸 (以首图为准裁切，不拉伸)", variable=self.resize_mode,
                           value="unified").pack(anchor="w", pady=2)

        self.btn_run = ctk.CTkButton(self.work_area, text="🧩 开始拼接", height=45, command=self.run_process,
                                     state="disabled", fg_color="green")
        self.btn_run.pack(pady=20, padx=20, fill="x")

    def toggle_options(self):
        if self.stitch_mode.get() == "grid":
            self.grid_settings.pack(pady=0, anchor="w")
        else:
            self.grid_settings.pack_forget()

    def on_drop(self, event):
        raw_files = self.parse_dropped_files(event.data)
        img_exts = ('.png', '.jpg', '.jpeg', '.webp', '.bmp')
        valid_files = [f for f in raw_files if f.lower().endswith(img_exts)]
        if valid_files:
            self.files = valid_files
            self.lbl_status.configure(text=f"已就绪：拖入了 {len(self.files)} 张图片")
            self.btn_run.configure(state="normal")
        else:
            messagebox.showwarning("格式错误", "请拖入图片文件")

    def select_files(self):
        files = filedialog.askopenfilenames(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
        if files:
            self.files = files
            self.lbl_status.configure(text=f"已选择 {len(files)} 张图片")
            self.btn_run.configure(state="normal")

    def run_process(self):
        if not self.files: return
        save_path = filedialog.asksaveasfilename(defaultextension=".jpg")
        if not save_path: return

        try:
            imgs_raw = [Image.open(x).convert("RGB") for x in self.files]

            # 处理尺寸
            if self.resize_mode.get() == "unified":
                tw, th = imgs_raw[0].size
                imgs_proc = [resize_and_crop_center(img, tw, th) for img in imgs_raw]
                uni_w, uni_h = tw, th
            else:
                imgs_proc = imgs_raw
                uni_w, uni_h = None, None

            mode = self.stitch_mode.get()

            if mode == "vertical":
                cw = uni_w if uni_w else max(i.width for i in imgs_proc)
                ch = sum(i.height for i in imgs_proc)
                res = Image.new('RGB', (cw, ch), (255, 255, 255))
                y = 0
                for img in imgs_proc:
                    res.paste(img, ((cw - img.width) // 2, y))
                    y += img.height

            elif mode == "horizontal":
                cw = sum(i.width for i in imgs_proc)
                ch = uni_h if uni_h else max(i.height for i in imgs_proc)
                res = Image.new('RGB', (cw, ch), (255, 255, 255))
                x = 0
                for img in imgs_proc:
                    res.paste(img, (x, (ch - img.height) // 2))
                    x += img.width

            elif mode == "grid":
                try:
                    cols = int(self.entry_cols.get())
                except:
                    cols = 3
                if cols < 1: cols = 1
                rows = math.ceil(len(imgs_proc) / cols)

                cw = uni_w if uni_w else max(i.width for i in imgs_proc)
                ch = uni_h if uni_h else max(i.height for i in imgs_proc)

                res = Image.new('RGB', (cw * cols, ch * rows), (255, 255, 255))
                for idx, img in enumerate(imgs_proc):
                    r, c = idx // cols, idx % cols
                    x = c * cw + (cw - img.width) // 2
                    y = r * ch + (ch - img.height) // 2
                    res.paste(img, (x, y))

            res.save(save_path, quality=95)
            messagebox.showinfo("成功", "拼接完成！")
        except Exception as e:
            messagebox.showerror("错误", str(e))


class RembgFrame(ToolFrame):
    def __init__(self, master):
        super().__init__(master, "AI 智能抠图", "一键移除图片背景 (首次运行需下载模型)。")
        self.file_path = ""
        self.btn_select = ctk.CTkButton(self.work_area, text="📂 选择图片", height=40, command=self.select_file)
        self.btn_select.pack(pady=(40, 10), padx=20, fill="x")
        self.lbl_file = ctk.CTkLabel(self.work_area, text="尚未选择文件")
        self.lbl_file.pack(pady=5)
        self.status = ctk.CTkLabel(self.work_area, text="", text_color="orange")
        self.status.pack(pady=5)
        self.btn_run = ctk.CTkButton(self.work_area, text="🪄 一键抠图", height=50, command=self.run_thread,
                                     state="disabled", fg_color="green")
        self.btn_run.pack(pady=20, padx=20, fill="x")

    def on_drop(self, event):
        raw_files = self.parse_dropped_files(event.data)
        img_exts = ('.png', '.jpg', '.jpeg', '.webp', '.bmp')
        valid_files = [f for f in raw_files if f.lower().endswith(img_exts)]
        if valid_files:
            self.file_path = valid_files[0]
            self.lbl_file.configure(text=os.path.basename(self.file_path))
            self.btn_run.configure(state="normal")

    def select_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.file_path = path
            self.lbl_file.configure(text=os.path.basename(path))
            self.btn_run.configure(state="normal")

    def run_thread(self):
        self.btn_run.configure(state="disabled", text="AI 处理中...")
        self.status.configure(text="正在分析图片，请稍候...")
        threading.Thread(target=self.process).start()

    def process(self):
        try:
            out_path = os.path.splitext(self.file_path)[0] + "_no_bg.png"
            with open(self.file_path, 'rb') as i:
                input_data = i.read()
            output_data = remove(input_data)
            with open(out_path, 'wb') as o:
                o.write(output_data)
            self.status.configure(text="处理完成！", text_color="green")
            messagebox.showinfo("成功", f"已保存至: {out_path}")
        except Exception as e:
            messagebox.showerror("错误", str(e))
        finally:
            self.btn_run.configure(state="normal", text="🪄 一键抠图")


# 4. 主程序 App 类
class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.title("实用工具箱 v1.3")
        self.geometry("800x650")

        self.frames = {}
        self.current_frame = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        self.logo = ctk.CTkLabel(self.sidebar, text="工具箱", font=("Microsoft YaHei UI", 26, "bold"))
        self.logo.grid(row=0, column=0, padx=20, pady=(40, 20))

        self.create_nav_btn("PDF 合并", PDFMergeFrame, 1)
        self.create_nav_btn("PDF 拆分", PDFSplitFrame, 2)
        self.create_nav_btn("PDF 转图片", PDFToImgFrame, 3)
        self.create_nav_btn("图片拼接", ImageStitchFrame, 4)
        self.create_nav_btn("AI 抠图", RembgFrame, 5)

        self.show_frame("PDF 合并")

        # --- 关闭启动画面 (关键步骤) ---
        try:
            if pyi_splash.is_alive():
                pyi_splash.close()
        except NameError:
            pass

    def create_nav_btn(self, text, frame_class, row):
        self.frames[text] = frame_class(self)
        btn = ctk.CTkButton(self.sidebar, text=text, fg_color="transparent", text_color="gray90",
                            hover_color=("gray70", "gray30"), anchor="w", height=40, font=("Microsoft YaHei UI", 16),
                            command=lambda t=text: self.show_frame(t))
        btn.grid(row=row, column=0, sticky="ew", padx=10, pady=5)

    def show_frame(self, name):
        if self.current_frame: self.current_frame.grid_forget()
        frame = self.frames[name]
        frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.current_frame = frame


if __name__ == "__main__":
    app = App()
    app.mainloop()