import { useState } from "react";

const QUESTIONS = [
  "Doanh nghiệp nhỏ và vừa được xác định theo tiêu chí nào và được hỗ trợ những gì?",
  "Thời hạn cấp Giấy chứng nhận đăng ký doanh nghiệp là bao lâu theo Luật Doanh nghiệp 2020?",
  "Thời gian thử việc tối đa là bao lâu và lương thử việc tính thế nào?",
  "Thuế suất thuế thu nhập doanh nghiệp theo Luật 67/2025/QH15 là bao nhiêu và có những ưu đãi nào?",
  "Điều kiện và thủ tục giải thể doanh nghiệp theo Luật Doanh nghiệp 2020 là gì?",
];

// Nguyên văn trích từ data/corpus.json (nguồn: vbpl.vn qua
// huggingface.co/datasets/th1nhng0/vietnamese-legal-documents, CC BY 4.0).
const CORPUS = {
  "04/2017/QH14": {
    "name": "Luật 04/2017/QH14 Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
    "articles": {
      "Điều 4": "Tiêu chí xác định doanh nghiệp nhỏ và vừa\n1. Doanh nghiệp nhỏ và vừa bao gồm doanh nghiệp siêu nhỏ, doanh nghiệp nhỏ và doanh nghiệp vừa, có số lao động tham gia bảo hiểm xã hội bình quân năm không quá 200 người và đáp ứng một trong hai tiêu chí sau đây:\na) Tổng nguồn vốn không quá 100 tỷ đồng;\nb) Tổng doanh thu của năm trước liền kề không quá 300 tỷ đồng.\n2. Doanh nghiệp siêu nhỏ, doanh nghiệp nhỏ và doanh nghiệp vừa được xác định theo lĩnh vực nông nghiệp, lâm nghiệp, thủy sản; công nghiệp và xây dựng; thương mại và dịch vụ.\n3. Chính phủ quy định chi tiết Điều này.",
      "Điều 5": "Nguyên tắc hỗ trợ doanh nghiệp nhỏ và vừa\n1. Việc hỗ trợ doanh nghiệp nhỏ và vừa phải tôn trọng quy luật thị trường, phù hợp với điều ước quốc tế mà nước Cộng hòa xã hội chủ nghĩa Việt Nam là thành viên.\n2. Bảo đảm công khai, minh bạch về nội dung, đối tượng, trình tự, thủ tục, nguồn lực, mức hỗ trợ và kết quả thực hiện.\n3. Nhà nước hỗ trợ doanh nghiệp nhỏ và vừa có trọng tâm, có thời hạn, phù hợp với mục tiêu hỗ trợ và khả năng cân đối nguồn lực.\n4. Việc hỗ trợ doanh nghiệp nhỏ và vừa sử dụng nguồn lực ngoài Nhà nước do các tổ chức, cá nhân tài trợ được thực hiện theo quy định của tổ chức, cá nhân đó nhưng không được trái quy định của pháp luật.\n5. Trường hợp doanh nghiệp nhỏ và vừa đồng thời đáp ứng điều kiện của các mức hỗ trợ khác nhau trong cùng một nội dung hỗ trợ theo quy định của Luật này và quy định khác của pháp luật có liên quan thì doanh nghiệp được lựa chọn mức hỗ trợ có lợi nhất.\nTrường hợp nhiều doanh nghiệp nhỏ và vừa cùng đáp ứng điều kiện hỗ trợ theo quy định của Luật này thì ưu tiên lựa chọn doanh nghiệp nhỏ và vừa do phụ nữ làm chủ, doanh nghiệp nhỏ và vừa sử dụng nhiều lao động nữ hơn.\n6. Doanh nghiệp nhỏ và vừa được nhận hỗ trợ khi đã thực hiện đầy đủ quy định của Luật này và quy định khác của pháp luật có liên quan.",
      "Điều 8": "Hỗ trợ tiếp cận tín dụng\n1. Trong từng thời kỳ, Chính phủ quyết định chính sách hỗ trợ tổ chức tín dụng tăng dư nợ cho vay đối với doanh nghiệp nhỏ và vừa; khuyến khích tổ chức tín dụng cho vay đối với doanh nghiệp nhỏ và vừa dựa trên xếp hạng tín nhiệm doanh nghiệp và biện pháp phù hợp khác; khuyến khích thành lập tổ chức tư vấn độc lập để xếp hạng tín nhiệm doanh nghiệp nhỏ và vừa.\n2. Doanh nghiệp nhỏ và vừa được cơ quan, tổ chức, cá nhân hỗ trợ xây dựng phương án sản xuất, kinh doanh khả thi, tăng cường năng lực quản trị, kỹ năng quản lý, minh bạch hóa tài chính của doanh nghiệp để nâng cao khả năng tiếp cận tín dụng.\n3. Doanh nghiệp nhỏ và vừa được cấp bảo lãnh tín dụng tại Quỹ bảo lãnh tín dụng doanh nghiệp nhỏ và vừa theo quy định tại Điều 9 của Luật này.",
      "Điều 10": "Hỗ trợ thuế, kế toán\n1. Doanh nghiệp nhỏ và vừa được áp dụng có thời hạn mức thuế suất thuế thu nhập doanh nghiệp thấp hơn mức thuế suất thông thường áp dụng cho doanh nghiệp theo quy định của pháp luật về thuế thu nhập doanh nghiệp.\n2. Doanh nghiệp siêu nhỏ được áp dụng các thủ tục hành chính thuế và chế độ kế toán đơn giản theo quy định của pháp luật về thuế, kế toán.",
      "Điều 11": "Hỗ trợ mặt bằng sản xuất\n1. Căn cứ vào điều kiện quỹ đất thực tế tại địa phương, Ủy ban nhân dân cấp tỉnh trình Hội đồng nhân dân cùng cấp quyết định bố trí quỹ đất để hình thành, phát triển cụm công nghiệp; khu chế biến nông sản, lâm sản, thủy sản, hải sản tập trung cho doanh nghiệp nhỏ và vừa phù hợp với quy hoạch sử dụng đất đã được phê duyệt.\n2. Căn cứ vào điều kiện ngân sách địa phương, Ủy ban nhân dân cấp tỉnh trình Hội đồng nhân dân cùng cấp quyết định hỗ trợ giá thuê mặt bằng cho doanh nghiệp nhỏ và vừa tại các khu công nghiệp, khu công nghệ cao, cụm công nghiệp trên địa bàn. Thời gian hỗ trợ tối đa là 05 năm kể từ ngày ký hợp đồng thuê mặt bằng.\n3. Việc hỗ trợ giá thuê mặt bằng cho doanh nghiệp nhỏ và vừa quy định tại khoản 2 Điều này được thực hiện thông qua việc bù giá cho nhà đầu tư hạ tầng khu công nghiệp, khu công nghệ cao, cụm công nghiệp để giảm giá cho thuê mặt bằng đối với doanh nghiệp nhỏ và vừa.\nSố tiền bù giá được trừ vào số tiền thuê đất hoặc được hỗ trợ từ ngân sách địa phương.\n4. Việc hỗ trợ mặt bằng sản xuất quy định tại Điều này không áp dụng đối với doanh nghiệp nhỏ và vừa có vốn đầu tư nước ngoài, doanh nghiệp nhỏ và vừa có vốn nhà nước.",
      "Điều 14": "Hỗ trợ thông tin, tư vấn và pháp lý\n1. Các thông tin sau đây được công bố trên Cổng thông tin quốc gia hỗ trợ doanh nghiệp nhỏ và vừa, trang thông tin điện tử của các Bộ, cơ quan ngang Bộ, Ủy ban nhân dân cấp tỉnh, tổ chức xã hội, tổ chức xã hội - nghề nghiệp:\na) Thông tin về kế hoạch, chương trình, dự án, hoạt động hỗ trợ doanh nghiệp nhỏ và vừa;\nb) Thông tin chỉ dẫn kinh doanh; thông tin về tín dụng, thị trường, sản phẩm, công nghệ, ươm tạo doanh nghiệp;\nc) Các thông tin khác theo nhu cầu của doanh nghiệp phù hợp với quy định của pháp luật.\n2. Các Bộ, cơ quan ngang Bộ, trong phạm vi nhiệm vụ, quyền hạn của mình, xây dựng mạng lưới tổ chức, cá nhân cung cấp dịch vụ tư vấn cho doanh nghiệp nhỏ và vừa (sau đây gọi là mạng lưới tư vấn viên). Doanh nghiệp nhỏ và vừa được miễn, giảm chi phí tư vấn khi sử dụng dịch vụ tư vấn thuộc mạng lưới tư vấn viên.\n3. Các Bộ, cơ quan ngang Bộ, cơ quan, tổ chức, trong phạm vi nhiệm vụ, quyền hạn của mình, thực hiện các hoạt động sau đây để hỗ trợ pháp lý cho doanh nghiệp nhỏ và vừa:\na) Xây dựng, quản lý, duy trì, cập nhật, khai thác và sử dụng cơ sở dữ liệu về pháp luật;\nb) Xây dựng và tổ chức thực hiện các chương trình hỗ trợ pháp lý để cung cấp thông tin, bồi dưỡng kiến thức pháp luật, tư vấn pháp luật.\n4. Chính phủ quy định chi tiết Điều này.",
      "Điều 15": "Hỗ trợ phát triển nguồn nhân lực\n1. Doanh nghiệp nhỏ và vừa được miễn, giảm chi phí tham gia các khóa đào tạo có sử dụng ngân sách nhà nước về khởi sự kinh doanh và quản trị doanh nghiệp, đào tạo nghề cho lao động làm việc trong các doanh nghiệp nhỏ và vừa.\n2. Nhà nước tổ chức thực hiện các chương trình đào tạo trực tuyến, chương trình đào tạo trên các phương tiện thông tin đại chúng khác cho doanh nghiệp nhỏ và vừa; hỗ trợ hoạt động đào tạo trực tiếp tại doanh nghiệp nhỏ và vừa trong lĩnh vực sản xuất, chế biến.\n3. Chính phủ quy định chi tiết Điều này.",
      "Điều 16": "Hỗ trợ doanh nghiệp nhỏ và vừa chuyển đổi từ hộ kinh doanh\n1. Doanh nghiệp nhỏ và vừa chuyển đổi từ hộ kinh doanh được hỗ trợ nếu đáp ứng các điều kiện sau đây:\na) Trước khi thành lập doanh nghiệp, hộ kinh doanh đã đăng ký và hoạt động theo quy định của pháp luật;\nb) Hộ kinh doanh có hoạt động sản xuất, kinh doanh liên tục ít nhất là 01 năm tính đến ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp lần đầu.\n2. Nội dung hỗ trợ bao gồm:\na) Tư vấn, hướng dẫn miễn phí về hồ sơ, thủ tục thành lập doanh nghiệp;\nb) Miễn lệ phí đăng ký doanh nghiệp và phí cung cấp thông tin doanh nghiệp lần đầu; miễn phí thẩm định, phí, lệ phí cấp phép kinh doanh lần đầu đối với ngành, nghề kinh doanh có điều kiện; miễn lệ phí môn bài trong thời hạn 03 năm kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp lần đầu;\nc) Tư vấn, hướng dẫn miễn phí về các thủ tục hành chính thuế và chế độ kế toán trong thời hạn 03 năm kể từ ngày được cấp Giấy chứng nhận đăng ký doanh nghiệp lần đầu;\nd) Miễn, giảm thuế thu nhập doanh nghiệp có thời hạn theo quy định của pháp luật về thuế thu nhập doanh nghiệp;\nđ) Miễn, giảm tiền sử dụng đất có thời hạn theo quy định của pháp luật về đất đai.\n3. Doanh nghiệp nhỏ và vừa chuyển đổi từ hộ kinh doanh kế thừa toàn bộ quyền, nghĩa vụ và lợi ích hợp pháp của hộ kinh doanh theo quy định của pháp luật. Trường hợp công ty trách nhiệm hữu hạn hoặc công ty cổ phần được thành lập trên cơ sở chuyển đổi từ hộ kinh doanh, chủ hộ kinh doanh phải chịu trách nhiệm bằng toàn bộ tài sản của mình đối với các khoản nợ chưa thanh toán của hộ kinh doanh, trừ trường hợp có thỏa thuận khác theo quy định của pháp luật.\n4. Hộ kinh doanh chấm dứt hoạt động kể từ thời điểm doanh nghiệp nhỏ và vừa chuyển đổi từ hộ kinh doanh được cấp Giấy chứng nhận đăng ký doanh nghiệp.\n5. Chính phủ quy định chi tiết khoản 2 Điều này."
    }
  },
  "80/2021/NĐ-CP": {
    "name": "Nghị định 80/2021/NĐ-CP Quy định chi tiết và hướng dẫn thi hành một số điều của Luật Hỗ trợ doanh nghiệp nhỏ và vừa",
    "articles": {
      "Điều 5": "Tiêu chí xác định doanh nghiệp nhỏ và vừa\n1. Doanh nghiệp siêu nhỏ trong lĩnh vực nông nghiệp, lâm nghiệp, thủy sản; lĩnh vực công nghiệp và xây dựng sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 10 người và tổng doanh thu của năm không quá 3 tỷ đồng hoặc tổng nguồn vốn của năm không quá 3 tỷ đồng.\nDoanh nghiệp siêu nhỏ trong lĩnh vực thương mại và dịch vụ sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 10 người và tổng doanh thu của năm không quá 10 tỷ đồng hoặc tổng nguồn vốn của năm không quá 3 tỷ đồng.\n2. Doanh nghiệp nhỏ trong lĩnh vực nông nghiệp, lâm nghiệp, thủy sản; lĩnh vực công nghiệp và xây dựng sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 100 người và tổng doanh thu của năm không quá 50 tỷ đồng hoặc tổng nguồn vốn của năm không quá 20 tỷ đồng, nhưng không phải là doanh nghiệp siêu nhỏ theo quy định tại khoản 1 Điều này.\nDoanh nghiệp nhỏ trong lĩnh vực thương mại và dịch vụ sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 50 người và tổng doanh thu của năm không quá 100 tỷ đồng hoặc tổng nguồn vốn của năm không quá 50 tỷ đồng, nhưng không phải là doanh nghiệp siêu nhỏ theo quy định tại khoản 1 Điều này.\n3. Doanh nghiệp vừa trong lĩnh vực nông nghiệp, lâm nghiệp, thủy sản; lĩnh vực công nghiệp và xây dựng sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 200 người và tổng doanh thu của năm không quá 200 tỷ đồng hoặc tổng nguồn vốn của năm không quá 100 tỷ đồng, nhưng không phải là doanh nghiệp siêu nhỏ, doanh nghiệp nhỏ theo quy định tại khoản 1, khoản 2 Điều này.\nDoanh nghiệp vừa trong lĩnh vực thương mại và dịch vụ sử dụng lao động có tham gia bảo hiểm xã hội bình quân năm không quá 100 người và tổng doanh thu của năm không quá 300 tỷ đồng hoặc tổng nguồn vốn của năm không quá 100 tỷ đồng, nhưng không phải là doanh nghiệp siêu nhỏ, doanh nghiệp nhỏ theo quy định tại khoản 1, khoản 2 Điều này."
    }
  },
  "59/2020/QH14": {
    "name": "Luật 59/2020/QH14 Luật Doanh nghiệp",
    "articles": {
      "Điều 26": "Trình tự, thủ tục đăng ký doanh nghiệp\n1. Người thành lập doanh nghiệp hoặc người được ủy quyền thực hiện đăng ký doanh nghiệp với Cơ quan đăng ký kinh doanh theo phương thức sau đây:\na) Đăng ký doanh nghiệp trực tiếp tại Cơ quan đăng ký kinh doanh;\nb) Đăng ký doanh nghiệp qua dịch vụ bưu chính;\nc) Đăng ký doanh nghiệp qua mạng thông tin điện tử.\n2. Đăng ký doanh nghiệp qua mạng thông tin điện tử là việc người thành lập doanh nghiệp nộp hồ sơ đăng ký doanh nghiệp qua mạng thông tin điện tử tại Cổng thông tin quốc gia về đăng ký doanh nghiệp. Hồ sơ đăng ký doanh nghiệp qua mạng thông tin điện tử bao gồm các dữ liệu theo quy định của Luật này và được thể hiện dưới dạng văn bản điện tử. Hồ sơ đăng ký doanh nghiệp qua mạng thông tin điện tử có giá trị pháp lý tương đương hồ sơ đăng ký doanh nghiệp bằng bản giấy.\n3. Tổ chức, cá nhân có quyền lựa chọn sử dụng chữ ký số theo quy định của pháp luật về giao dịch điện tử hoặc sử dụng tài khoản đăng ký kinh doanh để đăng ký doanh nghiệp qua mạng thông tin điện tử.\n4. Tài khoản đăng ký kinh doanh là tài khoản được tạo bởi Hệ thống thông tin quốc gia về đăng ký doanh nghiệp, cấp cho cá nhân để thực hiện đăng ký doanh nghiệp qua mạng thông tin điện tử. Cá nhân được cấp tài khoản đăng ký kinh doanh chịu trách nhiệm trước pháp luật về việc đăng ký để được cấp và việc sử dụng tài khoản đăng ký kinh doanh để đăng ký doanh nghiệp qua mạng thông tin điện tử.\n5. Trong thời hạn 03 ngày làm việc kể từ ngày nhận hồ sơ, Cơ quan đăng ký kinh doanh có trách nhiệm xem xét tính hợp lệ của hồ sơ đăng ký doanh nghiệp và cấp đăng ký doanh nghiệp; trường hợp hồ sơ chưa hợp lệ, Cơ quan đăng ký kinh doanh phải thông báo bằng văn bản nội dung cần sửa đổi, bổ sung cho người thành lập doanh nghiệp. Trường hợp từ chối đăng ký doanh nghiệp thì phải thông báo bằng văn bản cho người thành lập doanh nghiệp và nêu rõ lý do.\n6. Chính phủ quy định về hồ sơ, trình tự, thủ tục, liên thông trong đăng ký doanh nghiệp.",
      "Điều 27": "Cấp Giấy chứng nhận đăng ký doanh nghiệp\n1. Doanh nghiệp được cấp Giấy chứng nhận đăng ký doanh nghiệp khi có đủ các điều kiện sau đây:\na) Ngành, nghề đăng ký kinh doanh không bị cấm đầu tư kinh doanh;\nb) Tên của doanh nghiệp được đặt theo đúng quy định tại các điều 37, 38, 39 và 41 của Luật này;\nc) Có hồ sơ đăng ký doanh nghiệp hợp lệ;\nd) Nộp đủ lệ phí đăng ký doanh nghiệp theo quy định của pháp luật về phí và lệ phí.\n2. Trường hợp Giấy chứng nhận đăng ký doanh nghiệp bị mất, bị hư hỏng hoặc bị hủy hoại dưới hình thức khác, doanh nghiệp được cấp lại Giấy chứng nhận đăng ký doanh nghiệp và phải nộp lệ phí theo quy định của pháp luật.",
      "Điều 207": "Các trường hợp và điều kiện giải thể doanh nghiệp\n1. Doanh nghiệp bị giải thể trong trường hợp sau đây:\na) Kết thúc thời hạn hoạt động đã ghi trong Điều lệ công ty mà không có quyết định gia hạn;\nb) Theo nghị quyết, quyết định của chủ doanh nghiệp đối với doanh nghiệp tư nhân, của Hội đồng thành viên đối với công ty hợp danh, của Hội đồng thành viên, chủ sở hữu công ty đối với công ty trách nhiệm hữu hạn, của Đại hội đồng cổ đông đối với công ty cổ phần;\nc) Công ty không còn đủ số lượng thành viên tối thiểu theo quy định của Luật này trong thời hạn 06 tháng liên tục mà không làm thủ tục chuyển đổi loại hình doanh nghiệp;\nd) Bị thu hồi Giấy chứng nhận đăng ký doanh nghiệp, trừ trường hợp Luật Quản lý thuế có quy định khác.\n2. Doanh nghiệp chỉ được giải thể khi bảo đảm thanh toán hết các khoản nợ, nghĩa vụ tài sản khác và không trong quá trình giải quyết tranh chấp tại Tòa án hoặc Trọng tài. Người quản lý có liên quan và doanh nghiệp quy định tại điểm d khoản 1 Điều này cùng liên đới chịu trách nhiệm về các khoản nợ của doanh nghiệp.",
      "Điều 208": "Trình tự, thủ tục giải thể doanh nghiệp\nViệc giải thể doanh nghiệp trong trường hợp quy định tại các điểm a, b và c khoản 1 Điều 207 của Luật này được thực hiện theo quy định sau đây:\n1. Thông qua nghị quyết, quyết định giải thể doanh nghiệp. Nghị quyết, quyết định giải thể doanh nghiệp phải bao gồm các nội dung chủ yếu sau đây:\na) Tên, địa chỉ trụ sở chính của doanh nghiệp;\nb) Lý do giải thể;\nc) Thời hạn, thủ tục thanh lý hợp đồng và thanh toán các khoản nợ của doanh nghiệp;\nd) Phương án xử lý các nghĩa vụ phát sinh từ hợp đồng lao động;\nđ) Họ, tên, chữ ký của chủ doanh nghiệp tư nhân, chủ sở hữu công ty, Chủ tịch Hội đồng thành viên, Chủ tịch Hội đồng quản trị;\n2. Chủ doanh nghiệp tư nhân, Hội đồng thành viên hoặc chủ sở hữu công ty, Hội đồng quản trị trực tiếp tổ chức thanh lý tài sản doanh nghiệp, trừ trường hợp Điều lệ công ty quy định thành lập tổ chức thanh lý riêng;\n3. Trong thời hạn 07 ngày làm việc kể từ ngày thông qua, nghị quyết, quyết định giải thể và biên bản họp phải được gửi đến Cơ quan đăng ký kinh doanh, cơ quan thuế, người lao động trong doanh nghiệp. Nghị quyết, quyết định giải thể phải được đăng trên Cổng thông tin quốc gia về đăng ký doanh nghiệp và được niêm yết công khai tại trụ sở chính, chi nhánh, văn phòng đại diện của doanh nghiệp.\nTrường hợp doanh nghiệp còn nghĩa vụ tài chính chưa thanh toán thì phải gửi kèm theo nghị quyết, quyết định giải thể và phương án giải quyết nợ đến các chủ nợ, người có quyền, nghĩa vụ và lợi ích có liên quan. Phương án giải quyết nợ phải có tên, địa chỉ của chủ nợ; số nợ, thời hạn, địa điểm và phương thức thanh toán số nợ đó; cách thức và thời hạn giải quyết khiếu nại của chủ nợ;\n4. Cơ quan đăng ký kinh doanh phải thông báo tình trạng doanh nghiệp đang làm thủ tục giải thể trên Cổng thông tin quốc gia về đăng ký doanh nghiệp ngay sau khi nhận được nghị quyết, quyết định giải thể của doanh nghiệp. Kèm theo thông báo phải đăng tải nghị quyết, quyết định giải thể và phương án giải quyết nợ (nếu có);\n5. Các khoản nợ của doanh nghiệp được thanh toán theo thứ tự ưu tiên sau đây:\na) Các khoản nợ lương, trợ cấp thôi việc, bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp theo quy định của pháp luật và các quyền lợi khác của người lao động theo thỏa ước lao động tập thể và hợp đồng lao động đã ký kết;\nb) Nợ thuế;\nc) Các khoản nợ khác;\n6. Sau khi đã thanh toán chi phí giải thể doanh nghiệp và các khoản nợ, phần còn lại chia cho chủ doanh nghiệp tư nhân, các thành viên, cổ đông hoặc chủ sở hữu công ty theo tỷ lệ sở hữu phần vốn góp, cổ phần;\n7. Người đại diện theo pháp luật của doanh nghiệp gửi hồ sơ giải thể doanh nghiệp cho Cơ quan đăng ký kinh doanh trong thời hạn 05 ngày làm việc kể từ ngày thanh toán hết các khoản nợ của doanh nghiệp;\n8. Sau thời hạn 180 ngày kể từ ngày nhận được nghị quyết, quyết định giải thể theo quy định tại khoản 3 Điều này mà không nhận được ý kiến về việc giải thể từ doanh nghiệp hoặc phản đối của bên có liên quan bằng văn bản hoặc trong 05 ngày làm việc kể từ ngày nhận hồ sơ giải thể, Cơ quan đăng ký kinh doanh cập nhật tình trạng pháp lý của doanh nghiệp trên Cơ sở dữ liệu quốc gia về đăng ký doanh nghiệp;\n9. Chính phủ quy định chi tiết về trình tự, thủ tục giải thể doanh nghiệp."
    }
  },
  "45/2019/QH14": {
    "name": "Luật 45/2019/QH14 Bộ luật Lao động",
    "articles": {
      "Điều 24": "Thử việc\n1. Người sử dụng lao động và người lao động có thể thỏa thuận nội dung thử việc ghi trong hợp đồng lao động hoặc thỏa thuận về thử việc bằng việc giao kết hợp đồng thử việc.\n2. Nội dung chủ yếu của hợp đồng thử việc gồm thời gian thử việc và nội dung quy định tại các điểm a, b, c, đ, g và h khoản 1 Điều 21 của Bộ luật này.\n3. Không áp dụng thử việc đối với người lao động giao kết hợp đồng lao động có thời hạn dưới 01 tháng.",
      "Điều 25": "Thời gian thử việc\nThời gian thử việc do hai bên thỏa thuận căn cứ vào tính chất và mức độ phức tạp của công việc nhưng chỉ được thử việc một lần đối với một công việc và bảo đảm điều kiện sau đây:\n1. Không quá 180 ngày đối với công việc của người quản lý doanh nghiệp theo quy định của Luật Doanh nghiệp, Luật Quản lý, sử dụng vốn nhà nước đầu tư vào sản xuất, kinh doanh tại doanh nghiệp;\n2. Không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng trở lên;\n3. Không quá 30 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật trung cấp, công nhân kỹ thuật, nhân viên nghiệp vụ;\n4. Không quá 06 ngày làm việc đối với công việc khác.",
      "Điều 26": "Tiền lương thử việc\nTiền lương của người lao động trong thời gian thử việc do hai bên thỏa thuận nhưng ít nhất phải bằng 85% mức lương của công việc đó.",
      "Điều 27": "Kết thúc thời gian thử việc\n1. Khi kết thúc thời gian thử việc, người sử dụng lao động phải thông báo kết quả thử việc cho người lao động.\nTrường hợp thử việc đạt yêu cầu thì người sử dụng lao động tiếp tục thực hiện hợp đồng lao động đã giao kết đối với trường hợp thỏa thuận thử việc trong hợp đồng lao động hoặc phải giao kết hợp đồng lao động đối với trường hợp giao kết hợp đồng thử việc.\nTrường hợp thử việc không đạt yêu cầu thì chấm dứt hợp đồng lao động đã giao kết hoặc hợp đồng thử việc.\n2. Trong thời gian thử việc, mỗi bên có quyền hủy bỏ hợp đồng thử việc hoặc hợp đồng lao động đã giao kết mà không cần báo trước và không phải bồi thường."
    }
  },
  "67/2025/QH15": {
    "name": "Luật 67/2025/QH15 Luật Thuế thu nhập doanh nghiệp",
    "articles": {
      "Điều 10": "Thuế suất\n1. Thuế suất thuế thu nhập doanh nghiệp là 20%, trừ trường hợp quy định tại các khoản 2, 3 và 4 Điều này và đối tượng được ưu đãi về thuế suất quy định tại Điều 13 của Luật này.\n2. Thuế suất 15% áp dụng đối với doanh nghiệp có tổng doanh thu năm không quá 03 tỷ đồng.\n3. Thuế suất 17% áp dụng đối với doanh nghiệp có tổng doanh thu năm từ trên 03 tỷ đồng đến không quá 50 tỷ đồng.\nDoanh thu làm căn cứ xác định doanh nghiệp thuộc đối tượng được áp dụng thuế suất 15% và 17% quy định tại khoản 2, khoản 3 Điều này là tổng doanh thu của kỳ tính thuế thu nhập doanh nghiệp trước liền kề. Việc xác định tổng doanh thu làm căn cứ áp dụng thực hiện theo quy định của Chính phủ.\n4. Thuế suất thuế thu nhập doanh nghiệp đối với một số trường hợp khác được quy định như sau:\na) Đối với hoạt động tìm kiếm, thăm dò và khai thác dầu khí từ 25% đến 50%. Căn cứ vào vị trí, điều kiện khai thác và trữ lượng mỏ, Thủ tướng Chính phủ quyết định mức thuế suất cụ thể phù hợp với từng hợp đồng dầu khí;\nb) Đối với hoạt động thăm dò, khai thác tài nguyên quý hiếm (bao gồm: bạch kim, vàng, bạc, thiếc, wonfram, antimoan, đá quý, đất hiếm và tài nguyên quý hiếm khác theo quy định của pháp luật) là 50%. Trường hợp các mỏ có từ 70% diện tích được giao trở lên ở địa bàn có điều kiện kinh tế - xã hội đặc biệt khó khăn, thuế suất là 40%.",
      "Điều 12": "Nguyên tắc, đối tượng áp dụng ưu đãi thuế thu nhập doanh nghiệp\n1. Doanh nghiệp được hưởng ưu đãi thuế thu nhập doanh nghiệp theo ngành, nghề ưu đãi thuế thu nhập doanh nghiệp, địa bàn ưu đãi thuế thu nhập doanh nghiệp quy định tại Điều này. Mức ưu đãi thuế thu nhập doanh nghiệp thực hiện theo quy định tại Điều 13, Điều 14 của Luật này.\nTrường hợp luật khác có quy định về ưu đãi thuế thu nhập doanh nghiệp khác với quy định của Luật này thì thực hiện theo quy định của Luật này, trừ Luật Thủ đô và các nghị quyết quy định cơ chế, chính sách đặc biệt, đặc thù của Quốc hội.\nTrong cùng một thời gian, nếu doanh nghiệp được hưởng nhiều mức ưu đãi thuế khác nhau theo quy định của Luật này đối với cùng một khoản thu nhập thì doanh nghiệp được lựa chọn áp dụng mức ưu đãi thuế có lợi nhất.\n2. Ngành, nghề ưu đãi thuế thu nhập doanh nghiệp bao gồm:\na) Ứng dụng công nghệ cao, đầu tư mạo hiểm cho phát triển công nghệ cao thuộc danh mục công nghệ cao được ưu tiên đầu tư phát triển theo quy định của Luật Công nghệ cao; ứng dụng công nghệ chiến lược theo quy định của pháp luật; ươm tạo công nghệ cao, ươm tạo doanh nghiệp công nghệ cao; đầu tư xây dựng - kinh doanh cơ sở ươm tạo công nghệ cao, ươm tạo doanh nghiệp công nghệ cao;\nb) Sản xuất sản phẩm phần mềm; sản xuất sản phẩm an toàn thông tin mạng và cung cấp dịch vụ an toàn thông tin mạng đảm bảo các điều kiện theo quy định của pháp luật về an toàn thông tin mạng; sản xuất sản phẩm, cung cấp dịch vụ công nghệ số trọng điểm, sản xuất thiết bị điện tử theo quy định của pháp luật về công nghiệp công nghệ số; nghiên cứu và phát triển, thiết kế, sản xuất, đóng gói, kiểm thử sản phẩm chip bán dẫn; xây dựng trung tâm dữ liệu trí tuệ nhân tạo;\nc) Sản xuất sản phẩm công nghiệp hỗ trợ thuộc Danh mục sản phẩm công nghiệp hỗ trợ ưu tiên phát triển do Chính phủ quy định đáp ứng một trong các tiêu chí sau đây:\nc1) Sản phẩm công nghiệp hỗ trợ cho công nghệ cao theo quy định của Luật Công nghệ cao;\nc2) Sản phẩm công nghiệp hỗ trợ cho sản xuất sản phẩm các ngành dệt - may, da - giày, điện tử - tin học (bao gồm cả thiết kế, sản xuất bán dẫn), sản xuất, lắp ráp ô tô, cơ khí chế tạo đến ngày Luật này có hiệu lực thi hành mà trong nước chưa sản xuất được hoặc đã sản xuất được nhưng phải đáp ứng tiêu chuẩn kỹ thuật của Liên minh Châu Âu hoặc tương đương (nếu có) theo quy định của Bộ trưởng Bộ Công Thương;\nd) Sản xuất năng lượng tái tạo, năng lượng sạch, năng lượng từ việc tiêu hủy chất thải; bảo vệ môi trường; sản xuất vật liệu composit, các loại vật liệu xây dựng nhẹ, vật liệu quý hiếm; sản xuất quốc phòng, an ninh và sản xuất sản phẩm động viên công nghiệp theo quy định của pháp luật về công nghiệp quốc phòng, an ninh và động viên công nghiệp; sản xuất sản phẩm công nghiệp hóa chất trọng điểm và sản phẩm cơ khí trọng điểm theo quy định của pháp luật;\nđ) Đầu tư phát triển nhà máy nước, nhà máy điện, hệ thống cấp thoát nước, cầu, đường bộ, đường sắt, cảng hàng không, cảng biển, cảng sông, sân bay, nhà ga và công trình cơ sở hạ tầng đặc biệt quan trọng khác do Thủ tướng Chính phủ quyết định;\ne) Doanh nghiệp công nghệ cao, doanh nghiệp nông nghiệp ứng dụng công nghệ cao theo quy định của Luật Công nghệ cao; doanh nghiệp khoa học và công nghệ theo quy định của Luật Khoa học, công nghệ và đổi mới sáng tạo;\ng) Dự án đầu tư trong lĩnh vực sản xuất đáp ứng các điều kiện sau đây:\ng1) Có quy mô vốn đầu tư tối thiểu 12.000 tỷ đồng và thực hiện giải ngân tổng vốn đầu tư đăng ký không quá 05 năm kể từ ngày được phép đầu tư theo quy định của pháp luật về đầu tư;\ng2) Sử dụng công nghệ đáp ứng yêu cầu theo quy định của Bộ trưởng Bộ Khoa học và Công nghệ;\nh) Dự án đầu tư thuộc đối tượng ưu đãi và hỗ trợ đầu tư đặc biệt quy định tại khoản 2 Điều 20 của Luật Đầu tư. Chính phủ quy định chi tiết về thời gian thực hiện giải ngân tổng vốn đầu tư đăng ký của các dự án quy định tại điểm này;\ni) Trồng, chăm sóc, bảo vệ rừng; sản xuất, nhân và lai tạo giống cây trồng, vật nuôi; đầu tư bảo quản nông sản sau thu hoạch, bảo quản nông sản, thủy sản và thực phẩm; sản xuất, khai thác và tinh chế muối, trừ sản xuất muối quy định tại khoản 1 Điều 4 của Luật này;\nk) Nuôi trồng lâm sản;\nl) Sản phẩm cây trồng, rừng trồng, chăn nuôi, thủy sản nuôi trồng, chế biến nông sản, thủy sản.\nThu nhập từ chế biến nông sản, thủy sản quy định tại điểm này phải đáp ứng các điều kiện quy định tại khoản 1 Điều 4 của Luật này;\nm) Sản xuất thép cao cấp; sản xuất sản phẩm tiết kiệm năng lượng; sản xuất máy móc, thiết bị phục vụ cho sản xuất nông nghiệp, lâm nghiệp, ngư nghiệp, diêm nghiệp; sản xuất thiết bị tưới tiêu; sản xuất thức ăn gia súc, gia cầm, thủy sản;\nn) Sản xuất, lắp ráp ô tô; sản xuất sản phẩm công nghệ số khác;\no) Đầu tư kinh doanh cơ sở kỹ thuật hỗ trợ doanh nghiệp nhỏ và vừa, cơ sở ươm tạo doanh nghiệp nhỏ và vừa; đầu tư kinh doanh khu làm việc chung hỗ trợ doanh nghiệp nhỏ và vừa khởi nghiệp sáng tạo theo quy định của Luật Hỗ trợ doanh nghiệp nhỏ và vừa;\np) Quỹ tín dụng nhân dân, tổ chức tài chính vi mô, ngân hàng hợp tác xã;\nq) Hợp tác xã, liên hiệp hợp tác xã hoạt động trong lĩnh vực nông nghiệp, lâm nghiệp, ngư nghiệp, diêm nghiệp;\nr) Xã hội hóa trong các lĩnh vực giáo dục - đào tạo, dạy nghề, y tế, văn hóa, thể thao, môi trường theo Danh mục loại hình, tiêu chí quy mô, tiêu chuẩn do Thủ tướng Chính phủ quy định; giám định tư pháp;\ns) Đầu tư xây dựng nhà ở xã hội để bán, cho thuê, cho thuê mua đối với các đối tượng được hưởng chính sách hỗ trợ về nhà ở xã hội theo quy định của Luật Nhà ở;\nt) Xuất bản theo quy định của Luật Xuất bản;\nu) Báo chí (bao gồm cả quảng cáo trên báo) theo quy định của Luật Báo chí.\n3. Địa bàn ưu đãi thuế thu nhập doanh nghiệp do Chính phủ quy định, bao gồm:\na) Địa bàn có điều kiện kinh tế - xã hội đặc biệt khó khăn;\nb) Địa bàn có điều kiện kinh tế - xã hội khó khăn;\nc) Khu kinh tế, khu công nghệ cao, khu nông nghiệp ứng dụng công nghệ cao, khu công nghệ số tập trung.\n4. Chính phủ quy định việc áp dụng ưu đãi thuế đối với các trường hợp sau đây:\na) Trường hợp áp dụng ưu đãi thuế theo tiêu chí địa bàn;\nb) Trường hợp ưu đãi thuế trong lĩnh vực nông nghiệp, lâm nghiệp, ngư nghiệp, diêm nghiệp;\nc) Trường hợp trong kỳ tính thuế đầu tiên có doanh thu hoặc trong kỳ tính thuế đầu tiên có thu nhập từ dự án đầu tư của doanh nghiệp (bao gồm cả dự án đầu tư mới, dự án đầu tư mở rộng, doanh nghiệp công nghệ cao, doanh nghiệp nông nghiệp ứng dụng công nghệ cao, doanh nghiệp khoa học và công nghệ) có thời gian phát sinh doanh thu, thu nhập được hưởng ưu đãi thuế dưới 12 tháng.\n5. Doanh nghiệp thành lập hoặc doanh nghiệp có dự án đầu tư từ việc sáp nhập, hợp nhất, chia, tách, chuyển đổi chủ sở hữu, chuyển đổi loại hình doanh nghiệp có trách nhiệm thực hiện nghĩa vụ nộp thuế thu nhập doanh nghiệp (kể cả tiền phạt nếu có), đồng thời được kế thừa các ưu đãi thuế thu nhập doanh nghiệp (kể cả các khoản lỗ chưa được kết chuyển) của doanh nghiệp hoặc dự án đầu tư trước khi sáp nhập, hợp nhất, chia, tách, chuyển đổi nếu tiếp tục đáp ứng các điều kiện ưu đãi thuế thu nhập doanh nghiệp, điều kiện chuyển lỗ theo quy định của pháp luật.",
      "Điều 13": "Thuế suất ưu đãi\n1. Áp dụng thuế suất 10% trong 15 năm đối với:\na) Thu nhập của doanh nghiệp từ thực hiện dự án đầu tư mới quy định tại các điểm a, b, c, d và đ khoản 2 Điều 12 của Luật này; thu nhập của doanh nghiệp quy định tại điểm e khoản 2 Điều 12 của Luật này;\nb) Thu nhập của doanh nghiệp từ thực hiện dự án đầu tư quy định tại điểm g, điểm h khoản 2 Điều 12 của Luật này;\nc) Thu nhập của doanh nghiệp từ thực hiện dự án đầu tư mới thuộc địa bàn quy định tại điểm a khoản 3 Điều 12 của Luật này;\nd) Thu nhập của doanh nghiệp từ thực hiện dự án đầu tư mới tại khu công nghệ cao, khu nông nghiệp ứng dụng công nghệ cao, khu công nghệ số tập trung; dự án đầu tư mới tại khu kinh tế nằm trên địa bàn ưu đãi thuế quy định tại điểm a, điểm b khoản 3 Điều 12 của Luật này. Trường hợp dự án đầu tư tại khu kinh tế mà vị trí thực hiện dự án nằm trên cả địa bàn thuộc địa bàn ưu đãi thuế và địa bàn không thuộc địa bàn ưu đãi thuế thì việc xác định ưu đãi thuế của dự án do Chính phủ quy định.\n2. Áp dụng thuế suất 10% đối với:\na) Thu nhập của doanh nghiệp từ hoạt động thuộc ngành, nghề quy định tại điểm k, điểm l khoản 2 Điều 12 của Luật này tại địa bàn ưu đãi thuế quy định tại điểm b khoản 3 Điều 12 của Luật này;\nb) Thu nhập của doanh nghiệp từ hoạt động thuộc ngành, nghề quy định tại các điểm i, r và s khoản 2 Điều 12 của Luật này;\nc) Thu nhập của nhà xuất bản từ hoạt động thuộc ngành, nghề quy định tại điểm t khoản 2 Điều 12 của Luật này;\nd) Thu nhập của hợp tác xã, liên hiệp hợp tác xã quy định tại điểm q khoản 2 Điều 12 của Luật này không thuộc địa bàn quy định tại khoản 3 Điều 12 của Luật này;\nđ) Thu nhập của cơ quan báo chí thuộc ngành, nghề quy định tại điểm u khoản 2 Điều 12 của Luật này.\n3. Áp dụng thuế suất 15% đối với thu nhập của doanh nghiệp từ hoạt động thuộc ngành, nghề quy định tại điểm l khoản 2 Điều 12 của Luật này không thuộc địa bàn quy định tại khoản 3 Điều 12 của Luật này.\n4. Áp dụng thuế suất 17% trong thời gian 10 năm đối với:\na) Dự án đầu tư mới thuộc ngành, nghề ưu đãi quy định tại các điểm m, n và o khoản 2 Điều 12 của Luật này;\nb) Dự án đầu tư mới thực hiện tại địa bàn quy định tại điểm b khoản 3 Điều 12 của Luật này;\nc) Dự án đầu tư mới tại khu kinh tế không nằm trên địa bàn quy định tại điểm a, điểm b khoản 3 Điều 12 của Luật này.\n5. Áp dụng thuế suất 17% đối với thu nhập của doanh nghiệp tại điểm p khoản 2 Điều 12 của Luật này.\n6. Việc kéo dài thời gian và áp dụng thuế suất ưu đãi được quy định như sau:\na) Thủ tướng Chính phủ quyết định việc kéo dài thêm thời gian áp dụng thuế suất ưu đãi tối đa không quá 15 năm đối với các dự án sau đây:\na1) Dự án đầu tư mới quy định tại các điểm a, b, d và đ khoản 2 Điều 12 của Luật này, có quy mô vốn đầu tư tối thiểu 6.000 tỷ đồng, có ảnh hưởng lớn về kinh tế - xã hội cần đặc biệt khuyến khích;\na2) Dự án đầu tư quy định tại điểm g khoản 2 Điều 12 của Luật này đáp ứng một trong các tiêu chí sau đây:\n- Sản xuất sản phẩm hàng hóa có khả năng cạnh tranh toàn cầu, doanh thu đạt trên 20.000 tỷ đồng/năm chậm nhất sau 05 năm kể từ khi có doanh thu từ dự án đầu tư;\n- Sử dụng thường xuyên trên 6.000 lao động được xác định theo quy định của pháp luật về lao động;\n- Dự án đầu tư thuộc lĩnh vực hạ tầng kinh tế kỹ thuật, bao gồm: Đầu tư phát triển nhà máy nước, nhà máy điện, hệ thống cấp thoát nước, cầu, đường bộ, đường sắt, cảng hàng không, cảng biển, cảng sông, sân bay, nhà ga, năng lượng mới, năng lượng sạch, công nghiệp tiết kiệm năng lượng, dự án lọc hóa dầu;\nb) Đối với dự án đầu tư mới quy định tại điểm h khoản 2 Điều 12 của Luật này, Thủ tướng Chính phủ quyết định việc áp dụng thuế suất giảm không quá 50% mức thuế suất quy định tại khoản 1 Điều này; thời gian áp dụng thuế suất ưu đãi không quá 1,5 lần so với thời gian áp dụng thuế suất ưu đãi quy định tại khoản 1 Điều này và được kéo dài thêm không quá 15 năm nhưng không vượt quá thời hạn của dự án đầu tư.\n7. Thời gian áp dụng thuế suất ưu đãi đối với thu nhập từ thực hiện dự án đầu tư mới của doanh nghiệp quy định tại Điều này (bao gồm cả dự án quy định tại điểm g khoản 2 Điều 12 của Luật này) được tính từ năm đầu tiên dự án đầu tư mới của doanh nghiệp có doanh thu.\nTrường hợp doanh nghiệp được cấp Giấy chứng nhận doanh nghiệp công nghệ cao, Giấy chứng nhận doanh nghiệp nông nghiệp ứng dụng công nghệ cao, Giấy chứng nhận doanh nghiệp khoa học và công nghệ, Giấy chứng nhận dự án ứng dụng công nghệ cao, Giấy xác nhận ưu đãi dự án sản xuất sản phẩm công nghiệp hỗ trợ sau thời điểm phát sinh doanh thu thì thời gian áp dụng thuế suất ưu đãi được tính kể từ năm được cấp Giấy chứng nhận, Giấy xác nhận ưu đãi.",
      "Điều 14": "Miễn thuế, giảm thuế\n1. Miễn thuế tối đa 04 năm và giảm 50% số thuế phải nộp tối đa không quá 09 năm tiếp theo đối với:\na) Thu nhập của doanh nghiệp quy định tại khoản 1 Điều 13 của Luật này;\nb) Thu nhập của doanh nghiệp quy định tại điểm r khoản 2 Điều 12 của Luật này thuộc địa bàn quy định tại điểm a, điểm b khoản 3 Điều 12 của Luật này; trường hợp không thuộc địa bàn quy định tại điểm a, điểm b khoản 3 Điều 12 của Luật này được miễn thuế tối đa 04 năm và giảm 50% số thuế phải nộp tối đa không quá 05 năm tiếp theo.\n2. Miễn thuế tối đa 02 năm và giảm 50% số thuế phải nộp tối đa không quá 04 năm tiếp theo đối với thu nhập của doanh nghiệp quy định tại khoản 4 Điều 13 của Luật này.\n3. Đối với các dự án đầu tư mới quy định tại điểm h khoản 2 Điều 12 của Luật này, Thủ tướng Chính phủ quyết định kéo dài thời gian miễn thuế, giảm thuế tối đa không quá 1,5 lần thời gian miễn thuế, giảm thuế quy định tại khoản 1 Điều này.\n4. Thời gian miễn thuế, giảm thuế được tính từ năm đầu tiên có thu nhập chịu thuế từ dự án đầu tư, trường hợp không có thu nhập chịu thuế trong 03 năm đầu, kể từ năm đầu tiên có doanh thu từ dự án thì thời gian miễn thuế, giảm thuế được tính từ năm thứ 04.\nTrường hợp doanh nghiệp được cấp Giấy chứng nhận dự án ứng dụng công nghệ cao, Giấy chứng nhận doanh nghiệp công nghệ cao, Giấy chứng nhận doanh nghiệp nông nghiệp ứng dụng công nghệ cao, Giấy chứng nhận doanh nghiệp khoa học và công nghệ, Giấy xác nhận ưu đãi dự án sản xuất sản phẩm công nghiệp hỗ trợ sau thời điểm phát sinh thu nhập thì thời gian miễn thuế, giảm thuế được tính kể từ năm được cấp Giấy chứng nhận, Giấy xác nhận ưu đãi. Trường hợp tại năm cấp Giấy chứng nhận, Giấy xác nhận ưu đãi mà chưa có thu nhập thì thời gian miễn thuế, giảm thuế được tính kể từ năm đầu tiên có thu nhập, nếu trong 03 năm đầu kể từ năm được cấp Giấy chứng nhận, Giấy xác nhận ưu đãi mà doanh nghiệp không có thu nhập chịu thuế thì thời gian miễn thuế, giảm thuế tính từ năm thứ 04 kể từ năm cấp Giấy chứng nhận, Giấy xác nhận ưu đãi.\n5. Ưu đãi thuế đối với dự án đầu tư mở rộng:\na) Doanh nghiệp có dự án đầu tư đang hoạt động mở rộng quy mô, nâng cao công suất, đổi mới công nghệ, giảm ô nhiễm hoặc cải thiện môi trường thuộc ngành, nghề, địa bàn ưu đãi thuế thu nhập doanh nghiệp quy định tại Điều 12 của Luật này (sau đây gọi là đầu tư mở rộng) thì phần thu nhập tăng thêm từ đầu tư mở rộng được hưởng ưu đãi thuế theo dự án đang hoạt động cho thời gian còn lại và không phải hạch toán riêng khoản thu nhập tăng thêm từ đầu tư mở rộng với thu nhập từ dự án đang hoạt động;\nb) Trường hợp dự án đang hoạt động đã hết thời gian hưởng ưu đãi thuế thì khoản thu nhập tăng thêm từ dự án đầu tư mở rộng đáp ứng các tiêu chí quy định tại khoản 6 Điều này được miễn thuế, giảm thuế và không được hưởng ưu đãi về thuế suất. Thời gian miễn thuế, giảm thuế đối với thu nhập tăng thêm do đầu tư mở rộng bằng với thời gian miễn thuế, giảm thuế áp dụng đối với dự án đầu tư mới cùng ngành, nghề, địa bàn ưu đãi thuế thu nhập doanh nghiệp và được tính từ năm dự án đầu tư hoàn thành số vốn đầu tư đã đăng ký.\nDoanh nghiệp phải hạch toán riêng khoản thu nhập tăng thêm từ đầu tư mở rộng để áp dụng ưu đãi. Trường hợp không hạch toán riêng được thì thu nhập từ hoạt động đầu tư mở rộng xác định theo tỷ lệ giữa nguyên giá tài sản cố định đầu tư mới đưa vào sử dụng cho sản xuất, kinh doanh trên tổng nguyên giá tài sản cố định của doanh nghiệp;\nc) Ưu đãi thuế quy định tại khoản này không áp dụng đối với các trường hợp đầu tư mở rộng do sáp nhập, mua lại doanh nghiệp hoặc dự án đầu tư đang hoạt động.\n6. Dự án đầu tư mở rộng được hưởng ưu đãi quy định tại điểm b khoản 5 Điều này phải đáp ứng một trong các tiêu chí sau đây:\na) Nguyên giá tài sản cố định tăng thêm khi dự án đầu tư hoàn thành việc giải ngân số vốn đầu tư mở rộng đã đăng ký đạt mức tối thiểu do Chính phủ quy định tương ứng với các trường hợp dự án đầu tư mở rộng thuộc ngành, nghề ưu đãi thuế thu nhập doanh nghiệp, dự án đầu tư mở rộng thực hiện tại địa bàn ưu đãi thuế thu nhập doanh nghiệp;\nb) Tỷ trọng nguyên giá tài sản cố định khi dự án đầu tư hoàn thành việc giải ngân số vốn đầu tư mở rộng đã đăng ký tăng thêm đạt tối thiểu từ 20% so với tổng nguyên giá tài sản cố định trước khi bắt đầu đầu tư mở rộng;\nc) Công suất thiết kế tăng thêm khi dự án đầu tư hoàn thành việc giải ngân số vốn đầu tư mở rộng đã đăng ký tối thiểu từ 20% so với công suất thiết kế trước khi bắt đầu đầu tư mở rộng."
    }
  }
};

const ARTICLE_COUNT = Object.values(CORPUS).reduce(
  (n, doc) => n + Object.keys(doc.articles).length,
  0
);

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
          max_tokens: 3000,
          system: SYSTEM_PROMPT,
          messages: [{ role: "user", content: "Câu hỏi: " + question }],
        }),
      });
      const data = await resp.json().catch(() => null);
      if (!resp.ok) {
        throw new Error(data?.error?.message || `HTTP ${resp.status}`);
      }
      if (data.stop_reason === "max_tokens") {
        throw new Error("Câu trả lời quá dài, bị cắt giữa chừng. Hãy hỏi hẹp hơn.");
      }
      const text = data.content.find((b) => b.type === "text")?.text ?? "";
      const parsed = JSON.parse(
        text.slice(text.indexOf("{"), text.lastIndexOf("}") + 1)
      );
      setResult({
        answer: parsed.answer ?? "",
        relevant_docs: parsed.relevant_docs ?? [],
        relevant_articles: parsed.relevant_articles ?? [],
      });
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
            Vietnamese Legal IR & QA · Corpus:{" "}
            {Object.keys(CORPUS).length} văn bản · {ARTICLE_COUNT} điều luật ·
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
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleSubmit();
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
              "Tiêu chí DNNVV",
              "Thời hạn cấp GCNĐKDN",
              "Thử việc",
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
                          whiteSpace: "pre-wrap",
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
