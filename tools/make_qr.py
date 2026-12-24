#!/usr/bin/env python3
"""
Tạo ảnh mã QR (PNG) trỏ tới trang quiz, kèm dòng chữ hướng dẫn để in dán tại line.

Cách dùng:
  pip install "qrcode[pil]"
  python3 tools/make_qr.py https://<tai-khoan>.github.io/<repo>/ qr_quiz.png
"""
import sys

import qrcode
from PIL import Image, ImageDraw, ImageFont


def load_font(size):
    for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf", "/Library/Fonts/Arial Bold.ttf"]:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main(url, out, title="QUÉT MÃ ĐỂ LÀM BÀI KIỂM TRA"):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    qw, h = img.size
    pad_top, pad_bot = 130, 90
    f1, f2 = load_font(46), load_font(26)
    probe = ImageDraw.Draw(img)
    # ảnh rộng đủ chứa tiêu đề và đường link, không để chữ bị cắt
    w = int(max(qw, probe.textlength(title, font=f1) + 80, probe.textlength(url, font=f2) + 80))
    canvas = Image.new("RGB", (w, h + pad_top + pad_bot), "white")
    canvas.paste(img, ((w - qw) // 2, pad_top))
    d = ImageDraw.Draw(canvas)
    tw = d.textlength(title, font=f1)
    d.text(((w - tw) / 2, 50), title, fill="black", font=f1)
    uw = d.textlength(url, font=f2)
    d.text(((w - uw) / 2, h + pad_top + 20), url, fill="#444", font=f2)
    canvas.save(out)
    print(f"Đã tạo {out} ({canvas.size[0]}x{canvas.size[1]} px) -> {url}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
