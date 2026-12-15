# Ghi chú thuyết trình — Dynamic Tube-Based DMPC: phương pháp và thực nghiệm động

Thời lượng gợi ý: 20–25 phút. Hai trang đầu giữ nhận diện HUST và bìa. Các mục dưới theo số nội dung 1–14 (trang PowerPoint 3–16). Chỉ trình bày kịch bản động; kết quả là adaptation tự hiện thực, không phải tái hiện chính xác.

## 1. BÀI TOÁN: CẢ ĐÀN BAY QUA HÀNH LANG HẸP

Chú thích: Tube là hành lang được phép bay. Mỗi UAV tự chọn đường đi riêng bên trong tube. Lần này: tóm tắt phương pháp, rồi tới phần mình tự code và chạy kịch bản vật cản động.

Hình chụp từ PDF tác giả, chỉ cắt khung: Hình 4(a), trang 11: tube toàn cục và đoạn tube cục bộ. Dai et al., CC BY 4.0.

Khoảng 1 phút. Chỉ trên hình: tube, các UAV, vật cản màu tím. Tube là hành lang dùng chung chứ không phải quỹ đạo của một con. Khác lần trước là lần trước mới đọc bài, lần này đã tự code lại và chạy kịch bản vật cản động của bài, làm ở 2D. Nguồn: §1, §2.4, Hình 4(a).

## 2. MỖI CHU KỲ, MỖI UAV LÀM 4 VIỆC

Chú thích: UAV được coi là chất điểm: biết vị trí, vận tốc, điều khiển bằng gia tốc. Chu kỳ 0.2 s, nhìn trước 15 bước (3 s). APT: quỹ đạo dự báo mà mỗi UAV gửi cho hàng xóm. Bài giả sử cả đàn gửi nhận cùng lúc.

Trang này thay cho ba trang đặt bài toán, pipeline và khép vòng ở bản trước. Việc 1 và 2 là phần thứ nhất của bài: tube né vật cản. Việc 3 là phần thứ hai: tránh nhau theo nguy cơ. Việc 4 là DMPC: mỗi UAV giải một bài QP riêng, ra cả chuỗi gia tốc nhưng chỉ dùng bước đầu, chu kỳ sau giải lại. Nguồn: §2.1 (1)–(5), §2.4, Algorithm 1 trang 13.

## 3. PHẦN 1: TUBE CONG RA ĐỂ NÉ VẬT CẢN

Chú thích: Lưu ý khi code: bài không cho hệ số đẩy, bước dịch, cửa sổ làm mượt, nên phải tự chọn (trang 5). Bao lồi của đoạn tube cong có thể lòi ra ngoài tube. Và QP không có ràng buộc nào với vật cản: chỉ có tube giữ UAV tránh vật cản.

Hình chụp từ PDF tác giả, chỉ cắt khung: Hình 3, trang 9: tube thích nghi khi vật cản xâm nhập. Dai et al., CC BY 4.0.

Hình chụp từ PDF tác giả, chỉ cắt khung: Hình 4(b), trang 11: tube cục bộ và bao lồi khi vật cản tới gần (cắt từ Hình 4). Dai et al., CC BY 4.0.

Trang này gộp bốn trang biến dạng tube và ràng buộc tube của bản trước. Công thức đầy đủ (28)–(32) để trong IMPLEMENTATION.md, không đưa lên slide. Biến dạng: lực đẩy là gradient của thế đẩy, chỉ khác 0 trong ngưỡng δ_safe; sau đó lọc Gaussian. Lực này chỉ để sửa hình dạng tube, không đẩy UAV. Bao lồi: mỗi cạnh cho một bất đẳng thức a^T p ≤ b trên vị trí dự báo. Hai điểm cần nói: bao lồi của đoạn cong có thể chứa phần ngoài tube (có hình chứng minh ở trang 12), và QP không có hàng nào giữ UAV cách vật cản.

## 4. PHẦN 2: SẮP GẦN NHAU THÌ MỚI BẬT TRÁNH NHAU

Chú thích: BVC: nửa mặt phẳng chia đôi khoảng giữa hai UAV, có chừa khoảng an toàn. QP: tối ưu bậc hai với ràng buộc tuyến tính. Công thức (25) trong bài bị in ngược dấu (thành kéo hai UAV lại gần nhau); code dùng dạng đúng và có test kiểm tra.

Hình chụp từ PDF tác giả, chỉ cắt khung: Hình 2, trang 8: tránh nhau với ràng buộc tĩnh và theo nguy cơ dự báo. Dai et al., CC BY 4.0.

Trang này gộp bốn trang tránh nhau, QP và khép vòng của bản trước. Khi nào bật: nếu ở bước dự báo k nào đó hai APT cách nhau dưới r′_min = 0.4 m thì bật BVC cho cặp đó từ bước đó tới hết 15 bước. Hàm mục tiêu có ba phần: cách đích, độ lớn gia tốc, độ thay đổi gia tốc. Bài không nói QP vô nghiệm thì làm gì; code chọn phanh và gửi quỹ đạo phanh cho hàng xóm. Để ý ý tưởng bật muộn này, phần thực nghiệm sẽ thấy chính nó gây vô nghiệm. Nguồn: (24)–(27), (33)–(41), §3.2, Hình 2.

## 5. THỰC NGHIỆM: CÁI NÀO THEO BÀI, CÁI NÀO TỰ CHỌN

Chú thích: Code: drone_bench/algorithms/dynamic_tube_dmpc/ (Python, numpy/scipy), có 14 test. Mô phỏng 2D, không nhiễu, đo đạc hoàn hảo, cả đàn cập nhật cùng lúc. Mỗi lần chạy lưu lại config, mọi trạng thái QP và replay.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Nhấn mạnh cột phải là mình tự chọn. α và bước dịch: bộ đầu (0.06; 0.05) chậm quá, vật cản vượt qua tube; bộ đang dùng cho khoảng hở tube–vật cản nhỏ nhất 0.64 m, cỡ giống Hình 8. a_max: Bảng 1 ghi 3, văn bản §4.1 ghi 2; chọn 3, có chạy thêm với 2. Solver đầu tiên (Hildreth, giống qp.c của repo) không hội tụ cả với bài khả thi nên bỏ hết kết quả lần đầu, đổi sang phương pháp điểm trong.

## 6. KỊCH BẢN ĐỘNG: 12 UAV, 2 VẬT CẢN CẮT NGANG TUBE

Chú thích: Vòng đứt là vùng ảnh hưởng δ_safe = 3.15 m (bán kính tube 1.0 + vật cản 0.65 + ngưỡng 1.5 m của bài). Đích của mỗi UAV gắn theo tube, nên tube cong thì đích cũng đi theo.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): Trạng thái đầu kịch bản động: tube, 12 UAV, đường đi hai vật cản và vòng δ_safe.

Chỉ đàn ở bên trái, hai vật cản và mũi tên. Bài chỉ cho tốc độ 0.3 m/s, còn cỡ và đường đi là ước từ Hình 8. Tới đích khi cách đích dưới 0.2 m. Hàng đầu cách đầu tube 0.4 m, các cột cách nhau 0.6 m, ba làn lệch −0.5, 0, 0.5 m. Con ở hàng đầu nhận đích xa nhất để khỏi cắt nhau.

## 7. KẾT QUẢ 1: TUBE NÉ ĐƯỢC VẬT CẢN

Chú thích: Hai khoảng hở bên phải là mình đo thêm; Bảng 2 của bài không có hai số này. Vật cản dừng rồi mà tube vẫn trôi nhẹ (trung bình 0.22 m trong 80–150 s), do lực đẩy và bộ lọc kéo qua kéo lại.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): Phóng to quanh vật cản 1 tại t = 2, 8, 14 s: đường tâm bị đẩy và lọc.

Nói cái tốt trước: phần 1 của bài làm được việc. Ba khung là t = 2, 8, 14 s quanh vật cản 1. Đường tâm bị đẩy xa nhất 4.31 m, cỡ giống Hình 8. Nhưng đây là sau khi đã chỉnh hệ số đẩy một lần; với bộ đầu tiên, vật cản đi xuyên qua tube và UAV đi vào trong vật cản. Tube trôi sau khi vật cản dừng là do biến dạng cộng dồn; bài không nói tube có quay về hay không.

## 8. DIỄN BIẾN THEO THỜI GIAN

Chú thích: Hình trái: t = 5, 10, 14, 25, 40 s, có đánh số UAV 6 và 9. Số liệu lấy từ steps.json và summary.json của lần chạy chính. Replay đầy đủ: artifacts/dynamic_tube_dmpc/dynamic/report.html (chưa bấm thử nút Chạy trên trình duyệt).

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (dyn_2_sequence.png, xếp lại thành lưới 2 cột trong assets/dyn_2_sequence_grid.png).

Kể theo dòng thời gian. Ba mốc đỏ là ba chuyện xấu, hai trang sau sẽ giải thích: dao động lúc đầu, cặp 6–9 sát nhau rồi kẹt, tube bỏ lại hai con. Mốc xanh là chuyện tốt: vật cản dừng, phần lớn đàn qua được. Không có nhiễu hay seed, chạy lại là ra đúng kết quả này.

## 9. SO VỚI BẢNG 2 CỦA BÀI (CA ĐỘNG)

Chú thích: QP vô nghiệm đã kiểm lại bằng LP (scipy HiGHS), tức là vô nghiệm thật chứ không phải solver chưa hội tụ. Thời gian: Python trên laptop, bài dùng MATLAB trên i7-13700KF nên không so thẳng được. Bài tự ghi lệch: 1.46 ms (Bảng 2), 2.95 ms (văn bản).

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Đọc cột phải. Chỗ đỏ là chỗ lệch xa bài: 2 con không tới đích, có cặp chỉ cách 0.196 m (một nửa ngưỡng), 1672 QP vô nghiệm thật, có con ra ngoài tube 0.46 m. Nhưng không con nào chạm vật cản. s_margin = (d_min − r′)/r′. Thời gian giải: summary.json hiện tại ghi 8.1 / 115 ms, còn IMPLEMENTATION.md §6.1 ghi 4.6 / 35 ms từ một lần chạy riêng trước đó; cần chạy lại một mình để chốt. Đây là bản mình tự code với nhiều tham số tự chọn, nên không kết luận là bài sai.

## 10. PHÁT HIỆN 1: BẬT TRÁNH NHAU MUỘN QUÁ NÊN VÔ NGHIỆM

Chú thích: Từ đứng yên, một bước UAV chỉ đi được ½·a_max·h² = ½·3·0.2² = 0.06 m. BVC đòi lùi nhiều hơn thế là QP vô nghiệm. Giải thích từng bước kèm ví dụ số: docs/experiments/dynamic_tube_dmpc/GUIDE_DYNAMIC.md.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): d_min theo thời gian và số QP vô nghiệm mỗi chu kỳ, kịch bản động.

Đồ thị trên: khoảng cách gần nhất giữa hai UAV theo thời gian, vạch đỏ là 0.4 m. Đồ thị dưới: số QP vô nghiệm mỗi chu kỳ. 3.5 s đầu là răng cưa đều: cứ cách một chu kỳ cả 12 QP vô nghiệm. Nói gọn là mất tính khả thi đệ quy: lúc BVC vừa bật thì quỹ đạo cũ không còn là nghiệm, và BVC từ nhiều hàng xóm có thể không có điểm chung. Nếu bật BVC luôn thì quỹ đạo cũ luôn thỏa, nhưng ở ca động bản đó lại thua vì lý do khác (trang 13). Bật sớm hơn 0.1 m chỉ đỡ chút ít (d_min 0.237).

## 11. PHÁT HIỆN 2: UAV 6 VÀ 9 KẸT, TUBE TRÔI ĐI BỎ LẠI

Chú thích: Ra ngoài tube thì bao lồi không chứa UAV nữa, QP lại càng vô nghiệm. Bài không có ràng buộc UAV–vật cản, cũng không có cách kéo UAV về lại tube. Chỗ này liên quan hướng C2 của đề tài: giao tube mới cho đàn đang bay.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): UAV 6 và 9 tại t = 14 s và t = 150 s.

Lần trước mình nói nhầm chỗ kẹt là đáy khúc cong; đúng ra là gần đầu tube, x khoảng 2.9. Phép tính: thiếu 0.4 − 0.196 ≈ 0.2 m, BVC chia đôi nên mỗi con phải lùi khoảng 0.10 m ngay bước đầu. Từ đứng yên một bước chỉ đi được 0.06 m. Không có gì phá được thế kẹt: phanh thì đứng im, mà quỹ đạo phanh gửi đi vẫn làm hàng xóm thấy nguy cơ. Trong lúc đó tube trôi dần nên hai con nằm ngoài tube, và lúc này không còn gì giữ chúng tránh vật cản.

## 12. PHÁT HIỆN 3: MẤY CHỖ CHƯA KHỚP TRONG BÀI

Chú thích: Hình: t = 10 s, cạnh trên của bao lồi đi ra ngoài tube, về phía vật cản. Số lần kế hoạch có điểm ra ngoài tube: 5 ở lần chạy chính, tới 635 ở bản đích phụ lệch.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): Bao lồi cục bộ tại t = 10 s vượt ra ngoài tube.

Mấy chỗ này là do phải code nên mới đọc kỹ ra, không phải để bác bỏ bài. Bao lồi: code làm đúng như bài tả, và đo được kế hoạch có điểm ra ngoài tube thật. Dấu (25): với a_ij = Θ^{-2}(p̄_i − p̄_j), dạng in trong bài bắt UAV i nằm về phía UAV j; có test kiểm tra, nhưng chưa có code tác giả để đối chiếu. a_max: trang sau có chạy thử với 2 m/s², ca động vẫn 10/12.

## 13. ĐỔI MỘT THAM SỐ LÀ KẾT QUẢ ĐỔI HẲN (CA ĐỘNG)

Chú thích: Cột vật cản mà âm nghĩa là UAV đi vào trong vật cản. Mỗi dòng chỉ đổi một thứ so với cấu hình chính. Thời gian giải ở đây không dùng được (chạy song song 14 tiến trình). Bảng đầy đủ: artifacts/dynamic_tube_dmpc/comparison.md.

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Ba dòng đáng nói. Luôn bật BVC + tắt biến dạng: đủ 12/12 nhanh nhất, d_min đúng 0.400, nhưng UAV đi xuyên vật cản 0.65 m vì không còn gì đẩy UAV tránh vật cản. Luôn bật BVC mà còn biến dạng: tube trượt đi bỏ UAV lại, 8/12 và có chạm vật cản. Tầm nhìn 1.0 m: đủ 12/12 nhưng chậm, 57.4 s, d_min 0.287. Tóm lại kết quả rất nhạy với mấy tham số bài không cho, nên chưa thể đánh giá phương pháp gốc chỉ từ một bộ tham số.

## 14. KẾT LUẬN VÀ VIỆC TIẾP THEO

Chú thích: Tiếp theo: thử thêm cách xếp đàn và kịch bản vật cản khác (E5b); bấm thử replay trên trình duyệt; so với hướng A (horizon + lập lại RRT*) và C2 (giao tube cho đàn đang bay) (E6, docs/dynamic_tube/ISSUES.md).

Nguồn: Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json

Chốt khoảng 1 phút. Điều rút ra cho đề tài chính: tube đúng về hình học thì chưa đủ để nói cả đàn an toàn; cần thêm ràng buộc hoặc cơ chế giữ UAV khi tube thay đổi, đúng câu hỏi của hướng C2. Kết quả chỉ đúng trong phạm vi bộ thử này, không gọi là tái hiện y hệt Bảng 2. Nếu thầy hỏi sửa thế nào: có thể thử luôn bật BVC kèm ràng buộc UAV–vật cản, hoặc giới hạn tube không được trôi xa khỏi UAV; cả hai chưa thử.
