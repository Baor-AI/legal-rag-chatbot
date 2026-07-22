import { useState } from "react";

const QUESTIONS = [
  "Doanh nghiệp nhỏ và vừa phải đáp ứng điều kiện nào để được hỗ trợ theo Luật Hỗ trợ doanh nghiệp nhỏ và vừa?",
  "Thời hạn cấp Giấy chứng nhận đăng ký doanh nghiệp là bao lâu theo Luật Doanh nghiệp 2020?",
  "Người lao động được làm thêm tối đa bao nhiêu giờ mỗi tháng và mức lương làm thêm giờ là bao nhiêu?",
  "Thuế suất thuế thu nhập doanh nghiệp là bao nhiêu và có những ưu đãi thuế nào?",
  "Điều kiện và thủ tục giải thể doanh nghiệp theo Luật Doanh nghiệp 2020 là gì?",
];

const CORPUS = {
  "04/2017/QH14": {
    name: "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
    articles: {
      "Điều 4":
        "Tiêu chí xác định DNNVV: Số lao động tham gia BHXH bình quân năm không quá 200 người VÀ đáp ứng một trong hai tiêu chí: tổng nguồn vốn không quá 100 tỷ đồng HOẶC tổng doanh thu của năm trước liền kề không quá 300 tỷ đồng.",
      "Điều 5":
        "Điều kiện được hỗ trợ: (1) Được thành lập, tổ chức và hoạt động theo quy định pháp luật về doanh nghiệp; (2) Đáp ứng tiêu chí DNNVV tại Điều 4; (3) Không có nợ thuế quá hạn trên 6 tháng; (4) Đáp ứng điều kiện cụ thể của từng nội dung hỗ trợ và thực hiện đầy đủ nghĩa vụ theo Luật này và pháp luật có liên quan.",
      "Điều 10":
        "Hỗ trợ tín dụng: DNNVV được hỗ trợ tiếp cận tín dụng qua Quỹ bảo lãnh tín dụng, hỗ trợ lãi suất vay vốn ngân hàng thương mại theo chương trình của Chính phủ.",
      "Điều 14":
        "Hỗ trợ mặt bằng sản xuất: UBND tỉnh tạo điều kiện để DNNVV thuê đất, mặt bằng trong khu, cụm công nghiệp với giá ưu đãi.",
      "Điều 22":
        "Hỗ trợ phát triển nguồn nhân lực: Nhà nước hỗ trợ chi phí đào tạo, bồi dưỡng kỹ năng quản trị và chuyên môn cho lao động trong DNNVV.",
    },
  },
  "80/2021/NĐ-CP": {
    name: "Nghị định 80/2021/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
    articles: {
      "Điều 4":
        "DNNVV trong nông nghiệp, lâm nghiệp, thủy sản; công nghiệp và xây dựng: Siêu nhỏ ≤10 lao động, doanh thu ≤3 tỷ; Nhỏ ≤100 lao động, doanh thu ≤50 tỷ; Vừa ≤200 lao động, doanh thu ≤200 tỷ đồng.",
      "Điều 5":
        "DNNVV trong lĩnh vực thương mại và dịch vụ: Siêu nhỏ ≤10 lao động, doanh thu ≤10 tỷ; Nhỏ ≤50 lao động, doanh thu ≤100 tỷ; Vừa ≤100 lao động, doanh thu ≤300 tỷ đồng.",
      "Điều 19":
        "Hỗ trợ lãi suất 2%/năm đối với khoản vay tại ngân hàng thương mại theo chương trình hỗ trợ DNNVV của Chính phủ.",
    },
  },
  "59/2020/QH14": {
    name: "Luật 59/2020/QH14 Luật Doanh nghiệp",
    articles: {
      "Điều 7":
        "Quyền của doanh nghiệp: Tự do kinh doanh ngành nghề pháp luật không cấm; lựa chọn hình thức, phương thức huy động vốn; ký kết hợp đồng; tuyển dụng, thuê và sử dụng lao động.",
      "Điều 8":
        "Nghĩa vụ của doanh nghiệp: Nộp thuế đầy đủ, đúng thời hạn; đảm bảo quyền lợi người lao động theo quy định pháp luật; bảo vệ môi trường; đăng ký thay đổi nội dung đăng ký doanh nghiệp.",
      "Điều 22":
        "Hồ sơ đăng ký thành lập doanh nghiệp: Giấy đề nghị đăng ký doanh nghiệp; Điều lệ công ty (đối với công ty); Danh sách thành viên hoặc cổ đông sáng lập; Bản sao hợp lệ giấy tờ pháp lý cá nhân của người đại diện theo pháp luật.",
      "Điều 24":
        "Thời hạn cấp Giấy chứng nhận đăng ký doanh nghiệp: 03 ngày làm việc kể từ ngày nhận đủ hồ sơ hợp lệ. Trường hợp từ chối cấp phải thông báo bằng văn bản nêu rõ lý do và cơ sở pháp lý.",
      "Điều 34":
        "Thay đổi nội dung đăng ký: Doanh nghiệp phải thông báo với cơ quan đăng ký kinh doanh trong 10 ngày kể từ ngày có quyết định thay đổi.",
      "Điều 165":
        "Điều kiện giải thể doanh nghiệp: (1) Hết thời hạn hoạt động đã định trong Điều lệ mà không có quyết định gia hạn; (2) Theo quyết định của chủ sở hữu/HĐTV/ĐHĐCĐ; (3) Không còn đủ số lượng thành viên tối thiểu theo quy định trong 06 tháng liên tục; (4) Bị thu hồi Giấy chứng nhận đăng ký doanh nghiệp. Điều kiện tiên quyết: doanh nghiệp phải thanh toán hết các khoản nợ và nghĩa vụ tài sản khác.",
      "Điều 208":
        "Thủ tục giải thể: Thông qua quyết định giải thể → Công bố quyết định và thông báo cho các chủ nợ, người có quyền, nghĩa vụ và lợi ích liên quan → Thanh lý tài sản và thanh toán các khoản nợ → Nộp hồ sơ giải thể cho cơ quan đăng ký kinh doanh.",
    },
  },
  "45/2019/QH14": {
    name: "Luật 45/2019/QH14 Bộ luật Lao động",
    articles: {
      "Điều 13":
        "Hợp đồng lao động là sự thỏa thuận giữa người lao động và người sử dụng lao động về việc làm có trả công, tiền lương, điều kiện lao động, quyền và nghĩa vụ của mỗi bên trong quan hệ lao động.",
      "Điều 20":
        "Loại hợp đồng lao động: HĐLĐ không xác định thời hạn và HĐLĐ xác định thời hạn từ 01 tháng đến 36 tháng. Sau 02 lần ký HĐLĐ xác định thời hạn, lần ký tiếp theo phải là HĐLĐ không xác định thời hạn.",
      "Điều 90":
        "Tiền lương: Người sử dụng lao động phải trả lương đầy đủ, đúng thời hạn; không được trả thấp hơn mức lương tối thiểu vùng do Chính phủ quy định.",
      "Điều 105":
        "Thời giờ làm việc bình thường: Không quá 08 giờ trong 01 ngày và không quá 48 giờ trong 01 tuần. Người sử dụng lao động có thể quy định thời giờ làm việc theo ngày hoặc tuần.",
      "Điều 107":
        "Làm thêm giờ: Không quá 50% số giờ làm việc bình thường trong 01 ngày; không quá 40 giờ trong 01 tháng; không quá 200 giờ trong 01 năm (trường hợp đặc biệt không quá 300 giờ/năm). Tiền lương làm thêm giờ: ngày thường ≥150%, ngày nghỉ ≥200%, ngày lễ Tết ≥300% so với tiền lương giờ thực trả.",
      "Điều 139":
        "Chế độ thai sản: Lao động nữ được nghỉ trước và sau khi sinh con là 06 tháng. Sinh đôi trở lên, kể từ con thứ hai, mỗi con được nghỉ thêm 01 tháng.",
    },
  },
  "14/2008/QH12": {
    name: "Luật 14/2008/QH12 Luật Thuế thu nhập doanh nghiệp",
    articles: {
      "Điều 10":
        "Thuế suất thuế TNDN: Thuế suất chuẩn là 20% áp dụng cho tất cả doanh nghiệp. Doanh nghiệp hoạt động thăm dò, khai thác dầu mỏ, khí đốt và tài nguyên quý hiếm áp dụng thuế suất từ 32% đến 50%.",
      "Điều 13":
        "Thuế suất ưu đãi: 10% trong thời gian 15 năm đối với dự án đầu tư tại địa bàn KTXH đặc biệt khó khăn, khu kinh tế, khu CNC; 15% áp dụng cho lĩnh vực giáo dục - đào tạo, y tế, văn hóa, thể thao, môi trường.",
      "Điều 14":
        "Miễn, giảm thuế: Miễn thuế 04 năm và giảm 50% số thuế phải nộp trong 09 năm tiếp theo đối với dự án ưu đãi đặc biệt. Miễn thuế 02 năm và giảm 50% trong 04 năm tiếp theo đối với dự án khuyến khích đầu tư.",
    },
  },
};

function buildCorpusText() {
  return Object.entries(CORPUS)
    .map(([id, doc]) => {
      const arts = Object.entries(doc.articles)
        .map(([a, c]) => `  ${a}: ${c}`)
        .join("\n");
      return `[${id}] ${doc.name}\n${arts}`;
    })
    .join("\n\n");
}

const SYSTEM_PROMPT = `Bạn là hệ thống AI pháp lý cho doanh nghiệp SME Việt Nam (Legal IR + QA).
Nhiệm vụ: Từ câu hỏi pháp lý, xác định điều luật liên quan trong kho dữ liệu và tạo câu trả lời đầy đủ, chính xác.

KHO DỮ LIỆU PHÁP LUẬT:
${buildCorpusText()}

Trả về ĐÚNG JSON sau (không có text bên ngoài, không markdown):
{"answer":"Câu trả lời đầy đủ bằng tiếng Việt, trích dẫn cụ thể theo Điều X Luật Y...","relevant_docs":["mã|tên văn bản đầy đủ"],"relevant_articles":["mã|tên văn bản đầy đủ|Điều X"]}

Quy tắc bắt buộc:
- CHỈ sử dụng điều luật có trong kho dữ liệu, không bịa thêm
- Tên văn bản theo công thức: Loại văn bản + Mã + Trích yếu (ví dụ: "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa")
- Câu trả lời rõ ràng, có cấu trúc, đầy đủ thông tin
- relevant_articles chỉ gồm những điều TRỰC TIẾP liên quan đến câu hỏi`;

export default function LegalQADemo() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState("answer");

  const handleSubmit = async () => {
    if (!question.trim() || loading) return;
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const resp = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          model: "claude-sonnet-4-6",
          max_tokens: 1000,
          system: SYSTEM_PROMPT,
          messages: [{ role: "user", content: "Câu hỏi: " + question }],
        }),
      });
      const data = await resp.json();
      const text = data.content[0].text;
      const parsed = JSON.parse(text.replace(/```json\n?|\n?```/g, "").trim());
      setResult(parsed);
      setActiveTab("answer");
    } catch (e) {
      setError("Lỗi xử lý: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const downloadJSON = () => {
    if (!result) return;
    const submission = [
      {
        id: 1,
        question,
        answer: result.answer,
        relevant_docs: result.relevant_docs,
        relevant_articles: result.relevant_articles,
      },
    ];
    const blob = new Blob([JSON.stringify(submission, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "results.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const tabStyle = (tab) => ({
    padding: "6px 14px",
    borderRadius: 8,
    border: activeTab === tab ? "1.5px solid #2563eb" : "1px solid #d1d5db",
    background: activeTab === tab ? "#eff6ff" : "white",
    color: activeTab === tab ? "#1d4ed8" : "#6b7280",
    cursor: "pointer",
    fontSize: 13,
    fontWeight: activeTab === tab ? 500 : 400,
  });

  const submission = result
    ? [
        {
          id: 1,
          question,
          answer: result.answer,
          relevant_docs: result.relevant_docs,
          relevant_articles: result.relevant_articles,
        },
      ]
    : null;

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#f8fafc",
        fontFamily:
          "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif",
        color: "#0f172a",
      }}
    >
      <div style={{ maxWidth: 800, margin: "0 auto", padding: "32px 20px" }}>
        {/* Header */}
        <div style={{ marginBottom: 28 }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
              marginBottom: 6,
            }}
          >
            <span style={{ fontSize: 24 }}>⚖️</span>
            <h1
              style={{
                fontSize: 22,
                fontWeight: 600,
                margin: 0,
                color: "#0f172a",
              }}
            >
              Trợ Lý Pháp Lý AI cho SME
            </h1>
          </div>
          <p style={{ fontSize: 14, color: "#64748b", margin: 0 }}>
            Vietnamese Legal IR & QA · Corpus: 5 văn bản · 25 điều luật ·
            Output theo format cuộc thi
          </p>
        </div>

        {/* Input Card */}
        <div
          style={{
            background: "white",
            borderRadius: 12,
            border: "1px solid #e2e8f0",
            padding: "20px 24px",
            marginBottom: 16,
            boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
          }}
        >
          <label
            style={{
              fontSize: 13,
              fontWeight: 500,
              color: "#374151",
              display: "block",
              marginBottom: 8,
            }}
          >
            Câu hỏi pháp lý
          </label>
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && e.metaKey) handleSubmit();
            }}
            placeholder="Ví dụ: Doanh nghiệp nhỏ và vừa cần đáp ứng điều kiện gì để được hỗ trợ?"
            rows={3}
            style={{
              width: "100%",
              resize: "none",
              fontSize: 14,
              padding: "10px 12px",
              border: "1px solid #e2e8f0",
              borderRadius: 8,
              background: "#f8fafc",
              color: "#0f172a",
              boxSizing: "border-box",
              outline: "none",
              lineHeight: 1.6,
            }}
          />

          {/* Sample chips */}
          <div
            style={{
              margin: "12px 0",
              display: "flex",
              flexWrap: "wrap",
              gap: 6,
              alignItems: "center",
            }}
          >
            <span style={{ fontSize: 12, color: "#94a3b8" }}>Thử:</span>
            {[
              "Điều kiện hỗ trợ DNNVV",
              "Thời hạn cấp GCNĐKDN",
              "Giờ làm thêm tối đa",
              "Thuế suất TNDN",
              "Giải thể doanh nghiệp",
            ].map((label, i) => (
              <button
                key={i}
                onClick={() => setQuestion(QUESTIONS[i])}
                style={{
                  fontSize: 12,
                  padding: "3px 10px",
                  borderRadius: 6,
                  border: "1px solid #e2e8f0",
                  color: "#64748b",
                  background: "white",
                  cursor: "pointer",
                }}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            onClick={handleSubmit}
            disabled={loading || !question.trim()}
            style={{
              background: loading || !question.trim() ? "#94a3b8" : "#1d4ed8",
              color: "white",
              border: "none",
              borderRadius: 8,
              padding: "9px 20px",
              fontSize: 14,
              fontWeight: 500,
              cursor: loading || !question.trim() ? "not-allowed" : "pointer",
            }}
          >
            {loading ? "Đang tra cứu..." : "🔍 Tra cứu pháp luật"}
          </button>
        </div>

        {/* Error */}
        {error && (
          <div
            style={{
              background: "#fef2f2",
              border: "1px solid #fecaca",
              borderRadius: 8,
              padding: "12px 16px",
              marginBottom: 16,
              fontSize: 13,
              color: "#b91c1c",
            }}
          >
            ⚠️ {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div>
            {/* Metric cards */}
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(3, 1fr)",
                gap: 12,
                marginBottom: 16,
              }}
            >
              {[
                {
                  label: "Văn bản tìm được",
                  value: result.relevant_docs.length,
                  color: "#2563eb",
                },
                {
                  label: "Điều luật trích dẫn",
                  value: result.relevant_articles.length,
                  color: "#059669",
                },
                {
                  label: "Căn cứ pháp lý",
                  value:
                    result.relevant_articles.length > 0
                      ? "✓ Có căn cứ"
                      : "⚠ Kiểm tra",
                  color:
                    result.relevant_articles.length > 0 ? "#059669" : "#d97706",
                },
              ].map((m, i) => (
                <div
                  key={i}
                  style={{
                    background: "white",
                    border: "1px solid #e2e8f0",
                    borderRadius: 10,
                    padding: "14px 16px",
                    boxShadow: "0 1px 3px rgba(0,0,0,0.04)",
                  }}
                >
                  <p
                    style={{
                      fontSize: 12,
                      color: "#64748b",
                      margin: "0 0 4px",
                    }}
                  >
                    {m.label}
                  </p>
                  <p
                    style={{
                      fontSize: typeof m.value === "number" ? 26 : 14,
                      fontWeight: 600,
                      color: m.color,
                      margin: 0,
                    }}
                  >
                    {m.value}
                  </p>
                </div>
              ))}
            </div>

            {/* Result Card */}
            <div
              style={{
                background: "white",
                borderRadius: 12,
                border: "1px solid #e2e8f0",
                boxShadow: "0 1px 3px rgba(0,0,0,0.05)",
                overflow: "hidden",
              }}
            >
              {/* Tabs */}
              <div
                style={{
                  display: "flex",
                  gap: 8,
                  padding: "14px 20px",
                  borderBottom: "1px solid #f1f5f9",
                  background: "#f8fafc",
                }}
              >
                <button
                  style={tabStyle("answer")}
                  onClick={() => setActiveTab("answer")}
                >
                  📋 Câu trả lời
                </button>
                <button
                  style={tabStyle("citations")}
                  onClick={() => setActiveTab("citations")}
                >
                  ⚖️ Điều luật
                </button>
                <button
                  style={tabStyle("json")}
                  onClick={() => setActiveTab("json")}
                >
                  {"{ }"} JSON
                </button>
                {activeTab === "json" && (
                  <button
                    onClick={downloadJSON}
                    style={{
                      marginLeft: "auto",
                      padding: "6px 14px",
                      borderRadius: 8,
                      border: "1px solid #bbf7d0",
                      background: "#f0fdf4",
                      color: "#15803d",
                      cursor: "pointer",
                      fontSize: 13,
                    }}
                  >
                    ⬇ Tải results.json
                  </button>
                )}
              </div>

              <div style={{ padding: "20px 24px" }}>
                {/* Answer tab */}
                {activeTab === "answer" && (
                  <div>
                    <div
                      style={{
                        borderLeft: "3px solid #2563eb",
                        paddingLeft: 16,
                        marginBottom: 16,
                      }}
                    >
                      <p
                        style={{
                          fontSize: 14,
                          lineHeight: 1.8,
                          color: "#1e293b",
                          margin: 0,
                        }}
                      >
                        {result.answer}
                      </p>
                    </div>
                    <div
                      style={{
                        background: "#fffbeb",
                        border: "1px solid #fde68a",
                        borderRadius: 8,
                        padding: "8px 12px",
                      }}
                    >
                      <p
                        style={{
                          fontSize: 12,
                          color: "#92400e",
                          margin: 0,
                          lineHeight: 1.5,
                        }}
                      >
                        ⚠️ Demo sử dụng Claude API. Trong cuộc thi thực tế, sử
                        dụng mô hình open-source ≤14B tham số, phát hành trước
                        01/03/2026 (Qwen2.5-7B, Llama-3.1-8B, Gemma-2-9B...).
                      </p>
                    </div>
                  </div>
                )}

                {/* Citations tab */}
                {activeTab === "citations" && (
                  <div>
                    <p
                      style={{
                        fontSize: 13,
                        fontWeight: 500,
                        color: "#64748b",
                        margin: "0 0 10px",
                      }}
                    >
                      Văn bản pháp luật liên quan
                    </p>
                    {result.relevant_docs.map((doc, i) => (
                      <div
                        key={i}
                        style={{
                          background: "#eff6ff",
                          border: "1px solid #bfdbfe",
                          borderRadius: 8,
                          padding: "9px 14px",
                          marginBottom: 6,
                          fontSize: 13,
                          color: "#1e40af",
                        }}
                      >
                        📄 {doc}
                      </div>
                    ))}
                    <p
                      style={{
                        fontSize: 13,
                        fontWeight: 500,
                        color: "#64748b",
                        margin: "16px 0 10px",
                      }}
                    >
                      Điều luật cụ thể được trích dẫn
                    </p>
                    {result.relevant_articles.map((art, i) => (
                      <div
                        key={i}
                        style={{
                          background: "#f0fdf4",
                          border: "1px solid #bbf7d0",
                          borderRadius: 8,
                          padding: "9px 14px",
                          marginBottom: 6,
                          fontSize: 13,
                          color: "#166534",
                          fontFamily: "monospace",
                        }}
                      >
                        ⚖️ {art}
                      </div>
                    ))}
                  </div>
                )}

                {/* JSON tab */}
                {activeTab === "json" && (
                  <pre
                    style={{
                      background: "#0f172a",
                      borderRadius: 8,
                      padding: 16,
                      fontSize: 12,
                      color: "#86efac",
                      overflow: "auto",
                      maxHeight: 400,
                      lineHeight: 1.6,
                      margin: 0,
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {JSON.stringify(submission, null, 2)}
                  </pre>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
