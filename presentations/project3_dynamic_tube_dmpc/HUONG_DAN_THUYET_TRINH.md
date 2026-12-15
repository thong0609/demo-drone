# Hướng dẫn thuyết trình — Dynamic Tube DMPC (bản thực nghiệm)

File slide: [Project-III-Dynamic-Tube-DMPC-thuc-nghiem.pptx](Project-III-Dynamic-Tube-DMPC-thuc-nghiem.pptx)
(16 trang: trang mở đầu, bìa, rồi 14 trang nội dung).

Cách dùng file này: đọc phần **0** trước để nắm các từ hay gặp. Sau đó mỗi trang có 4 mục:

- **Trên slide có gì**: để biết mình đang chỉ vào cái gì.
- **Hiểu cho chắc**: giải thích kỹ hơn, chỉ để bạn đọc, không cần nói hết ra.
- **Nói gì**: lời nói mẫu, khoảng 1–1.5 phút mỗi trang.
- **Nếu thầy hỏi**: câu hỏi hay gặp và cách trả lời.

Tổng thời gian khoảng 20 phút. Phần lý thuyết (trang 1–4) nói nhanh, khoảng 5 phút. Dành thời gian cho trang 7–13.

Chi tiết sâu hơn, kèm ví dụ số: [GUIDE_DYNAMIC.md](../../docs/experiments/dynamic_tube_dmpc/GUIDE_DYNAMIC.md).
Tham số và kết quả đầy đủ: [IMPLEMENTATION.md](../../docs/experiments/dynamic_tube_dmpc/IMPLEMENTATION.md).

---

## 0. Các từ cần nắm trước

| Từ | Hiểu đơn giản |
|---|---|
| **Tube** | Hành lang được phép bay, giống một cái ống. Có đường tâm và bán kính. Cả đàn dùng chung một tube. |
| **Đường tâm, waypoint** | Đường tâm là trục giữa tube. Nó được lưu thành dãy điểm cách nhau 0.25 m, gọi là waypoint. Muốn tube cong ra thì dịch các waypoint. |
| **MPC** | Mỗi chu kỳ tính trước một chuỗi lệnh cho vài giây tới, nhưng chỉ dùng lệnh đầu. Chu kỳ sau tính lại từ đầu. |
| **DMPC** | MPC phân tán: mỗi UAV tự giải bài toán của mình, chỉ cần biết quỹ đạo dự báo của hàng xóm. |
| **h, K** | h = 0.2 s là một chu kỳ. K = 15 là số bước nhìn trước, tức nhìn trước 3 s. |
| **QP** | Bài tối ưu bậc hai có ràng buộc tuyến tính. Mỗi UAV giải một QP mỗi chu kỳ để ra chuỗi gia tốc. |
| **QP vô nghiệm** | Không có chuỗi gia tốc nào thỏa hết các ràng buộc cùng lúc. Khi đó code cho UAV phanh. |
| **APT** | Quỹ đạo dự báo mà mỗi UAV gửi cho hàng xóm, tức là "tôi định đi thế này". |
| **BVC** | Một đường thẳng chia đôi khoảng giữa hai UAV, có chừa khoảng an toàn. Mỗi con phải ở bên phía của mình. Đây là ràng buộc tránh nhau. |
| **r′_min = 0.4 m** | Khoảng cách tối thiểu giữa hai UAV. Gần hơn mức này là coi như vi phạm. |
| **d_min** | Khoảng cách gần nhất giữa hai UAV bất kỳ trong cả lần chạy. Muốn an toàn thì phải ≥ 0.4 m. |
| **s_margin** | (d_min − 0.4) / 0.4. Dương là an toàn, âm là có lúc quá gần. |
| **Bao lồi** | Hình đa giác lồi nhỏ nhất bọc quanh một đoạn tube. Mỗi cạnh của nó thành một ràng buộc tuyến tính trong QP. |
| **δ_safe** | Vùng ảnh hưởng quanh vật cản. Waypoint nào nằm trong vùng này thì bị đẩy ra. Ở đây là 3.15 m tính từ tâm vật cản. |
| **Ablation** | Chạy lại, mỗi lần chỉ đổi một thứ, để xem thứ đó ảnh hưởng thế nào. |
| **Adaptation** | Mình tự code lại theo bài và tự chọn những tham số bài không cho. Không phải tái hiện y hệt bài. |

Ba câu nên thuộc lòng:

1. "Bài không công bố code, nên em tự code lại theo bài và tự chọn các tham số bài không cho."
2. "Phần tube né vật cản chạy tốt. Chỗ yếu là phần tránh nhau: bật muộn quá nên QP hay vô nghiệm."
3. "Kết quả chỉ đúng với bộ tham số em chọn, nên em chưa kết luận là bài sai."

---

## Trang mở đầu và bìa (trang 1–2 của file)

Giới thiệu tên bài: *Safe Swarm Navigation in Constrained Environments: A Dynamic Tube-Based Distributed MPC Approach*, của Dai, Liao, Chen, đăng trên Drones năm 2026.

**Nói gì:** "Hôm nay em báo cáo tiếp bài phụ của Dai và cộng sự. Lần trước em mới đọc phương pháp. Lần này em đã tự code lại và chạy kịch bản vật cản động của bài."

---

## Trang 1 — Bài toán: cả đàn bay qua hành lang hẹp

**Trên slide có gì:** Hình 4(a) của bài vẽ một tube cong, các UAV và vật cản màu tím. Bên phải có 3 ô: vật cản đi vào, UAV tránh nhau, đã chạy thử. Dòng chữ đậm: phải làm được cả ba việc là không chạm vật cản, không ra khỏi tube, không đâm nhau.

**Hiểu cho chắc:**
- Tube là hành lang chung, không phải quỹ đạo của một con. Mỗi UAV tự chọn đường đi bên trong.
- Bài này khó ở chỗ có hai kiểu va chạm cùng lúc: với vật cản (môi trường) và giữa các UAV với nhau. Tube lại hẹp nên càng khó.

**Nói gì:** "Bài toán là đưa cả đàn qua một hành lang hẹp. Khó ở chỗ vật cản có thể đi vào hành lang, nên tube phải đổi hình. Trong khi đó các UAV phải tránh nhau trong một không gian chật. Phải làm được cả ba việc cùng lúc."

**Nếu thầy hỏi:**
- *Tube này lấy ở đâu ra?* Bài coi như đã có sẵn một tube ban đầu. Bài chỉ lo sửa tube khi có vật cản và điều khiển đàn bay trong đó.

---

## Trang 2 — Mỗi chu kỳ, mỗi UAV làm 4 việc

**Trên slide có gì:** 4 ô nối bằng mũi tên: sửa tube → lấy đoạn tube → xem hàng xóm → giải QP rồi bay. Ô xanh bên dưới: bay xong một bước thì đo lại, gửi APT, rồi lặp lại.

**Hiểu cho chắc:**
- **Việc 1, sửa tube:** vật cản tới gần thì đẩy đường tâm ra (trang 3).
- **Việc 2, lấy đoạn tube:** UAV không cần cả tube, chỉ cần đoạn trước mặt. Đoạn đó được bọc bằng bao lồi, mỗi cạnh là một ràng buộc.
- **Việc 3, xem hàng xóm:** đọc APT của hàng xóm. Nếu dự báo sắp gần quá thì bật ràng buộc tránh nhau BVC (trang 4).
- **Việc 4, giải QP:** ra 15 bước gia tốc nhưng chỉ dùng bước đầu, 0.2 s sau lại tính lại.
- UAV được coi là chất điểm: biết vị trí và vận tốc, điều khiển bằng gia tốc. Đây là mô hình "tích phân kép" của bài.
- Bài giả sử cả đàn gửi nhận APT cùng một lúc. Code của mình cũng làm vậy.

**Nói gì:** "Mỗi 0.2 giây, mỗi UAV làm 4 việc. Hai việc đầu lo vật cản: sửa tube rồi lấy đoạn tube trước mặt. Việc thứ ba lo tránh nhau. Việc cuối gom hết vào một bài QP để ra lệnh gia tốc. Bay xong một bước thì đo lại và lặp lại. Code của em làm đúng vòng này cho cả 12 UAV."

**Nếu thầy hỏi:**
- *Sao tính 15 bước mà chỉ dùng 1?* Đó là cách của MPC. Nhìn trước để không bị bất ngờ, nhưng thông tin thay đổi liên tục nên mỗi chu kỳ tính lại.
- *Phân tán ở đây là sao?* Mỗi UAV giải bài của riêng nó. Nó chỉ cần quỹ đạo dự báo của hàng xóm, không cần một máy trung tâm giải cho cả đàn.

---

## Trang 3 — Phần 1: tube cong ra để né vật cản

**Trên slide có gì:**
- Trái: Hình 3, mũi tên đỏ là lực đẩy ảo làm thành tube cong ra.
- Phải: Hình 4(b), tube cục bộ và bao lồi trước và sau khi vật cản tới.

**Hiểu cho chắc:**
- **Cách tube cong ra:**
  - Waypoint nào nằm trong vùng ảnh hưởng δ_safe của vật cản thì bị đẩy ra xa. Càng gần vật cản thì đẩy càng mạnh.
  - Sau đó lọc Gaussian, tức là lấy trung bình có trọng số với các điểm lân cận, để tube mượt lại, không bị gãy.
- **Lực đẩy chỉ để sửa hình tube.** Nó không tác động trực tiếp lên UAV. UAV chỉ biết "tube giờ nằm ở đây".
- **Bao lồi:** lấy đoạn tube trong tầm nhìn 1.5 m, bọc lại bằng đa giác lồi. Mỗi cạnh là một bất đẳng thức "vị trí phải nằm bên trong cạnh này". Nhờ vậy ràng buộc là tuyến tính và QP giải nhanh.
- **Hai điểm cần nhớ, sẽ dùng ở phần sau:**
  1. Đoạn tube cong thì bao lồi có thể lòi ra ngoài tube (trang 12).
  2. Trong QP **không có ràng buộc nào với vật cản**. UAV tránh vật cản hoàn toàn nhờ tube đã cong ra.
- Bài không cho mấy hệ số: độ mạnh lực đẩy, bước dịch mỗi chu kỳ, độ rộng bộ lọc. Mình phải tự chọn (trang 5).

**Nói gì:** "Phần một của bài: vật cản tới gần thì đẩy các điểm trên đường tâm ra xa, rồi làm mượt lại, nên tube cong ra né vật cản. Mỗi UAV chỉ lấy đoạn tube trước mặt, bọc bằng bao lồi, và mỗi cạnh thành một ràng buộc trong QP. Có một điểm quan trọng: QP không có ràng buộc nào với vật cản. Chỉ có tube giữ UAV tránh vật cản."

**Nếu thầy hỏi:**
- *Công thức lực đẩy thế nào?* Lực là gradient âm của thế đẩy. Thế đẩy chỉ khác 0 trong vùng δ_safe và lớn dần khi lại gần vật cản (công thức 28–29). Sau đó lọc Gaussian (công thức 30). Chi tiết ở IMPLEMENTATION.md.
- *Cái này có giống chạy lại RRT\* như hướng A không?* Không. Ở đây tube được bẻ cong cục bộ từ tube cũ, không tìm đường mới.

---

## Trang 4 — Phần 2: sắp gần nhau thì mới bật tránh nhau

**Trên slide có gì:**
- Hình 2 của bài. Bên trái: chia vùng cố định giữa hai UAV, làm chúng bị bó. Bên phải: chỉ bật khi dự báo có va chạm.
- Hai ô bên dưới: ý của tác giả, và cách gom các ràng buộc vào QP.

**Hiểu cho chắc:**
- **Ý tác giả:** nếu bật BVC cho mọi cặp UAV ở mọi bước, tube hẹp sẽ bị chia nhỏ quá và QP khó có nghiệm. Nên tác giả chỉ bật khi cần.
- **Khi nào bật:** xét APT của hai UAV. Nếu ở bước dự báo k nào đó chúng cách nhau dưới 0.4 m, thì bật BVC cho cặp đó từ bước k tới hết 15 bước.
- **QP gồm những gì:**
  - Mục tiêu: tiến tới đích, gia tốc nhỏ, lệnh không đổi đột ngột.
  - Ràng buộc: ở trong bao lồi của tube, BVC với các cặp đã bật, |v| ≤ 1 m/s, |u| ≤ 3 m/s².
- **Công thức (25) trong bài bị in ngược dấu.** Nếu làm đúng như in thì ràng buộc kéo hai UAV lại gần nhau. Code dùng dạng đúng và có test kiểm tra.
- Bài không nói QP vô nghiệm thì làm gì. Code chọn cho UAV phanh và gửi quỹ đạo phanh cho hàng xóm.

**Nói gì:** "Phần hai: tác giả không bật ràng buộc tránh nhau cho mọi cặp. Chỉ khi quỹ đạo dự báo của hai UAV sắp gần hơn 0.4 m thì mới bật. Lý do là bật hết thì tube hẹp quá, khó có nghiệm. Cuối cùng mọi thứ gom vào một bài QP. Có một điểm em xin để ý: chính ý tưởng bật muộn này lại gây vấn đề trong thực nghiệm, em sẽ nói ở trang 10."

**Nếu thầy hỏi:**
- *Sao biết (25) ngược dấu?* Thử một ví dụ: hai UAV ở (0,0) và (0.5,0). Dạng in trong bài bắt UAV thứ nhất nằm về phía UAV thứ hai, tức là lại gần nhau. Dạng đúng cho x ≤ 0.05, tức là lùi ra. Có test trong code. Nhưng chưa có code tác giả để đối chiếu.
- *QP vô nghiệm thì sao?* Bài không nói. Em chọn phanh, và mọi lần phanh đều được đếm trong kết quả.

---

## Trang 5 — Thực nghiệm: cái nào theo bài, cái nào tự chọn

**Trên slide có gì:** Hai cột. Cột trái xanh là những gì theo bài. Cột phải vàng là những gì tự chọn vì bài không cho. Dòng dưới: hệ số đẩy chỉ chỉnh một lần.

**Hiểu cho chắc:**
- **Theo bài:** mô hình và QP; h = 0.2 s, K = 15, v_max = 1, a_max = 3, r′_min = 0.4; 12 UAV; tube dài 19.5 m, R = 1 m; 2 vật cản đi 0.3 m/s rồi dừng.
- **Tự chọn:**
  - Hệ số đẩy γ = 1, ζ = 0.1, α = 0.3. Mỗi chu kỳ một waypoint dịch tối đa 0.1 m. Lọc ±4 điểm.
  - Trọng số trong hàm mục tiêu.
  - Tầm nhìn 1.5 m, bao lồi tối đa 8 đỉnh.
  - Cỡ và đường đi của vật cản ước từ Hình 8 của bài.
- **Cách chỉnh hệ số đẩy (quan trọng, để chứng tỏ không "chỉnh cho đẹp"):**
  - Chỉnh đúng một lần, khi chạy tube với vật cản mà chưa có UAV.
  - Bộ đầu tiên chậm quá, vật cản đi xuyên qua tube.
  - Bộ đang dùng giữ tube cách vật cản ít nhất 0.64 m.
- **a_max:** Bảng 1 ghi 3, văn bản ghi 2. Mình chọn 3, và có chạy thêm với 2 (trang 13).
- **Code:** Python, numpy/scipy, 14 test. Mô phỏng 2D, không nhiễu, đo đạc hoàn hảo.
- Solver đầu tiên không hội tụ, nên mình bỏ hết kết quả lần đầu và đổi sang phương pháp điểm trong.

**Nói gì:** "Bài không có code, nên em tự code lại. Cột trái là những gì em lấy đúng theo bài. Cột phải là những gì bài không cho, em phải tự chọn. Riêng hệ số đẩy tube, em chỉ chỉnh một lần, lúc chưa có UAV, để tube né được vật cản. Em không chỉnh theo kết quả của đàn."

**Nếu thầy hỏi:**
- *Sao không gọi là tái hiện?* Vì nhiều tham số là em tự chọn. Kết quả khác bài chưa chắc là do bài sai.
- *Sao làm 2D?* Để làm trước cho đơn giản. Bài có cả 3D. Đó là giới hạn của bản này.

---

## Trang 6 — Kịch bản động: 12 UAV, 2 vật cản cắt ngang tube

**Trên slide có gì:** Hình trạng thái ban đầu:
- 12 chấm xanh ở đầu tube.
- Hai vật cản đỏ, mũi tên là đường đi, dấu x là chỗ dừng.
- Vòng đứt là vùng ảnh hưởng δ_safe.

**Hiểu cho chắc:**
- Vật cản 1 đi từ trên xuống ở x = 8. Vật cản 2 đi từ dưới lên ở x = 16. Cả hai đi 0.3 m/s, dừng ở khoảng 13–14 s.
- δ_safe = 3.15 m = bán kính tube 1.0 + bán kính vật cản 0.65 + ngưỡng 1.5 m mà bài nêu.
- Đích của mỗi UAV gắn theo tube: tube cong thì đích cũng đi theo.
- Đàn xếp 4 cột × 3 làn. Con ở hàng đầu nhận đích xa nhất để không cắt đường nhau.
- Chạy tối đa 150 s. Tới đích nghĩa là cách đích dưới 0.2 m.

**Nói gì:** "Đây là kịch bản động. 12 UAV xuất phát ở đầu tube. Hai vật cản cắt ngang tube, một từ trên, một từ dưới, rồi dừng lại. Vòng đứt là vùng mà vật cản bắt đầu đẩy tube."

---

## Trang 7 — Kết quả 1: tube né được vật cản

**Trên slide có gì:** 3 khung phóng to quanh vật cản 1 ở t = 2, 8, 14 s. Bên phải 3 con số lớn.

**Hiểu cho chắc:**
- **4.31 m:** đường tâm bị đẩy xa nhất 4.31 m, ở chỗ x ≈ 8.1. Cỡ này giống Hình 8 của bài.
- **0.64 m:** tube luôn cách vật cản ít nhất 0.64 m.
- **0.93 m:** UAV luôn cách mặt vật cản ít nhất 0.93 m, tức là **không con nào chạm vật cản**.
- Hai số dưới là mình đo thêm. Bảng 2 của bài không có.
- Một điểm phụ: vật cản dừng rồi mà tube vẫn trôi nhẹ, trung bình 0.22 m trong 80–150 s, do lực đẩy và bộ lọc kéo qua kéo lại. Điểm này liên quan tới trang 11.

**Nói gì:** "Nói cái tốt trước: phần tube cong ra chạy đúng ý. Đường tâm bị đẩy xa nhất 4.3 m, tube luôn cách vật cản hơn 0.6 m, và không UAV nào chạm vật cản."

**Nếu thầy hỏi:**
- *Có phải do chỉnh tham số không?* Có chỉnh, nhưng chỉ một lần, lúc chưa có UAV. Với bộ đầu tiên thì vật cản đi xuyên tube.

---

## Trang 8 — Diễn biến theo thời gian

**Trên slide có gì:** 5 ảnh chụp ở t = 5, 10, 14, 25, 40 s. Bên phải 5 mốc thời gian: mốc đỏ là chuyện xấu, mốc xanh là chuyện tốt.

**Hiểu cho chắc:**
- **0–3.5 s:** cứ cách một chu kỳ là cả 12 QP vô nghiệm. Đây là dao động bật–tắt (trang 10).
- **5.6 s:** UAV 6 và 9 chỉ cách nhau 0.196 m, ở gần đầu tube (x ≈ 2.9). Đây là d_min của cả lần chạy.
- **13–14 s:** vật cản dừng, tube bị đẩy xa nhất.
- **24–34 s:** 10 con tới đích.
- **150 s:** UAV 6 và 9 vẫn kẹt, lại còn nằm ngoài tube 0.31 m và 0.46 m (trang 11).
- Không có nhiễu hay số ngẫu nhiên, chạy lại sẽ ra đúng kết quả này.

**Nói gì:** "Theo thời gian: lúc đầu có dao động. Ở giây 5.6 hai UAV 6 và 9 sát nhau còn 0.196 m. Vật cản dừng ở khoảng giây 14. Mười con tới đích trong khoảng 24 đến 34 giây. Còn hai con kẹt tới hết 150 giây, và cuối cùng nằm ngoài tube."

---

## Trang 9 — So với Bảng 2 của bài (ca động)

**Trên slide có gì:** Bảng 3 cột: chỉ số, số của bài, số mình chạy. Chữ đỏ là chỗ lệch xa bài.

**Hiểu cho chắc:**

| Chỉ số | Bài | Mình | Ý nghĩa |
|---|---|---|---|
| Tới đích | 12/12 | 10/12 | 2 con kẹt |
| Thời gian xong | 49.2 s | — | Chưa xong hết nên không có số; 10 con xong trong 24–34 s |
| d_min | 0.4062 m | 0.196 m | Chỉ bằng một nửa ngưỡng 0.4 m |
| s_margin | +1.54 % | −50.9 % | Âm tức là có lúc quá gần |
| QP vô nghiệm | không báo | 1672 / 9000 | Khoảng 19 % số lần giải |
| UAV cách thành tube | > 0 | −0.461 m | Có con ra ngoài tube |
| UAV cách vật cản | không báo | 0.930 m | Không chạm |
| Thời gian giải QP | 1.46 hoặc 2.95 / 43.8 ms | 8.1 / 115 ms | Không so thẳng được |

- "Vô nghiệm thật": mỗi lần QP thất bại, mình kiểm lại bằng một bài LP riêng (scipy HiGHS). Nếu LP cũng nói vô nghiệm thì đúng là không có lời giải, không phải do solver dở.
- **Thời gian:** bài dùng MATLAB trên máy i7-13700KF, mình dùng Python trên laptop, nên không so được. Bài tự ghi lệch nhau: Bảng 2 ghi 1.46 ms, văn bản ghi 2.95 ms.
- ⚠️ **Lưu ý riêng cho bạn:** summary.json hiện tại ghi 8.1 / 115 ms, nhưng IMPLEMENTATION.md ghi 4.6 / 35 ms từ một lần chạy riêng trước đó. Nên chạy lại ca động một mình để chốt số trước khi trình bày. Nếu thầy hỏi thì nói thật là số này chưa chốt.

**Nói gì:** "So với bài: với bộ tham số em chọn, không đạt được mức an toàn như bài báo cáo. Hai con không tới đích. Khoảng cách gần nhất chỉ 0.196 mét, một nửa ngưỡng. Có 1672 lần QP vô nghiệm thật. Nhưng không con nào chạm vật cản. Thời gian giải thì không so trực tiếp được vì khác máy và khác ngôn ngữ."

**Nếu thầy hỏi:**
- *Vậy bài sai à?* Chưa nói vậy được. Nhiều tham số là em tự chọn. Trang 13 cho thấy chỉ đổi một tham số là kết quả đổi hẳn.

---

## Trang 10 — Phát hiện 1: bật tránh nhau muộn quá nên vô nghiệm

**Trên slide có gì:**
- Đồ thị trên: d_min theo thời gian, vạch đỏ là 0.4 m.
- Đồ thị dưới: số QP vô nghiệm mỗi chu kỳ.
- Bên phải: 5 bước giải thích vòng luẩn quẩn.

**Hiểu cho chắc:**
- **Con số then chốt:** từ đứng yên, một bước UAV chỉ đi được ½·a_max·h² = ½·3·0.2² = **0.06 m**.
- **Vòng luẩn quẩn:**
  1. Dự báo hai con sắp dưới 0.4 m → bật BVC.
  2. Lúc này quỹ đạo cũ của chính nó đã vi phạm BVC, vì nó đã quá gần rồi.
  3. BVC đòi lùi nhiều hơn 0.06 m ngay bước đầu → không làm được → vô nghiệm → phanh.
  4. Phanh xong thì dự báo không còn nguy cơ → tắt BVC.
  5. Lại tiến vào → lại bật → cứ thế bật rồi tắt.
- Trên đồ thị dưới, 3.5 s đầu là răng cưa đều: cứ cách một chu kỳ cả 12 QP vô nghiệm.
- Tên gọi chuẩn: **mất tính khả thi đệ quy**. Nghĩa là có nghiệm ở chu kỳ này không bảo đảm có nghiệm ở chu kỳ sau.
- Nếu bật BVC luôn từ đầu thì quỹ đạo cũ luôn thỏa ràng buộc tránh nhau, nên không bị chuyện này. Nhưng ở ca động bản đó lại thua vì lý do khác (trang 13).
- Bật sớm hơn 0.1 m chỉ đỡ chút ít (d_min 0.237).
- Điều này ngược với ý của Hình 2: tác giả bật muộn để dễ có nghiệm, nhưng thực tế lại khó có nghiệm hơn.

**Nói gì:** "Phát hiện thứ nhất. Đợi dự báo dưới 0.4 mét mới bật tránh nhau thì thường đã muộn. Từ đứng yên, một bước UAV chỉ đi được 6 cm. Nếu BVC đòi lùi nhiều hơn thì QP vô nghiệm, UAV phanh. Phanh xong hết nguy cơ thì BVC tắt, UAV lại tiến vào, và cứ bật rồi tắt như vậy. Đồ thị dưới là răng cưa đều trong 3.5 giây đầu."

**Nếu thầy hỏi:**
- *Sao lại là 0.06 m?* Đi từ đứng yên với gia tốc lớn nhất 3 m/s² trong 0.2 s thì quãng đường là ½·a·t² = 0.06 m.
- *Sửa thế nào?* Có thể bật BVC luôn, hoặc bật sớm hơn nhiều. Nhưng bật luôn thì ở ca động lại có vấn đề khác. Em chưa thử cách sửa triệt để.

---

## Trang 11 — Phát hiện 2: UAV 6 và 9 kẹt, tube trôi đi bỏ lại

**Trên slide có gì:** Hai khung: ở t = 14 s hai con đứng sát nhau trong tube; ở t = 150 s chúng vẫn ở chỗ cũ nhưng tube đã trôi đi. Ô vàng giải thích vì sao kẹt.

**Hiểu cho chắc:**
- Hai con cách nhau 0.196 m, thiếu khoảng 0.2 m so với 0.4 m. BVC chia đôi phần thiếu nên **mỗi con phải lùi ≈ 0.10 m ngay bước đầu**.
- Nhưng một bước chỉ đi được 0.06 m, nên vô nghiệm **735 chu kỳ liền**, tức gần 150 s.
- Vô nghiệm thì phanh, nên hai con đứng im. Quỹ đạo phanh gửi đi vẫn làm con kia thấy nguy cơ, nên không con nào thoát được.
- Trong lúc đó tube trôi nhẹ (trang 7), nên hai con dần nằm ngoài tube 0.31 m và 0.46 m.
- Ra ngoài tube thì bao lồi không chứa UAV nữa, QP lại càng vô nghiệm.
- **Bài không có ràng buộc UAV–vật cản, cũng không có cách kéo UAV về lại tube.** UAV ngoài tube thì không còn gì bảo vệ nó khỏi vật cản.
- Liên hệ đề tài chính, hướng C2: giao tube mới cho một đàn đang bay. Đây chính là câu hỏi đó.
- Lần trước mình nói nhầm chỗ kẹt là đáy khúc cong. Đúng ra là gần đầu tube, x ≈ 2.9.

**Nói gì:** "Phát hiện thứ hai. Hai con số 6 và 9 cách nhau 0.196 mét. Muốn đủ 0.4 mét thì mỗi con phải lùi 10 cm ngay bước đầu, nhưng chỉ đi được 6 cm. Vậy là vô nghiệm 735 chu kỳ liền, hai con đứng im. Trong lúc đó tube trôi đi, bỏ hai con lại bên ngoài. Bài không có cách nào kéo UAV về tube. Chỗ này liên quan trực tiếp tới hướng C2 của đề tài em."

**Nếu thầy hỏi:**
- *Tube trôi vì sao?* Biến dạng được cộng dồn qua từng chu kỳ. Sau khi vật cản dừng, lực đẩy và bộ lọc vẫn kéo qua kéo lại một chút. Bài không nói tube có quay về hình cũ hay không.

---

## Trang 12 — Phát hiện 3: mấy chỗ chưa khớp trong bài

**Trên slide có gì:** Hình ở t = 10 s: bao lồi màu xanh lá có cạnh trên đi ra ngoài tube, về phía vật cản. Bên phải là 4 ô.

**Hiểu cho chắc:**
1. **Bao lồi lòi ra ngoài tube:** bài nói bao lồi nằm trong tube, nhưng với đoạn cong thì không đúng. Hình là phản ví dụ. Số lần kế hoạch có điểm ra ngoài tube: 5 ở lần chạy chính, tới 635 ở một bản ablation.
2. **Không có ràng buộc vật cản:** đã nói ở trang 3.
3. **Công thức (25) ngược dấu:** đã nói ở trang 4.
4. **Số liệu lệch nhau:** a_max là 3 ở Bảng 1 nhưng 2 ở mục 4.1; thời gian giải trung bình là 1.46 ms ở Bảng 2 nhưng 2.95 ms trong văn bản.

**Nói gì:** "Phát hiện thứ ba là mấy chỗ chưa khớp em thấy khi code. Bao lồi của đoạn cong có thể lòi ra ngoài tube, hình bên là ví dụ. QP không có ràng buộc với vật cản. Công thức 25 bị in ngược dấu. Và một số số liệu trong bài không khớp nhau. Mấy điểm này là do phải code nên mới đọc kỹ ra, em không có ý bác bỏ bài."

---

## Trang 13 — Đổi một tham số là kết quả đổi hẳn

**Trên slide có gì:** Bảng 10 dòng, mỗi dòng chỉ đổi một thứ so với cấu hình chính. Đỏ là UAV đi vào trong vật cản (số âm). Xanh là đủ 12/12.

**Hiểu cho chắc:**
- **Luôn bật BVC + tắt biến dạng:** đủ 12/12 nhanh nhất (20.8 s), d_min đúng 0.400, nhưng UAV đi xuyên vật cản 0.65 m. Tube không cong nữa thì không còn gì đẩy UAV tránh vật cản. Đây là bằng chứng mạnh nhất cho chuyện "chỉ có tube giữ UAV tránh vật cản".
- **Luôn bật BVC (còn biến dạng):** 8/12 và có chạm vật cản. Tube trượt đi bỏ UAV lại.
- **Tắt biến dạng tube:** 10/12 và chạm vật cản.
- **Tầm nhìn 1.0 m:** đủ 12/12 nhưng chậm (57.4 s) và d_min 0.287.
- **Đích phụ lệch theo từng UAV:** tệ nhất, 7/12 và chạm vật cản.
- **a_max = 2:** vẫn 10/12, không khác nhiều.
- **Kết luận của bảng:** không có bản nào vừa đủ 12/12, vừa d_min ≥ 0.4, vừa không chạm vật cản. Kết quả rất nhạy với tham số bài không cho.
- Cột thời gian không đưa vào, vì ablation chạy song song 14 tiến trình nên thời gian bị chậm đi.

**Nói gì:** "Em chạy thêm, mỗi lần chỉ đổi một thứ. Ví dụ bật BVC luôn và tắt biến dạng thì đủ 12 con, khoảng cách đúng 0.4, nhưng UAV đi xuyên vật cản. Không có bản nào đạt cả ba điều kiện. Nghĩa là kết quả rất nhạy với các tham số bài không cho, nên em chưa thể đánh giá phương pháp gốc chỉ từ một bộ tham số."

**Nếu thầy hỏi:**
- *Cột UAV–vật cản âm là sao?* Là UAV đi vào bên trong vật cản. −0.65 m tức là vào sâu 0.65 m tính từ mặt vật cản.

---

## Trang 14 — Kết luận và việc tiếp theo

**Trên slide có gì:** Ô "ba điều rút ra", ô "giới hạn", và dòng chốt.

**Hiểu cho chắc:**
- **Ba điều rút ra:**
  1. Bật tránh nhau muộn thì hay vô nghiệm, đàn bị giật bật–tắt.
  2. Chỉ có tube giữ UAV tránh vật cản. Tube trôi đi là bỏ UAV lại luôn.
  3. Kết quả rất nhạy với tham số bài không cho, nên chưa kết luận về bài gốc được.
- **Giới hạn:** làm 2D, tham số tự chọn, mô hình lý tưởng không nhiễu, mới một kịch bản và một đội hình, thời gian đo bằng Python.
- **Việc tiếp theo** (không còn trên slide, nói miệng):
  - Thử thêm cách xếp đàn và kịch bản vật cản khác.
  - Bấm thử replay trên trình duyệt.
  - So với hướng A của mình (horizon + lập lại RRT\*) và hướng C2 (giao tube cho đàn đang bay).

**Nói gì:** "Tóm lại: phần tube né vật cản chạy tốt. Chỗ yếu là phần tránh nhau và chuyện QP vô nghiệm. Điều em rút ra cho đề tài chính là tube an toàn về hình học chưa có nghĩa là cả đàn an toàn. Cần thêm cách giữ UAV khi tube thay đổi, đúng câu hỏi của hướng C2. Bước tiếp theo em thử thêm kịch bản và so với hướng A."

**Nếu thầy hỏi:**
- *Muốn sửa thì làm gì?* Có hai hướng em nghĩ tới, chưa thử: (1) bật BVC luôn và thêm ràng buộc UAV–vật cản vào QP; (2) giới hạn để tube không được trôi xa khỏi UAV.
- *Cái này giúp gì cho bài chính?* Bài chính của em cũng dùng tube động. Thí nghiệm này cho thấy chỉ chứng minh tube đúng về hình học là chưa đủ. Phải xét cả việc đàn có theo kịp tube hay không.

---

## Kiểm tra lại trước khi thuyết trình

- [ ] Chạy lại ca động một mình để chốt thời gian giải QP (8.1 hay 4.6 ms).
- [ ] Mở file bằng PowerPoint xem một lượt. File mới chỉ được kiểm bằng ảnh xem trước.
- [ ] Tự trả lời được không cần nhìn: vì sao 0.06 m? vì sao hai con kẹt? vì sao bật BVC luôn + tắt biến dạng lại đi xuyên vật cản?
