# Hướng dẫn đọc thí nghiệm ca động — Dynamic Tube DMPC

Viết ngày 2026-12-08 để ôn lại thí nghiệm. Chỉ nói về **ca động** (§4.2.2 của bài).
Số liệu lấy từ lần chạy `artifacts/dynamic_tube_dmpc/dynamic/`. Hình vẽ lại bằng
`python -m drone_bench.cli.plot_dynamic_tube_dmpc`. Chi tiết tham số và các điểm bài
viết thiếu nằm ở [IMPLEMENTATION.md](IMPLEMENTATION.md).

Đọc lần lượt 7 phần. Mỗi phần trả lời một câu hỏi.

---

## Phần 1. Thí nghiệm này hỏi điều gì?

Bài của Dai et al. trả lời câu hỏi: **đàn UAV đang bay trong tube, có vật cản đi vào
tube thì làm sao?** Cách của bài gồm hai cơ chế:

1. **Tube tự biến dạng.** Vật cản tới gần thì đường tâm tube bị "đẩy" ra xa, như một
   sợi dây đàn hồi. UAV không tự né vật cản; chúng chỉ cần ở trong tube.
2. **Mỗi UAV tự giải một bài toán tối ưu (DMPC)** để đi tiếp trong tube và không đâm
   vào nhau.

Thí nghiệm ca động kiểm tra cả hai cơ chế cùng lúc.

**Liên hệ với hướng A của bạn** (né vùng quét trong horizon):

| | Hướng A của bạn | Bài Dai |
|---|---|---|
| Biết gì về vật cản | Vị trí + vận tốc, **dự báo** H giây | Chỉ **vị trí hiện tại** |
| Tube thay đổi thế nào | Lập lại cả tuyến bằng RRT* + minimum snap | Đẩy cục bộ các waypoint đang có |
| Bao lâu một lần | Mỗi lần cập nhật (1 s trong thí nghiệm) | Mỗi chu kỳ 0.2 s, liên tục |
| Có xét đàn đang bay không | Chưa (để ở C2) | Có: DMPC chạy cùng lúc với tube đang đổi |

---

## Phần 2. Kịch bản: có những gì trên sân?

![Kịch bản lúc bắt đầu](figures/dyn_1_scenario.png)

- **Tube:** ban đầu là đường thẳng dài 19.5 m dọc trục x, bán kính danh định R = 1 m.
  Tâm UAV phải cách đường tâm ≤ **R_tube = 0.8 m** (đường đỏ). Lấy 1 − 0.2 vì mỗi UAV
  có bán kính an toàn r'_min/2 = 0.2 m.
- **12 UAV** xếp lưới 4 cột × 3 hàng ở đầu tube (x ≈ 0.4–2.2 m), cách nhau 0.5–0.6 m.
  Đích của chúng là lưới tương tự ở cuối tube.
- **2 vật cản** hình tròn bán kính 0.65 m, đi 0.3 m/s:
  - Vật cản 1: từ (8, 3) đi xuống, dừng ở (8, −1.2) sau 14 s.
  - Vật cản 2: từ (16, −4) đi lên, dừng ở (16, 0) sau 13.3 s.
- **Vòng nét đứt** quanh mỗi vật cản là vùng ảnh hưởng δ_safe = 3.15 m: waypoint nào
  của đường tâm nằm trong vòng này thì bị đẩy.

Những gì bài cho: số UAV, R = 1 m, R_tube = 0.8 m, tube 19.5 m, tốc độ vật cản 0.3 m/s,
ngưỡng 1.5 m. Vị trí, kích thước, đường đi của vật cản là **mình ước lượng từ Hình 8**.

---

## Phần 3. Một chu kỳ 0.2 s diễn ra thế nào?

Đây là Algorithm 1 của bài. Mỗi 0.2 s lặp lại các bước sau:

```text
1. Cập nhật vị trí vật cản
2. Biến dạng tube (Phần 4)
3. Với từng UAV, cùng lúc:
   a. Chọn đích phụ g_i: waypoint trên đường tâm, mỗi 2 m một điểm
   b. Lấy đoạn tube quanh mình (FOV 1.5 m), dựng bao lồi (Phần 5)
   c. Đọc quỹ đạo dự báo hàng xóm gửi ở chu kỳ trước (APT)
   d. Kiểm tra nguy cơ va chạm, bật ràng buộc tránh nhau nếu cần (Phần 6)
   e. Giải QP → chuỗi 15 gia tốc cho 3 s tới
4. Mọi UAV thực hiện gia tốc đầu tiên trong 0.2 s
5. Mỗi UAV gửi quỹ đạo dự báo mới cho hàng xóm
```

Điểm cần nhớ: **UAV tính 3 s tới nhưng chỉ làm 0.2 s đầu**, rồi tính lại. Đó là
"receding horizon" của MPC.

---

## Phần 4. Tube biến dạng như thế nào? (công thức 28–30)

![Tube bị đẩy](figures/dyn_3_deformation.png)

Đường tâm là chuỗi 79 waypoint cách nhau 0.25 m. Mỗi chu kỳ:

**Bước 1 — lực đẩy.** Với waypoint l cách tâm vật cản d ≤ δ_safe:

$$
f = \frac{\gamma}{\delta_{safe}\,(\tilde d+\zeta)^2}\cdot\frac{l-c}{d},\qquad \tilde d=\frac{d}{\delta_{safe}}
$$

Hướng: từ tâm vật cản ra ngoài. Độ lớn: càng gần càng mạnh.

**Bước 2 — dịch waypoint:** l' = l + α·f, nhưng không quá 0.1 m mỗi chu kỳ.

**Ví dụ số** (γ = 1, ζ = 0.1, α = 0.3, δ_safe = 3.15 m):

| Khoảng cách d tới tâm vật cản | d̃ | Độ lớn lực | Dịch α·f | Sau giới hạn 0.1 m |
|---:|---:|---:|---:|---:|
| 2.0 m | 0.635 | 0.588 | 0.176 m | **0.1 m** |
| 3.0 m | 0.952 | 0.287 | 0.086 m | 0.086 m |
| 3.2 m | > 1 | 0 | 0 | 0 |

**Bước 3 — làm trơn (30):** lấy trung bình có trọng số Gauss mỗi waypoint với 4 điểm
mỗi bên, để tube không gãy góc.

**Bước 4 — giữ hai đầu tube cố định.** Bán kính R_tube không đổi.

Đọc hình:
- t = 2 s: vật cản 1 còn ở trên, tube đã bắt đầu võng xuống vì nằm trong vòng δ_safe.
- t = 8 s: vật cản tới gần đường tâm cũ (chấm xám), tube đã bị đẩy xuống khoảng 2 m.
- t = 14 s: vật cản dừng ở y = −1.2; đường tâm bị đẩy xuống tới y ≈ −3.3.

Cuối lần chạy, đường tâm lệch tối đa **4.3 m** so với ban đầu, cùng cỡ với Hình 8.

**Tham số tự chọn:** bài không cho γ, ζ, α, bước dịch tối đa, độ rộng bộ lọc. Bộ đầu
mình chọn (α = 0.06, 0.05 m/chu kỳ) làm tube chậm hơn vật cản và bị vật cản vượt.
Mình chỉnh một lần, chỉ với tube và vật cản (chưa có UAV), tới khi tube tránh được
vật cản: khoảng hở tube–vật cản nhỏ nhất là 0.64 m.

**Một hiện tượng do cách hiện thực:** sau khi vật cản dừng, tube không đứng yên hẳn.
Lực đẩy và bộ lọc kéo qua lại, nên tube vẫn trôi chậm (trung bình 0.2 m trong 70 s
cuối). Bài không nói điều kiện để tube dừng biến dạng.

---

## Phần 5. Làm sao "ở trong tube" thành ràng buộc của QP? (31–32)

![Bao lồi cục bộ](figures/dyn_4_hull.png)

Tube cong không viết được thành ràng buộc tuyến tính. Bài làm như sau:

1. Lấy đoạn tube gần UAV (các waypoint trong bán kính FOV = 1.5 m).
2. Lấy các điểm biên của đoạn đó, dựng **bao lồi** (đa giác xanh lá), giữ tối đa 8 đỉnh.
3. Mỗi cạnh đa giác là một ràng buộc a'p ≤ b. Áp cho cả 15 vị trí dự báo.

**Vấn đề:** bao lồi của một đoạn tube **cong** có thể chứa phần nằm **ngoài** tube. Ở
khúc cong trong hình, cạnh trên của đa giác xanh lá (x ≈ 6.5–8.6) nằm phía trên đường
đỏ, tức ra ngoài tube về phía vật cản. Bài nói bao lồi nằm
trong tube; điều này chỉ đúng với đoạn gần thẳng. Ở ca động có 5 kế hoạch có điểm
dự báo ra ngoài tube.

---

## Phần 6. DMPC và tránh nhau (21–27, 33–39)

### 6.1. Mỗi UAV giải bài toán gì?

- **Biến cần tìm:** 15 vector gia tốc 2D = 30 số.
- **Vị trí dự báo** là hàm tuyến tính của 30 số đó (mô hình tích phân kép:
  vị trí ← vận tốc ← gia tốc).
- **Hàm mục tiêu** (cần nhỏ): cách đích phụ g_i (trọng số 1 mỗi bước, 10 ở bước cuối)
  + độ lớn gia tốc (0.05) + độ thay đổi gia tốc (0.5). Trọng số là lựa chọn.
- **Ràng buộc:** |v| ≤ 1 m/s, |a| ≤ 3 m/s², ở trong bao lồi (Phần 5), tránh nhau (6.2).

Đây là QP: hàm mục tiêu bậc hai, ràng buộc tuyến tính. Giải trung bình 4.6 ms.

### 6.2. Tránh nhau theo nguy cơ — cơ chế bài đề xuất

Mỗi UAV biết quỹ đạo dự báo cũ của chính nó và của hàng xóm (APT).

**Kiểm tra nguy cơ (26):** tìm bước k đầu tiên mà hai quỹ đạo dự báo cách nhau
≤ 0.4 m. Nếu không có bước nào thì **không bật** ràng buộc với hàng xóm đó.

**Ràng buộc BVC (24–25):** từ bước k đó tới bước 15, UAV i phải ở bên phía mình của
đường trung trực giữa hai điểm dự báo, cách đường đó ≥ 0.2 m. Hàng xóm j làm điều
tương tự ở phía bên kia, nên hai UAV cách nhau ≥ 0.4 m.

**Ví dụ:** dự báo i ở (0, 0), j ở (0.5, 0). Trung trực là x = 0.25. Ràng buộc: i có
x ≤ 0.05, j có x ≥ 0.45. Hai điểm dự báo cũ đều thỏa, nên luôn có nghiệm.

**Khi đã quá gần:** dự báo i ở (0, 0), j ở (0.3, 0). Ràng buộc: i có x ≤ −0.05, tức
phải lùi 0.05 m. Nếu bật ngay bước đầu (k = 1) mà UAV đang đứng yên, gia tốc tối đa
chỉ cho dịch ½·3·0.2² = **0.06 m**. Có 2–3 hàng xóm ép từ nhiều phía thì các nửa mặt
phẳng giao nhau **rỗng** → QP vô nghiệm.

Lưu ý: công thức (25) **in sai dấu** trong bài; nếu dùng đúng như in thì ràng buộc kéo
hai UAV lại gần nhau. Code dùng dấu đúng ý nghĩa BVC, có test chứng minh.

---

## Phần 7. Kết quả ca động: chuyện gì đã xảy ra?

![Diễn biến](figures/dyn_2_sequence.png)

### Dòng thời gian

| Thời điểm | Chuyện xảy ra |
|---|---|
| 0–3.5 s | Tube bắt đầu võng xuống ở x = 8 vì vật cản 1 đã ở trong δ_safe. Đàn **dao động bật–tắt**: cứ cách một chu kỳ thì cả 12 QP vô nghiệm (xem bên dưới) |
| 3.4 s | Lần đầu hai UAV gần nhau dưới 0.4 m |
| 5.6 s | Gần nhất: **0.196 m**, cặp UAV 6 và 9 ở x ≈ 3 |
| 10 s | Vật cản 1 tới y = 0 (đường tâm cũ); tube đã ở dưới nó, đàn đi vào khúc võng |
| 13–14 s | Hai vật cản dừng. Cặp 6–9 đã đứng yên |
| 24–34 s | **10 UAV** tới đích |
| 14–150 s | UAV 6 và 9 kẹt; tube trôi dần xuống, bỏ chúng ra ngoài tube 0.31 m và 0.46 m |

### So với bài

| | Lần chạy này | Bài |
|---|---:|---:|
| Tới đích | **10/12** | 12/12 |
| Thời gian hoàn thành | — (2 UAV không tới) | 49.2 s |
| Khoảng cách nhỏ nhất giữa UAV | **0.196 m** (ngưỡng 0.4) | 0.406 m |
| QP vô nghiệm | 1672 / 9000 lần giải | không báo |
| Khoảng cách UAV–vật cản nhỏ nhất | 0.93 m | không báo |

![Khoảng cách nhỏ nhất và số QP vô nghiệm](figures/dyn_5_dmin.png)

### Vì sao 3.5 s đầu cả đàn vô nghiệm cách chu kỳ?

Nhìn đồ thị dưới: 12, 0, 12, 0... Vòng lặp như sau:

1. Cả đàn vô nghiệm → cùng phanh, mỗi UAV phát quỹ đạo phanh (gần như đứng yên).
2. Chu kỳ sau: quỹ đạo dự báo cũ đứng yên, cách nhau 0.5–0.6 m > 0.4 m → **không ai
   bật ràng buộc tránh nhau** → cả 12 UAV cùng lập kế hoạch lao về cùng một đích phụ.
3. Quỹ đạo dự báo mới chồng lên nhau → chu kỳ kế tiếp nhiều hàng xóm cùng bật BVC từ
   những điểm đã quá gần → vô nghiệm → quay lại bước 1.

Đây là hệ quả trực tiếp của "chỉ bật khi thấy nguy cơ" cộng với cập nhật đồng bộ: mọi
UAV cùng đổi kế hoạch một lúc. Vòng lặp chỉ tan dần khi đàn giãn ra. Nó làm đàn xuất
phát rất chậm. Sau 14 s, 2 QP vô nghiệm mỗi chu kỳ chính là cặp 6–9.

### Vì sao 6 và 9 kẹt mãi?

![Cặp 6–9](figures/dyn_6_stuck.png)

1. Hai UAV cách nhau 0.196 m. Mỗi chiếc phải lùi (0.4 − 0.196)/2 ≈ 0.10 m ngay bước đầu.
2. Gia tốc chỉ cho dịch 0.06 m mỗi bước → QP vô nghiệm.
3. Bài không nói làm gì khi QP vô nghiệm. Mình chọn: phanh và đứng yên.
4. Đứng yên thì vẫn cách nhau 0.196 m → chu kỳ sau vẫn vô nghiệm → kẹt mãi
   (735 chu kỳ liên tiếp mỗi chiếc).
5. Trong lúc đó tube tiếp tục trôi, nên cuối cùng hai UAV nằm ngoài tube.

### Ba điều rút ra (trong đúng bộ tham số này)

1. **Kích hoạt theo nguy cơ có thể tự đẩy mình vào thế vô nghiệm.** Ràng buộc chỉ bật
   khi dự báo đã quá gần, lúc đó có thể đã muộn; với cập nhật đồng bộ còn gây dao động
   bật–tắt cả đàn. Nếu bật luôn luôn thì ca tĩnh không
   có QP vô nghiệm nào (xem bảng ablation).
2. **Tube là thứ duy nhất giữ UAV tránh vật cản.** Tắt biến dạng thì UAV đi xuyên vật
   cản. UAV nào bị tube bỏ lại bên ngoài thì không còn gì bảo vệ nó. Đây chính là vấn
   đề "bàn giao tube cho đàn đang bay" mà hướng A của bạn để ở C2.
3. **Kết quả nhạy với tham số bài không công bố.** Ví dụ FOV 1.0 m cho 12/12 UAV tới
   đích (57.4 s); BVC luôn bật lại chỉ 8/12. Vì vậy chưa thể kết luận phương pháp gốc
   sai; chỉ kết luận được về bản hiện thực với tham số này.

---

## Tự kiểm tra

1. Vì sao UAV trong bài không cần ràng buộc tránh vật cản? Điều đó có rủi ro gì?
2. Một waypoint cách tâm vật cản 2.5 m bị dịch bao nhiêu trong một chu kỳ?
3. Tại sao bao lồi của đoạn tube cong có thể cho UAV ra ngoài tube?
4. Cặp UAV cách nhau 0.3 m, đứng yên. BVC bật ở bước đầu. Có nghiệm không?
5. Bài Dai và hướng A khác nhau ở chỗ nào về thông tin vật cản?

Đáp án gợi ý: (1) tube biến dạng lo việc đó; nếu UAV ra khỏi tube thì không còn gì
giữ khoảng cách với vật cản. (2) d̃ = 0.794, lực ≈ 0.396, α·f ≈ 0.119 m → giới hạn
0.1 m. (3) cạnh bao lồi nối hai điểm biên sẽ cắt qua phía ngoài khúc cong. (4) mỗi
chiếc cần lùi 0.05 m ≤ 0.06 m nên một cặp có nghiệm, nhưng thêm hàng xóm ép từ phía
khác thì có thể không. (5) Dai chỉ dùng vị trí hiện tại; hướng A dự báo cả vùng quét.
