#!/usr/bin/env python3
"""
Tạo ảnh mã QR (PNG) trỏ tới trang quiz, kèm dòng chữ hướng dẫn để in dán tại line.

Cách dùng:
  pip install "qrcode[pil]"
  python3 tools/make_qr.py https://<tai-khoan>.github.io/<repo>/ qr_quiz.png
  python3 tools/make_qr.py https://<tai-khoan>.github.io/<repo>/ qr_quiz_no_link.png --no-url   # không in đường link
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


def main(url, out, title="QUÉT MÃ ĐỂ LÀM BÀI KIỂM TRA", show_url=True):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    qw, h = img.size
    pad_top, pad_bot = 130, (90 if show_url else 40)
    f1, f2 = load_font(46), load_font(26)
    probe = ImageDraw.Draw(img)
    # ảnh rộng đủ chứa tiêu đề và đường link, không để chữ bị cắt
    w = int(max(qw, probe.textlength(title, font=f1) + 80, (probe.textlength(url, font=f2) + 80) if show_url else 0))
    canvas = Image.new("RGB", (w, h + pad_top + pad_bot), "white")
    canvas.paste(img, ((w - qw) // 2, pad_top))
    d = ImageDraw.Draw(canvas)
    tw = d.textlength(title, font=f1)
    d.text(((w - tw) / 2, 50), title, fill="black", font=f1)
    if show_url:
        uw = d.textlength(url, font=f2)
        d.text(((w - uw) / 2, h + pad_top + 20), url, fill="#444", font=f2)
    canvas.save(out)
    print(f"Đã tạo {out} ({canvas.size[0]}x{canvas.size[1]} px) -> {url}")


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--no-url"]
    if len(args) < 2:
        print(__doc__)
        sys.exit(2)
    main(args[0], args[1], show_url="--no-url" not in sys.argv)
