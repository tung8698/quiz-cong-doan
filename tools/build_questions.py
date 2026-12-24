#!/usr/bin/env python3
"""
Đọc file Excel ngân hàng câu hỏi -> sinh questions.json cho trang quiz.

Quy ước trong file Excel (đúng với file Total_câu_hỏi.xlsx hiện tại):
  - Mỗi sheet = 1 công đoạn, dữ liệu nằm ở cột A.
  - Dòng 1: tiêu đề sheet.
  - Dòng câu hỏi: in đậm, KHÔNG bắt đầu bằng "a." / "B." ...
  - Dòng đáp án: bắt đầu bằng chữ cái a-d / A-D + dấu chấm.
  - Đáp án đúng: chữ màu xanh dương (0000CC) — thường kèm in đậm.

Cách dùng:
  python3 tools/build_questions.py data/Total_cau_hoi.xlsx questions.json

Nếu có câu không tìm thấy đáp án đúng, script DỪNG và báo lỗi, trừ khi câu đó
đã được khai báo trong ANSWER_OVERRIDES bên dưới.
"""
import json
import re
import sys

import openpyxl

# Tên hiển thị + mã ngắn cho từng sheet (mã dùng khi lưu kết quả)
SECTIONS = {
    "Tighten screw": {"id": "screw", "name": "Bắt vít"},
    "HNS.FFC": {"id": "ffc", "name": "Cắm HNS/FFC"},
    "Checker": {"id": "checker", "name": "Checker"},
    "Grease": {"id": "grease", "name": "Bôi mỡ"},
    "Packing": {"id": "packing", "name": "Đóng gói"},
}

# Câu trong Excel chưa được tô màu đáp án -> khai báo tay ở đây.
# key: (tên sheet, số thứ tự câu trong sheet, bắt đầu từ 1) -> chữ cái đáp án
ANSWER_OVERRIDES = {
    ("Grease", 9): "C",  # "Đọc lại Work standard, thông tin cho SP/CLD/QC..."
}

CORRECT_COLORS = {"FF0000CC", "000000CC"}
OPTION_RE = re.compile(r"^\s*([a-dA-D])\s*\.\s*(.*)$", re.S)
# Bỏ tiền tố "Câu 1:" hoặc "1." ở đầu câu hỏi để trang tự đánh số
QPREFIX_RE = re.compile(r"^\s*(Câu\s*\d+\s*[:.]|\d+\s*\.)\s*", re.I)


def is_correct(cell):
    c = cell.font.color
    return c is not None and c.type == "rgb" and (c.rgb or "").upper() in CORRECT_COLORS


def clean(text):
    # gộp xuống dòng / khoảng trắng thừa
    return re.sub(r"\s+", " ", str(text)).strip()


def parse_sheet(ws):
    questions = []
    cur = None
    for row in ws.iter_rows(min_row=2, max_col=1):
        cell = row[0]
        if cell.value is None or not str(cell.value).strip():
            continue
        text = str(cell.value)
        m = OPTION_RE.match(text)
        if m and cur is not None:
            cur["options"].append({
                "key": m.group(1).upper(),
                "text": clean(m.group(2)),
                "_correct": is_correct(cell),
            })
        else:
            cur = {"text": clean(QPREFIX_RE.sub("", text)), "options": []}
            questions.append(cur)
    return questions


def main(src, dst):
    wb = openpyxl.load_workbook(src)
    out = {"sections": []}
    errors = []
    for ws in wb.worksheets:
        meta = SECTIONS.get(ws.title)
        if meta is None:
            print(f"[bỏ qua] sheet '{ws.title}' chưa khai báo trong SECTIONS")
            continue
        qs = parse_sheet(ws)
        items = []
        for i, q in enumerate(qs, start=1):
            correct = [o["key"] for o in q["options"] if o["_correct"]]
            if (ws.title, i) in ANSWER_OVERRIDES:
                correct = [ANSWER_OVERRIDES[(ws.title, i)]]
                print(f"[override] {ws.title} câu {i}: đáp án {correct[0]}")
            if len(q["options"]) < 2:
                errors.append(f"{ws.title} câu {i}: ít hơn 2 phương án")
            if len(correct) != 1:
                errors.append(f"{ws.title} câu {i}: tìm thấy {len(correct)} đáp án đúng ({correct}) — '{q['text'][:60]}'")
                continue
            items.append({
                "id": f"{meta['id']}-{i}",
                "no": i,
                "text": q["text"],
                "options": [{"key": o["key"], "text": o["text"]} for o in q["options"]],
                "answer": correct[0],
            })
        out["sections"].append({"id": meta["id"], "name": meta["name"], "sheet": ws.title, "questions": items})
        print(f"{ws.title:15s} -> {meta['name']:12s}: {len(items)} câu")

    if errors:
        print("\nLỖI — chưa ghi file:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\nĐã ghi {dst}: {sum(len(s['questions']) for s in out['sections'])} câu")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2])
