/**
 * Google Apps Script — nhận kết quả quiz và ghi vào Google Sheet.
 *
 * Cài đặt: xem HUONG_DAN.md (Bước 1). Tóm tắt:
 *   1. Tạo Google Sheet mới -> Extensions (Tiện ích) -> Apps Script.
 *   2. Dán toàn bộ file này vào Code.gs, Save.
 *   3. Deploy -> New deployment -> Web app
 *        Execute as: Me   |   Who has access: Anyone
 *   4. Copy URL dạng https://script.google.com/macros/s/..../exec
 *      dán vào hằng số API_URL trong index.html.
 *
 * Khi sửa file này: Deploy -> Manage deployments -> ✏️ -> Version: New version -> Deploy
 * (URL giữ nguyên, không cần in lại QR).
 *
 * Mỗi lần nhân viên hoàn thành 1 công đoạn = 1 dòng trong sheet "KetQua".
 * Dữ liệu thử tải (tools/load_test.py, có cờ test=true) ghi vào sheet "LoadTest" riêng.
 */

const SHEET_NAME = 'KetQua';
const TEST_SHEET_NAME = 'LoadTest';
const LOCK_WAIT_MS = 30000;   // chờ tối đa 30s để đến lượt ghi
const COL_SECTION = 4;        // cột D
const COL_SESSION = 10;       // cột J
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
  let body;
  try {
    body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
  } catch (ex) {
    return json_({ ok: false, error: 'JSON không hợp lệ' });
  }
  const err = validate_(body);
  if (err) return json_({ ok: false, error: err });

  const lock = LockService.getScriptLock();
  // tryLock trả false thay vì ném lỗi -> client nhận ok:false và tự gửi lại
  if (!lock.tryLock(LOCK_WAIT_MS)) return json_({ ok: false, error: 'busy', retry: true });
  try {
    const sheet = getSheet_(body.test === true ? TEST_SHEET_NAME : SHEET_NAME);

    // Chống ghi trùng (client tự gửi lại khi lỗi mạng nên có thể gửi 2 lần):
    // TextFinder tìm mã phiên ở cột J ngay trên server Google, không phải tải cả sheet về.
    const last = sheet.getLastRow();
    if (last > 1) {
      const hits = sheet.getRange(2, COL_SESSION, last - 1, 1)
        .createTextFinder(body.sessionId).matchEntireCell(true).findAll();
      for (const h of hits) {
        if (sheet.getRange(h.getRow(), COL_SECTION).getValue() === body.sectionName) {
          return json_({ ok: true, duplicate: true });
        }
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
    SpreadsheetApp.flush();     // ghi xong hẳn rồi mới nhả khoá
    return json_({ ok: true });
  } catch (ex) {
    return json_({ ok: false, error: String(ex), retry: true });
  } finally {
    lock.releaseLock();
  }
}

// GET /exec                 -> kiểm tra script còn chạy
// GET /exec?check=<runId>   -> (dùng cho load_test.py) đếm số dòng trong sheet LoadTest có mã phiên chứa runId
function doGet(e) {
  const runId = e && e.parameter && e.parameter.check;
  if (runId) {
    if (!/^LT-[A-Za-z0-9-]{6,40}$/.test(runId)) return json_({ ok: false, error: 'runId không hợp lệ' });
    const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(TEST_SHEET_NAME);
    if (!sh || sh.getLastRow() < 2) return json_({ ok: true, count: 0, distinct: 0 });
    const cells = sh.getRange(2, COL_SESSION, sh.getLastRow() - 1, 1).createTextFinder(runId).findAll();
    const keys = new Set(cells.map(c => c.getValue() + '|' + sh.getRange(c.getRow(), COL_SECTION).getValue()));
    return json_({ ok: true, count: cells.length, distinct: keys.size });
  }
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
  ['employeeId', 'cell', 'sectionName', 'wrongQuestions', 'sessionId'].forEach(k => {
    b[k] = b[k].trim().replace(/^[=+\-@]+/, '');
  });
  return null;
}

function getSheet_(name) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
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
