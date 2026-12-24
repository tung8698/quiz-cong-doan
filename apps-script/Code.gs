/**
 * Google Apps Script — nhận kết quả quiz và ghi vào Google Sheet.
 *
 * Cài đặt: xem HUONG_DAN.md (mục 2). Tóm tắt:
 *   1. Tạo Google Sheet mới -> Extensions (Tiện ích) -> Apps Script.
 *   2. Dán toàn bộ file này vào Code.gs, Save.
 *   3. Deploy -> New deployment -> Web app
 *        Execute as: Me   |   Who has access: Anyone
 *   4. Copy URL dạng https://script.google.com/macros/s/..../exec
 *      dán vào hằng số API_URL trong index.html.
 *
 * Mỗi lần nhân viên hoàn thành 1 công đoạn = 1 dòng trong sheet "KetQua".
 */

const SHEET_NAME = 'KetQua';
const HEADERS = [
  'Thời điểm nộp',
  'Mã nhân viên',
  'Cell làm việc',
  'Công đoạn',
  'Số câu',
  'Số lần làm lại',
  'Số câu sai lần đầu',
  'Các câu đã từng sai',
  'Thời gian làm (giây)',
  'Mã phiên',
];

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    const err = validate_(body);
    if (err) return json_({ ok: false, error: err });

    lock.waitLock(10000);
    const sheet = getSheet_();

    // Chống ghi trùng: cùng mã phiên + công đoạn đã có thì bỏ qua
    // (trang web có cơ chế gửi lại khi mất mạng nên có thể gửi 2 lần).
    const key = body.sessionId + '|' + body.sectionName;
    const last = sheet.getLastRow();
    if (last > 1) {
      const rows = sheet.getRange(2, 4, last - 1, 7).getValues(); // cột D..J
      for (let i = 0; i < rows.length; i++) {
        if (rows[i][6] + '|' + rows[i][0] === key) return json_({ ok: true, duplicate: true });
      }
    }

    sheet.appendRow([
      new Date(),
      "'" + body.employeeId,   // dấu ' giữ nguyên số 0 đầu mã NV
      body.cell,
      body.sectionName,
      body.totalQuestions,
      body.retries,
      body.firstRoundWrong,
      body.wrongQuestions,
      body.durationSec,
      body.sessionId,
    ]);
    return json_({ ok: true });
  } catch (ex) {
    return json_({ ok: false, error: String(ex) });
  } finally {
    try { lock.releaseLock(); } catch (_) {}
  }
}

// Mở URL /exec trên trình duyệt để kiểm tra script đã chạy chưa
function doGet() {
  return json_({ ok: true, message: 'Quiz API đang hoạt động' });
}

function validate_(b) {
  const s = (v, max) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
  const n = (v) => Number.isInteger(v) && v >= 0 && v < 100000;
  if (!s(b.employeeId, 50)) return 'employeeId không hợp lệ';
  if (!s(b.cell, 50)) return 'cell không hợp lệ';
  if (!s(b.sectionName, 50)) return 'sectionName không hợp lệ';
  if (!s(b.sessionId, 64)) return 'sessionId không hợp lệ';
  if (!n(b.totalQuestions) || !n(b.retries) || !n(b.firstRoundWrong) || !n(b.durationSec)) return 'số liệu không hợp lệ';
  if (typeof b.wrongQuestions !== 'string' || b.wrongQuestions.length > 500) return 'wrongQuestions không hợp lệ';
  // Chặn công thức Excel/Sheets bị chèn (=, +, -, @ ở đầu)
  ['employeeId', 'cell', 'sectionName', 'wrongQuestions'].forEach(k => {
    b[k] = b[k].trim().replace(/^[=+\-@]+/, '');
  });
  return null;
}

function getSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
  }
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADERS);
    sh.getRange(1, 1, 1, HEADERS.length).setFontWeight('bold').setBackground('#dbe8ff');
    sh.setFrozenRows(1);
    sh.getRange('A:A').setNumberFormat('dd/MM/yyyy HH:mm:ss');
  }
  return sh;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
