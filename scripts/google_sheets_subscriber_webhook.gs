/**
 * JC Invest Talks — Lead Magnet Email Subscriber Webhook (Google Apps Script)
 *
 * 設定步驟（約 2 分鐘完成）：
 * 1. 喺 Google Drive 嘅「YF materials」資料夾入面建立一個新嘅 Google Sheet（例如命名為：JC Invest Talks Subscribers）。
 * 2. 喺 Google Sheet 頂部選單按「擴充功能 (Extensions)」→「Apps Script」。
 * 3. 清空預設程式碼，將本檔案完整貼上並按儲存（Ctrl+S）。
 * 4. 按右上角「部署 (Deploy)」→「新增部署 (New deployment)」→ 類型揀「網頁應用程式 (Web app)」。
 *    - 執行身分 (Execute as)：我 (Me)
 *    - 誰可以存取 (Who has access)：所有人 (Anyone)
 * 5. 按「部署」並授權後，複製產生嘅 Web App URL（https://script.google.com/macros/s/.../exec）。
 * 6. 將該 URL 加入 Vercel 專案環境變數：
 *    Key:   PUBLIC_SUBSCRIBE_WEBHOOK_URL
 *    Value: https://script.google.com/macros/s/.../exec
 *    然後重新部署（Redeploy）即可生效！
 */

var HEADERS = ['Timestamp (HKT)', 'Email', 'Language', 'Source', 'Page URL'];
var EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

function jsonResponse(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload)).setMimeType(
    ContentService.MimeType.JSON
  );
}

function doGet() {
  return jsonResponse({
    status: 'ok',
    service: 'jc-invest-talks-subscriber-webhook',
  });
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);

    var payload = {};
    if (e && e.postData && e.postData.contents) {
      try {
        payload = JSON.parse(e.postData.contents);
      } catch (_) {
        payload = (e && e.parameter) || {};
      }
    } else if (e && e.parameter) {
      payload = e.parameter;
    }

    var email = String(payload.email || '').trim().toLowerCase();
    if (!EMAIL_REGEX.test(email)) {
      return jsonResponse({ status: 'error', message: 'invalid_email' });
    }

    var lang = String(payload.lang || 'zh-hk').trim();
    var source = String(payload.source || 'jc-invest-talks-guide').trim();
    var pageUrl = String(payload.pageUrl || '').trim();

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getActiveSheet();

    // Auto-create header row if sheet is empty
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(HEADERS);
      sheet.setFrozenRows(1);
    }

    // Deduplicate against Column B (Email)
    var lastRow = sheet.getLastRow();
    if (lastRow > 1) {
      var existing = sheet.getRange(2, 2, lastRow - 1, 1).getValues();
      for (var i = 0; i < existing.length; i++) {
        if (String(existing[i][0] || '').trim().toLowerCase() === email) {
          return jsonResponse({ status: 'duplicate', email: email });
        }
      }
    }

    var hktTime = Utilities.formatDate(new Date(), 'Asia/Hong_Kong', 'yyyy-MM-dd HH:mm:ss');
    sheet.appendRow([hktTime, email, lang, source, pageUrl]);

    return jsonResponse({
      status: 'ok',
      email: email,
      timestamp_hkt: hktTime,
    });
  } catch (err) {
    return jsonResponse({
      status: 'error',
      message: String(err && err.message ? err.message : err),
    });
  } finally {
    try {
      lock.releaseLock();
    } catch (_) {}
  }
}
