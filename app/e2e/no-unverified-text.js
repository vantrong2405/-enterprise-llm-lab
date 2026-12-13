// E2E: text the model writes must never reach the screen (or the network) before its source was checked.
// Run it in a real browser page of the app, e.g. with the Playwright MCP tool browser_evaluate, one scenario per page load:
//   open http://localhost:3100/#guard  (question the model invents an answer for) and evaluate this function
//   open http://localhost:3100/#good   (question it answers with a real source) and evaluate this function
// Returns { ok, checks: {name: bool}, details }. Needs the app running with a customer whose model invents something for GUARD_Q.
async () => {
  const scenario = location.hash.replace("#", "") || "guard";
  const GUARD_Q = "Công ty có hỗ trợ tiền thuê nhà cho nhân viên mới không?";
  const GOOD_Q = "Quy định bảo mật hiện nay yêu cầu đổi mật khẩu sau bao nhiêu ngày?";
  const question = scenario === "good" ? GOOD_Q : GUARD_Q;
  const checks = {}, details = {};

  // 1. the stream itself: only progress events before the single result
  const r = await fetch("/api/chat/stream", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ question }) });
  const reader = r.body.getReader(), dec = new TextDecoder();
  let raw = "";
  for (;;) { const { done, value } = await reader.read(); if (done) break; raw += dec.decode(value, { stream: true }); }
  const events = [...raw.matchAll(/^event: (.*)$/gm)].map((m) => m[1]);
  const resultAt = events.indexOf("result");
  const beforeResult = raw.slice(0, raw.indexOf("event: result"));
  checks.streamHasNoTokenEvents = !events.includes("token");
  checks.streamHasProgress = events.filter((e) => e === "progress").length > 3;
  checks.exactlyOneResult = events.filter((e) => e === "result").length === 1 && resultAt === events.length - 1;
  checks.noTextBeforeResult = !/"t":|\[md:|\[tbl:|\[db:|\[pdf:/.test(beforeResult);
  const result = JSON.parse(raw.match(/^event: result\ndata: (.*)$/m)[1]);
  details.guarded = !!result.guarded;

  // 2. the screen: sample the answer area every 25 ms from the click until the buttons appear
  const input = document.querySelector('input[aria-label="Câu hỏi"]');
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, question);
  input.dispatchEvent(new Event("input", { bubbles: true }));
  await new Promise((res) => setTimeout(res, 100));
  document.querySelector(".composer form button[type=submit]").click();
  const seen = [];
  let last = "";
  for (let i = 0; i < 1200; i++) {
    await new Promise((res) => setTimeout(res, 25));
    const a = document.querySelector(".a .ab");
    const txt = a ? a.innerText.replace(/\s+/g, " ").trim() : "";
    if (txt !== last) { seen.push(txt); last = txt; }
    if (document.querySelector(".a .act")) break;
  }
  const answerLike = (t) => t.replace(/Trợ lý.*?(giây|mô hình)\s*/, "");
  checks.progressIndicatorShown = seen.some((t) => /Đang tìm trong tài liệu và soạn/.test(t));
  checks.noRawSourceTagOnScreen = !seen.some((t) => /\[(md|tbl|db|pdf):/.test(t));
  if (scenario === "guard") {
    const fabricated = /không hỗ trợ tiền thuê|hỗ trợ tiền thuê nhà/i;
    checks.inventedTextNeverOnScreen = !seen.some((t) => fabricated.test(t) && !/chưa tìm thấy căn cứ/.test(t));
    checks.finalIsNoSourceMessage = /chưa tìm thấy căn cứ/.test(seen[seen.length - 1] || "");
    checks.resultWasGuarded = details.guarded === true;
  } else {
    checks.finalHasAnswerAndBadge = /120 ngày/.test(seen[seen.length - 1] || "") && !!document.querySelector(".a sup.cite");
    const typed = seen.filter((t) => /Mật khẩu/.test(t));
    checks.typedProgressivelyAfterCheck = typed.length >= 2; // the typing effect shows several growing states
  }
  // 3. the expandable process panel: collapsed by default, opens, shows measured steps, never shows the text of a blocked answer
  const panel = document.querySelector("details.trace:not(.live)");
  checks.processPanelExists = !!panel && !panel.open;
  if (panel) {
    panel.open = true;
    await new Promise((res) => setTimeout(res, 100));
    const ptxt = panel.innerText.replace(/\s+/g, " ");
    checks.panelHasMeasuredSteps = /Gửi cho mô hình/.test(ptxt) && /Mô hình viết \d+ từ/.test(ptxt) && /Kết luận/.test(ptxt) && /tốc độ [\d.]+ mảnh/.test(ptxt);
    if (scenario === "guard") checks.panelNeverShowsBlockedText = !/không hỗ trợ tiền thuê|hỗ trợ tiền thuê nhà/i.test(ptxt) && /Đã chặn/.test(ptxt) && /KHÔNG có trong kho/.test(ptxt);
    else {
      // the panel must tell the truth about the check: a real source is listed as present, and the conclusion matches the result of the number check
      // (an answer that also mentions the OLD value, which sits in another section, is shown but flagged "số liệu không khớp")
      checks.panelListsRealSource = /có trong kho/.test(ptxt) && !/KHÔNG có trong kho/.test(ptxt);
      const mismatch = /số liệu không khớp/.test(ptxt.split("Kết luận")[0]);
      checks.panelConclusionMatchesCheck = mismatch ? /Kết luận: Hiện câu trả lời, nhưng/.test(ptxt) : /Kết luận: Hiện câu trả lời kèm \d+ nguồn/.test(ptxt);
    }
    details.panel = ptxt.slice(0, 420);
  }
  details.screenStates = seen.length;
  details.final = (seen[seen.length - 1] || "").slice(0, 140);
  return { scenario, ok: Object.values(checks).every(Boolean), checks, details };
}
