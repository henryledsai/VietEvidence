let current = 4,
  mode = "BM25",
  query = "";
function tabs() {
  return [t("Tra cứu", "Search"), t("Kiểm định", "Evaluation")];
}
function fold(s) {
  return s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll("đ", "d");
}
function filterList() {
  query = $("search").value;
  elemList().forEach(
    (el) => (el.hidden = !fold(el.textContent).includes(fold(query))),
  );
}
const elemList = () => document.querySelectorAll("#cases button");
function view() {
  const r = D.rows[current],
    res = r[mode],
    m = M.methods[mode],
    doc = D.docs[res.cite];
  if (page)
    return (
      headingBlock(
        "Evaluation · 40 test",
        t("Chất lượng truy hồi", "Retrieval quality"),
        t(
          "30 câu có đáp án, 10 câu thiếu bằng chứng. Nhãn mô phỏng, chưa được người duyệt.",
          "30 answerable and 10 unanswerable. Synthetic labels awaiting review.",
        ),
      ) +
      box(
        t("So sánh chỉ số", "Benchmark"),
        table(
          [
            "Method",
            "Recall@5",
            "MRR@10",
            "Refusal P",
            "Refusal R",
            "Citation@1",
          ],
          Object.entries(M.methods).map(([k, v]) => [
            k,
            ...[
              "recall5",
              "mrr10",
              "refusal_precision",
              "refusal_recall",
              "citation_accuracy",
            ].map((i) => pct(v[i])),
          ]),
        ),
      ) +
      pair(
        box(
          t("Tỷ lệ trích đúng trên 30 câu", "Citation success on 30 queries"),
          Object.entries(M.methods)
            .map(([k, v]) =>
              bar(k, pct(v.citation_accuracy), v.citation_accuracy),
            )
            .join(""),
        ),
        box(
          t("Câu trả lời cần rà soát", "Cases to inspect"),
          '<div class="scroll">' +
            D.rows
              .map((a, i) =>
                a.split === "test" && a[mode].cite !== a.gold
                  ? `<button class="result" onclick="current=${i};page=0;query='';draw()">${esc(a.question)} ↗</button>`
                  : "",
              )
              .join("") +
            "</div>",
        ),
        "pair",
      )
    );
  return (
    headingBlock(
      t("Cửa hàng giả lập · 01/06/2025", "Fictional store · 01 Jun 2025"),
      t("Tra cứu chính sách", "Policy explorer"),
      t(
        "Phát lại 80 câu tiếng Việt đã đánh giá. Tìm tự do bằng Python trong kho mã.",
        "Replay of 80 Vietnamese questions. Free-form Python search in the repository.",
      ),
      Object.keys(M.methods)
        .map((k) => btn(k, "mode='" + k + "';draw()", mode === k))
        .join(""),
    ) +
    pair(
      box(
        t("Chọn câu hỏi", "Select a question"),
        `<input aria-label="Search" type="search" value="${esc(query)}" id="search" oninput="filterList()" placeholder="${t("Lọc câu hỏi, ví dụ: bảo hành", "Filter questions, e.g. bảo hành")}"><div id="cases" class="scroll">${D.rows.map((a, i) => `<button ${fold(a.question).includes(fold(query)) ? "" : "hidden"} class="result ${current === i ? "on" : ""}" onclick="current=${i};draw();document.querySelector('#cases .on').scrollIntoView({block:'nearest'})">${esc(a.question)}</button>`).join("")}</div>`,
      ),
      box(
        esc(r.question),
        "<p>" +
          mode +
          " · " +
          r.split +
          " · " +
          fmt(res.score, 4) +
          " / " +
          t("ngưỡng", "threshold") +
          " " +
          fmt(m.threshold, 4) +
          "</p>" +
          note(
            doc
              ? "<b>[" + doc.id + "]　" + doc.date + "</b><br>" + esc(doc.text)
              : t("Chưa đủ bằng chứng để trả lời.", "Insufficient evidence."),
          ) +
          "<p>" +
          t("Nhãn kỳ vọng", "Expected") +
          " · " +
          (r.gold || "∅") +
          "</p><br><h3>" +
          t("Ba đoạn gần nhất", "Top passages") +
          "</h3>" +
          res.top
            .slice(0, 3)
            .map(
              (k) =>
                '<div class="item"><b>' +
                k +
                "</b>　" +
                esc(D.docs[k].text) +
                "</div>",
            )
            .join("") +
          (r.draft && mode === "RRF" && r.valid_code
            ? note(
                "Qwen · " +
                  t("Bản nháp chưa duyệt", "Unreviewed draft") +
                  "<br>" +
                  t(
                    "Chỉ xem bản nháp trong reports/review.csv. Mã trích dẫn hợp lệ không đảm bảo nội dung đúng.",
                    "See reports/review.csv. Valid citations do not guarantee correct statements.",
                  ),
              )
            : ""),
      ),
      "pair",
    )
  );
}
