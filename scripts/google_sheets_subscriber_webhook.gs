/**
 * JC Invest Talks — Lead Magnet Email Subscriber Webhook (Google Apps Script)
 *
 * 設定步驟（約 2 分鐘完成）：
 * 1. 喺 Google Drive 嘅「YF Materials」資料夾入面打開您嘅 Google Sheet（JC_Invest_Talks_Subscribers）。
 * 2. 喺頂部選單按「擴充功能 (Extensions)」→「Apps Script」。
 * 3. 清空舊程式碼，將本檔案完整貼上並按儲存（Ctrl+S）。
 * 4. 按右上角「部署 (Deploy)」→「管理部署 (Manage deployments)」→ 點編輯（鉛筆圖示）→ 版本揀「新版本 (New version)」→ 按「部署」。
 *    （咁樣可以保留原本個 Web App URL，唔需要改 Vercel 設定！）
 * 5. 如希望自動由您嘅 Gmail 寄出歡迎電郵連下載連結，將下方 SEND_WELCOME_EMAIL 改為 true 即可。
 */

var HEADERS = ['Timestamp (HKT)', 'Email', 'Language', 'Source', 'Page URL', 'Name', 'Interest'];
var EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
var SEND_WELCOME_EMAIL = false;
var SITE_BASE_URL = 'https://jc-invest-talks-eight.vercel.app';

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

function sendWelcomeEmail(email, name, lang) {
  var pdfUrl = SITE_BASE_URL + '/guide.pdf';
  var printUrl = SITE_BASE_URL + '/guide';
  var greeting = name ? name : '';
  var subject = '';
  var body = '';

  if (lang === 'en') {
    subject = 'Your Complimentary Copy: JC Invest Talks 4 Core Pillars × 8 Buy-Side Checklist';
    body =
      (greeting ? 'Dear ' + greeting + ',\n\n' : 'Hello,\n\n') +
      'Thank you for subscribing to JC Invest Talks.\n\n' +
      'Download your complimentary PDF checklist:\n' +
      pdfUrl + '\n\n' +
      'Open the full Trilingual A4 Printable Edition:\n' +
      printUrl + '\n\n' +
      'Disclaimer: The information on this website, page, or channel is provided for general reference and market education purposes only. It does not constitute legal, tax, or investment advice, nor does it constitute an invitation, offer, recommendation, or solicitation to any person to acquire, purchase, or subscribe for any securities mentioned herein. Past performance is not indicative of future results. Investing involves risk; please consult an independent professional advisor before making any financial or structuring decisions.\n\n' +
      'Best regards,\nJC Invest Talks';
  } else if (lang === 'zh-cn') {
    subject = '您的《JC 财策室：4大核心投资理念 × 8大买方检视清单》已送达';
    body =
      (greeting ? greeting + ' 您好：\n\n' : '您好：\n\n') +
      '感谢订阅 JC 财策室 (JC Invest Talks)。\n\n' +
      '直接下载 PDF 检视表：\n' +
      pdfUrl + '\n\n' +
      '在线打开三语对照 A4 打印版：\n' +
      printUrl + '\n\n' +
      '免责声明：本网站／专页／频道上之资讯仅供一般参考及市场教育用途。其并不构成任何法律、税务或投资意见，亦不构成对任何人士发出进行当中所述之任何证券购入、购买或认购之邀请、要约、建议或招揽。过往表现并非未来业绩之指标，投资涉及风险，作出任何财务或架构决定前，请咨询独立专业顾问。\n\n' +
      '祝 投资稳健，\nJC 财策室 ｜ JC Invest Talks';
  } else {
    subject = '您的《JC 財策室：4大核心投資理念 × 8大買方檢視清單》已送達';
    body =
      (greeting ? greeting + ' 您好：\n\n' : '您好：\n\n') +
      '感謝訂閱 JC 財策室 (JC Invest Talks)。\n\n' +
      '直接下載 PDF 檢視表：\n' +
      pdfUrl + '\n\n' +
      '線上開啟三語對照 A4 列印版：\n' +
      printUrl + '\n\n' +
      '免責聲明：本網站／專頁／頻道上之資訊僅供一般參考及市場教育用途。其並不構成任何法律、稅務或投資意見，亦不構成對任何人士發出進行當中所述之任何證券購入、購買或認購之邀請、要約、建議或招攬。過往表現並非未來業績之指標，投資涉及風險，作出任何財務或架構決定前，請諮詢獨立專業顧問。\n\n' +
      '祝 投資穩健，\nJC 財策室 ｜ JC Invest Talks';
  }

  MailApp.sendEmail({
    to: email,
    subject: subject,
    body: body,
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
    var name = String(payload.name || '').trim();
    var interest = String(payload.interest || '').trim();

    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getActiveSheet();

    // Auto-create or extend header row (backward-compatible Columns A-E + new F-G)
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(HEADERS);
      sheet.setFrozenRows(1);
    } else if (sheet.getLastColumn() < HEADERS.length) {
      sheet.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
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
    sheet.appendRow([hktTime, email, lang, source, pageUrl, name, interest]);

    if (SEND_WELCOME_EMAIL) {
      try {
        sendWelcomeEmail(email, name, lang);
      } catch (_) {}
    }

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
