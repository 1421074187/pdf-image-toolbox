from PIL import Image, ImageDraw, ImageFont
import os

# 1. 设置图片参数
width, height = 450, 150
bg_color = "white"  # 白底
text_color = "black"  # 黑字

# 2. 创建图片
img = Image.new('RGB', (width, height), color=bg_color)
draw = ImageDraw.Draw(img)

# 3. 设置文字内容
text = "正在初始化......\n(首次运行需要解压资源，请稍候)"

# 4. 加载字体 (关键：为了显示中文，我们需要调用 Windows 自带的微软雅黑)
try:
    # 尝试加载微软雅黑 (常规粗细)
    font_path = "C:\\Windows\\Fonts\\msyh.ttc"
    # 如果找不到，尝试加载细体
    if not os.path.exists(font_path):
        font_path = "C:\\Windows\\Fonts\\msyh.ttf"

    font = ImageFont.truetype(font_path, 20)  # 字号 20
except Exception as e:
    print(f"提示：未找到微软雅黑字体 ({e})，将使用默认字体（中文可能无法显示）")
    font = ImageFont.load_default()

# 5. 绘制文字 (居中排列)
# 获取文字的大致宽高，以便居中
bbox = draw.textbbox((0, 0), text, font=font, align="center")
text_width = bbox[2] - bbox[0]
text_height = bbox[3] - bbox[1]

x = (width - text_width) // 2
y = (height - text_height) // 2

# 绘制
draw.text((x, y), text, font=font, fill=text_color, align="center")

# 6. 保存
img.save('splash.png')
print("✅ 新的启动图 splash.png 已生成！")
print("   内容：白底黑字")
print("   现在请运行 build.py 重新打包即可。")