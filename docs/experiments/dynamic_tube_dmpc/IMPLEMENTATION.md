# Thử nghiệm bài phụ: Dynamic Tube-Based DMPC (adaptation 2D)

Ngày bắt đầu: 2026-12-08. Trạng thái: đã có kết quả E4–E5 ban đầu (xem [ISSUES.md, mục E](../../dynamic_tube/ISSUES.md#e-thử-nghiệm-bài-phụ-dai-et-al--dynamic-tube-dmpc)).

**Bài:** Dai, Liao, Chen, *Safe Swarm Navigation in Constrained Environments: A
Dynamic Tube-Based Distributed MPC Approach*, Drones 2026, 10(3), 177,
[DOI](https://doi.org/10.3390/drones10030177). PDF người dùng: `drones-10-00177-v2.pdf`.

Đây là **adaptation tự hiện thực** từ văn bản bài báo, không có code tác giả.
Tham số bài không công bố là lựa chọn, ghi trong config. Không gọi kết quả là tái
hiện chính xác Bảng 2. Bài phụ không thay bài chính (Yuan et al.).

## 1. Chạy

```bash
python -m drone_bench.cli.run_dynamic_tube_dmpc --scenario static
python -m drone_bench.cli.run_dynamic_tube_dmpc --scenario dynamic
# đổi một tham số, ghi ra thư mục riêng:
python -m drone_bench.cli.run_dynamic_tube_dmpc --scenario dynamic \
  --set dmpc.activation=always --output artifacts/dynamic_tube_dmpc/dynamic_always
python -m unittest discover -s tests -p "test_dynamic_tube_dmpc.py"
```

Trên Windows dùng `python -X utf8` nếu gặp lỗi mã hóa. Module này dùng **numpy và
scipy** (khác phần còn lại của repo chỉ dùng thư viện chuẩn): MinGW trên máy là
32-bit nên không build được solver C cho Python 64-bit.

Đầu ra trong `artifacts/dynamic_tube_dmpc/<scenario>/`: `report.html` (bảng so với
Bảng 2, replay, đồ thị), `summary.json`, `steps.json` (mọi bước, mọi trạng thái QP),
`resolved_config.json`, `source_hashes.json`.

## 2. Cấu trúc code

| File | Công thức trong bài |
|---|---|
| `algorithms/dynamic_tube_dmpc/prediction.py` | (1)–(3) tích phân kép; (17)–(22) ma trận dự báo; R trong (37) |
| `.../dmpc.py` | Hàm mục tiêu (33)–(39), giới hạn (23), kích hoạt (26), BVC (24)–(25), (27), tube (31)–(32), QP (40)–(41) |
| `.../tube.py` | Tube (9), R_tube ở §2.3, biến dạng (28)–(30), bao lồi cục bộ (Hình 4) |
| `.../qp.py` | Solver QP điểm trong (Mehrotra) + LP kiểm tra vô nghiệm |
| `.../scenario.py` | Ca tĩnh/động §4.2, vật cản, xếp vị trí đầu/đích |
| `.../simulation.py` | Vòng lặp đồng bộ Algorithm 1, chỉ số đo |
| `cli/run_dynamic_tube_dmpc.py`, `visualization/dynamic_tube_dmpc_report.py` | Chạy và xuất report |

## 3. Tham số

| Tham số | Giá trị | Nguồn |
|---|---|---|
| h, K | 0.2 s, 15 | Bảng 1 (mô phỏng) |
| v_max | 1 m/s | Bảng 1 |
| a_max | 3 m/s² | Bảng 1; **văn bản §4.1 ghi 2 m/s²** — bài lệch, chọn Bảng 1 |
| r'_min | 0.4 m (r_phy 0.1, ε≈0.1) | §4.1 |
| Θ_r | I (2D, θ_z không dùng) | §4.1 xét mặt phẳng x–y |
| R, R_tube | Tĩnh: R 1.2→0.8→1.2 m; động: R=1, R_tube=0.8 | §4.2; R_tube = max(R − r'/2, r'/2) theo §2.3 |
| Số UAV, chiều dài tube | 10 / 14 m; 12 / 19.5 m | §4.2 |
| Vật cản | 2 hình tròn bán kính 0.65 m, 0.3 m/s, đi vào từ trên (x=8) và dưới (x=16) rồi dừng | Tốc độ theo §4.2.2; kích thước, đường đi **ước lượng từ Hình 8** |
| δ_safe | 3.15 m tính từ tâm vật cản tới waypoint | (29) dùng khoảng cách tới tâm; §4.2.2 nói ngưỡng 1.5 m giữa tube danh định và vật cản → 1.0 + 0.65 + 1.5 |
| Waypoint tĩnh, hình dạng bán kính | Đường cong chữ S theo Hình 5 | **Lựa chọn** |
| γ, ζ, α (bước dịch), cửa sổ/σ Gaussian, bước dịch tối đa | 1, 0.1, 0.3, ±4 điểm/σ=2, 0.1 m/bước (0.5 m/s) | **Bài không công bố.** α và bước dịch chỉnh một lần trên ca động chỉ với tube + vật cản (chưa có UAV): bộ đầu (0.06; 0.05) để vật cản vượt tube; bộ chọn cho khoảng hở tube–vật cản nhỏ nhất 0.64 m, đường tâm lệch tối đa ≈ 4.3 m, cùng cỡ Hình 8 |
| Trọng số W_k, W_K, W_u, W_δ | 1, 10, 0.05, 0.5 | **Bài không công bố** |
| FOV, số đỉnh bao lồi | 1.5 m, ≤ 8 | **Bài không công bố.** FOV 1.5 m cho bao lồi dài ≈ 3 m như Hình 5; ablation 1.0 và 2.5 m |
| Đích phụ g_i | Waypoint dẫn đường mỗi 2 m, chuyển khi cách < 0.8 m hoặc đã vượt qua | Bài chỉ nói "khi tới gần" |

## 4. Các điểm bài viết chưa rõ hoặc mâu thuẫn và cách xử lý

1. **Dấu của (25).** Với a_ij = Θ⁻²(p̄_i − p̄_j), ràng buộc in trong bài
   `a'p̂_i ≤ a'(p̄_i+p̄_j)/2 − r'/2·‖Θ⁻¹(p̄_i−p̄_j)‖` đòi UAV i nằm phía UAV j, tức
   kéo hai UAV lại gần nhau. Code dùng dạng đúng ý nghĩa BVC:
   `a'p̂_i ≥ a'(p̄_i+p̄_j)/2 + r'/2·‖Θ⁻¹(p̄_i−p̄_j)‖`. Có test chứng minh dạng in
   làm vị trí an toàn của chính UAV i vi phạm (`bvc_sign="printed"` để thử).
2. **Giới hạn vận tốc/gia tốc.** (13)–(14) dùng chuẩn Euclid, (23) lại viết dạng
   hộp. Mặc định dùng đa giác 16 cạnh nội tiếp hình tròn, nên chuẩn thật luôn được
   tôn trọng (giảm 1.9%). `limit_mode="box"` thử đúng dạng (23).
3. **Không có ràng buộc UAV–vật cản.** QP chỉ có tube và tránh nhau; UAV tránh vật
   cản hoàn toàn nhờ tube biến dạng. Code giữ đúng như vậy và **đo thêm** khoảng
   cách UAV–vật cản, khoảng hở tube–vật cản (bài không báo).
4. **Bao lồi của tube cong.** Bài nói S_i ⊂ T_local, nhưng bao lồi của đoạn tube cong
   có thể chứa phần ngoài tube. Code làm đúng như mô tả và đo số kế hoạch có điểm
   dự báo nằm ngoài tube thật.
5. **Biến dạng tích lũy.** Hình 8 cho thấy tube giữ dạng đã bị đẩy sau khi vật cản
   dừng, nên L(k_t) được cập nhật tích lũy từ bước trước, không tính lại từ tube
   danh định. Lọc Gaussian áp dụng trên toàn vùng đã lệch khỏi tube danh định (đang
   bị đẩy hoặc bị đẩy trước đó) cộng thêm cửa sổ lọc; phần danh định chưa bị chạm giữ
   nguyên ("waypoint xa vùng xung đột giữ nguyên"). Bản đầu chỉ lọc quanh waypoint
   đang bị đẩy: tube gãy góc và biên tự cắt ở chỗ chuyển tiếp, nên đã bỏ.
   "Temporal smoothness" chưa có công thức: chọn giới hạn mỗi waypoint dịch ≤ 0.1 m
   mỗi bước (0.5 m/s). Hai đầu tube cố định.
6. **Khoảng cách chuẩn hóa d̃ trong (29)** không được định nghĩa: chọn d̃ = d/δ_safe.
7. **Ba trigger cập nhật bao lồi** (thời gian, vật cản, nhiệm vụ): chọn cập nhật mỗi
   chu kỳ, bao trùm cả ba trigger.
8. **Khi QP thất bại** bài không nêu cách xử lý. Chọn: phanh với ‖u‖ ≤ a_max và phát
   chính quỹ đạo phanh làm APT (bản đầu phát APT cũ khiến hàng xóm lập kế hoạch theo
   dữ liệu sai; đã sửa). Mọi lần đều được đếm. Lần thất bại được phân loại bằng LP
   (scipy HiGHS): `infeasible` (vô nghiệm thật) hay `not_converged`.
9. **APT ban đầu** là đứng yên tại chỗ. Sau đó APT là quỹ đạo tối ưu dịch một bước,
   nối thêm bước cuối với gia tốc 0.
10. **Số liệu bài lệch nhau:** a_max (3 trong Bảng 1, 2 trong văn bản); t_average ca
    động (1.46 ms trong Bảng 2, 2.95 ms trong văn bản).
11. **Solver.** Bản đầu dùng Hildreth như `controllers/dmpc/qp.c`. Nó không hội tụ
    sau 600 vòng trên cả bài toán khả thi có nhiều hàng BVC gần song song, nên kết quả
    quét đầu tiên bị loại. Thay bằng phương pháp điểm trong; có test so với SLSQP.

## 5. Chỉ số đo

Theo Bảng 2: t_finish, thời gian giải QP max/trung bình, d_min, s_margin
= (d_min − r')/r'. Bổ sung: d_min liên tục trong bước (chuyển động bậc hai, 10 mẫu
mỗi bước), khoảng hở tâm UAV tới thành tube hiệu dụng, số kế hoạch đi ra ngoài
tube, khoảng cách UAV–vật cản, khoảng hở tube–vật cản, tốc độ/gia tốc thật, đếm
trạng thái QP và số lần phanh dự phòng. Thời gian đo bằng Python/numpy trên máy
này, không so trực tiếp với MATLAB trên i7-13700KF của tác giả.

## 6. Kết quả ngày 2026-12-08

Mô phỏng tất định (không có nhiễu, không có seed). Bảng đầy đủ 16 lần chạy:
`artifacts/dynamic_tube_dmpc/comparison.md` (tạo bằng
`python -m drone_bench.cli.summarize_dynamic_tube_dmpc`). Mỗi lần chạy có report,
replay và mọi trạng thái QP trong thư mục riêng. Thời gian giải của hai lần chạy
chính đo khi chạy một mình; các ablation chạy song song 14 tiến trình nên thời gian
của chúng cao hơn, không dùng để so tốc độ.

### 6.1. Cấu hình theo bài so với Bảng 2

| Chỉ số | Tĩnh: lần chạy | Tĩnh: bài | Động: lần chạy | Động: bài |
|---|---:|---:|---:|---:|
| Tới đích | 10/10 | 10/10 | **10/12** (hết 150 s) | 12/12 |
| t_finish (s) | 33.8 | 42.2 | — | 49.2 |
| d_min (m), ngưỡng 0.4 | **0.367** | 0.4985 | **0.196** | 0.4062 |
| s_margin | −8.3 % | +24.62 % | −50.9 % | +1.54 % |
| QP vô nghiệm / tổng | 143 / 1690 | không báo | 1672 / 9000 | không báo |
| Hở tâm UAV–thành tube min (m) | 0.108 | > 0 | −0.461 | > 0 |
| UAV–bề mặt vật cản min (m) | — | — | 0.930 | không báo |
| Giải QP TB / max (ms) | 7.0 / 32.5 | 0.97 / 226 | 4.6 / 35.0 | 1.46 hoặc 2.95 / 43.8 |

**Không tái hiện được khẳng định an toàn của bài** trong cấu hình đã chọn: cả hai ca
đều có cặp UAV gần hơn 0.4 m và nhiều QP vô nghiệm thật (đã kiểm tra bằng LP). Ở ca
động, hai UAV (6 và 9) kẹt vĩnh viễn gần đầu tube (x ≈ 2.9): cách nhau 0.196 m, BVC
đòi mỗi UAV lùi ≈ 0.10 m ngay bước đầu trong khi gia tốc chỉ cho dịch ≤ 0.06 m/bước,
nên QP vô nghiệm 735 chu kỳ liên tiếp; phương án phanh giữ chúng đứng yên, và tube
trôi dần bỏ chúng ra ngoài 0.31/0.46 m. Trong 3.5 s đầu còn có dao động bật–tắt: cách
một chu kỳ cả 12 QP vô nghiệm. Sau khi vật cản dừng, tube vẫn trôi chậm (trung bình
0.2 m trong 70 s cuối) do lực đẩy và bộ lọc kéo qua lại. Giải thích từng bước:
[GUIDE_DYNAMIC.md](GUIDE_DYNAMIC.md).

### 6.2. Ablation chính

| Thay đổi | Tĩnh | Động |
|---|---|---|
| BVC luôn bật (thay kích hoạt theo nguy cơ) | 10/10, 18.4 s, d_min 0.400, **0 QP vô nghiệm** | 8/12; UAV bị tube bỏ lại bên ngoài, chạm vật cản (−0.57 m) |
| Kích hoạt sớm hơn (biên 0.1 m) | 10/10, d_min 0.307 | 10/12, d_min 0.237 |
| Đích phụ lệch theo vị trí từng UAV | 10/10, 19.2 s, d_min 0.339 | 7/12, chạm vật cản |
| a_max = 2 (theo văn bản §4.1) | **4/10** | 10/12 |
| FOV 1.0 m / 2.5 m | 10/10 cả hai, d_min 0.29 / 0.34 | 12/12 (57.4 s) / 10/12 |
| Tắt biến dạng tube | — | Kích hoạt theo nguy cơ 10/12; BVC luôn bật 12/12 nhưng **UAV đi xuyên vật cản (−0.65 m)** |

### 6.3. Nhận xét trong phạm vi bộ thử

1. **Kích hoạt theo nguy cơ làm mất tính khả thi đệ quy.** BVC chỉ bật khi quỹ đạo
   dự báo đã dưới r'_min; khi đó điểm APT của chính UAV không còn thỏa nửa mặt phẳng,
   và các nửa mặt phẳng từ nhiều hàng xóm có thể giao nhau rỗng. BVC luôn bật giữ
   được APT là nghiệm khả thi: ở ca tĩnh không có QP vô nghiệm, d_min ≈ 0.400 m.
   Kết quả này ngược với lập luận Hình 2 của bài.
2. **Biến dạng tube là cơ chế duy nhất tránh vật cản.** Tắt biến dạng thì UAV đi
   xuyên vật cản; bật thì tube tránh được vật cản (khoảng hở ≥ 0.64 m), nhưng tube
   trượt đi có thể bỏ UAV lại bên ngoài. Khi đó bao lồi không chứa UAV nên QP vô
   nghiệm, và không còn gì giữ UAV tránh vật cản (BVC luôn bật, đích phụ lệch).
   Bài không có ràng buộc UAV–vật cản hay cơ chế đưa UAV quay lại tube.
3. **Kết quả nhạy với tham số bài không công bố** (a_max, FOV, đích phụ, α, bước
   dịch): đổi một tham số có thể đảo kết quả từ 12/12 thành 8/12. Không thể kết
   luận về phương pháp gốc chỉ từ một bộ tham số.
4. **Bao lồi tube cong** cho 5–635 kế hoạch có điểm dự báo ra ngoài tube tùy lần chạy;
   ở ca tĩnh vi phạm thực tế nhỏ (≤ 0.04 m), ở ca động lớn hơn do tube còn di chuyển.

### 6.4. Giới hạn

Adaptation 2D, tham số tự chọn, plant là đúng mô hình tích phân kép không nhiễu,
quan sát hoàn hảo và đồng bộ. Chưa thử nhiều cách xếp ban đầu hay nhiều kịch bản vật
cản. Thời gian giải đo bằng Python/numpy, không so trực tiếp với MATLAB. Replay HTML
mới kiểm tra bằng cách vẽ lại dữ liệu bằng matplotlib, chưa bấm thử nút Chạy trên
trình duyệt.

## 7. Thử nghiệm thăm dò: AI quyết định khi nào bật BVC (2026-12-15)

**Mục đích.** Thay luật bật BVC (26) — chỉ bật khi quỹ đạo dự báo đã dưới r'_min —
bằng một mô hình học từ dữ liệu, vì §6.3 cho thấy bật muộn là nguyên nhân chính của
QP vô nghiệm. Ngân sách vài giờ, nên đây là **thăm dò trên bộ thử nhỏ**, không phải
đánh giá đầy đủ.

**Cách làm.** Lệnh: `python -X utf8 -m drone_bench.cli.learn_bvc_activation`.
Kết quả: `artifacts/dynamic_tube_dmpc/learned_activation/` (dataset.npz, model.json,
summary/config từng lần chạy, comparison.md, provenance.json).

- Mỗi chu kỳ, với mỗi cặp (i, j) có khoảng cách dự báo < 1.5 m, UAV i tính 6 đặc
  trưng chỉ từ APT đã trao đổi: khoảng cách hiện tại, khoảng cách dự báo nhỏ nhất,
  bước đạt nhỏ nhất (/K), tốc độ lại gần, tốc độ của i, số hàng xóm dự báo < 1 m.
- Nhãn "rắc rối": trong 5 bước sau (1 s), cặp gần hơn r'_min, hoặc QP của i vô
  nghiệm khi j còn cách < 0.6 m.
- Dữ liệu: 2 biến thể huấn luyện (hai vật cản dịch x −1 m và +1 m) × 3 luật lấy dữ
  liệu (luật bài, biên 0.2 m, luôn bật) ≈ 250 nghìn mẫu cặp–bước.
- Mô hình: hồi quy logistic (scikit-learn để huấn luyện; khi chạy chỉ là numpy).
  Fit trên biến thể −1 m; ngưỡng chọn trên biến thể +1 m sao cho bắt ≥ 90 % mẫu rắc
  rối (AUC validation 0.91, ngưỡng 0.193); fit lại trên cả hai, giữ ngưỡng.
- **Luật an toàn:** mô hình chỉ được bật sớm hơn (26), bật thì bật từ k = 0; (26) vẫn
  luôn áp dụng. QP, tube và phanh không đổi. Test: ghi dữ liệu không đổi kết quả; với
  ngưỡng không thể đạt, kết quả trùng luật bài (`LearnedActivationTests`).
- Kiểm tra trên 2 kịch bản **không dùng khi huấn luyện**: kịch bản động của bài, và
  cùng kịch bản với vật cản 0.4 m/s (cùng điểm đầu, điểm dừng).

**Kết quả** (`learned_activation/comparison.md`; lần chạy luật bài tái lập đúng §6.1):

| Kịch bản | Luật | Tới đích | d_min (m) | QP vô nghiệm | Hở thành tube min (m) | Kế hoạch ra ngoài tube | UAV–vật cản min (m) |
|---|---|---|---|---|---|---|---|
| bài (0.3 m/s) | luật bài (26) | 10/12 | 0.196 | 1672 | −0.461 | 5 | 0.930 |
| | biên 0.1 m | 10/12 | 0.237 | 1509 | −0.747 | 43 | 0.937 |
| | **biên 0.2 m** | **11/12** | **0.383** | **39** | **−0.170** | 220 | 0.976 |
| | luôn bật | 8/12 | 0.264 | 2662 | −2.027 | 239 | −0.566 |
| | **học (logistic)** | **11/12** | 0.370 | 710 | −1.603 | 122 | 0.764 |
| vật cản 0.4 m/s | luật bài (26) | 10/12 | 0.236 | 1648 | −0.254 | 35 | 0.525 |
| | biên 0.1 m | 9/12 | 0.239 | 2206 | −1.447 | 63 | −0.301 |
| | biên 0.2 m | 11/12 | 0.341 | 746 | −1.576 | 66 | 0.120 |
| | luôn bật | 11/12 | 0.400 | 696 | −1.221 | 89 | 0.392 |
| | **học (logistic)** | **11/12** | 0.373 | 704 | −1.565 | 92 | 0.453 |

QP vô nghiệm đếm trạng thái `infeasible` (LP xác nhận); `not_converged` (≤ 12 lần) ở
summary.json.

**Nhận xét.**

1. So với luật của bài, mô hình tốt hơn rõ ở cả hai kịch bản: thêm 1 UAV tới đích,
   d_min tăng 0.196 → 0.370 và 0.236 → 0.373 m, QP vô nghiệm giảm khoảng 58 %.
2. Nhưng **mô hình không thắng luật chỉnh tay "biên 0.2 m"** một cách nhất quán: thua ở
   kịch bản của bài (39 so với 710 QP vô nghiệm, d_min 0.383 so với 0.370), nhỉnh hơn
   ở kịch bản vật cản nhanh (d_min 0.373 so với 0.341, cách vật cản 0.45 so với 0.12 m).
   Hệ số mô hình gần như chỉ dựa vào khoảng cách dự báo nhỏ nhất (−3.9; các hệ số
   khác < 0.9), tức là mô hình học được gần như một "biên" theo khoảng cách.
3. Bật BVC sớm làm UAV bị ép ra ngoài tube nhiều hơn (hở thành tube −1.6 m, 92–122 kế
   hoạch ra ngoài tube so với 5–35 của luật bài). Không bản nào đủ 12/12. Lỗi tube
   trôi bỏ UAV lại vẫn còn; bật BVC kiểu gì cũng không sửa được lỗi đó.
4. Kết luận trong phạm vi bộ thử: **dùng AI ở chỗ này có lợi so với luật của bài,
   nhưng chưa vượt được một ngưỡng chỉnh tay đơn giản.** Muốn AI có ý nghĩa hơn cần
   đặc trưng về tube (vị trí so với thành, tube đang dịch) và nhiều kịch bản hơn.

**Giới hạn.** 2 kịch bản huấn luyện, 2 kịch bản kiểm tra, không lặp vòng thu dữ liệu
bằng chính mô hình, chỉ hồi quy logistic, mô phỏng tất định không nhiễu. Thời gian
chạy các lần này là song song 10 tiến trình, không dùng để so tốc độ.

## 8. Cải tiến bước A: tube không bỏ rơi UAV (2026-12-15)

**Mục đích.** Sửa lỗi §6.3 (2): tube trôi đi để UAV lại ngoài tube, không cơ chế cứu.
Theo nhận xét GV (giới hạn độ cong). **Không có trong bài**, là cải tiến của mình.
Lệnh: `python -X utf8 -m drone_bench.cli.evaluate_tube_limits`; kết quả:
`artifacts/dynamic_tube_dmpc/tube_limits/` (comparison.md, summary/config từng lần,
provenance.json, run_log.txt). Config: khối `tube_limits` (tắt mặc định, nên mọi kết
quả cũ không đổi).

Ba thay đổi trong `tube.py`, tham số đặt **trước khi chạy**, không chỉnh theo kết quả:

1. **Giới hạn độ cong:** bán kính cong đường tâm ≥ 1.0 m (lớn hơn R_tube 0.8 m để biên
   không tự cắt, và lớn hơn v_max²/a_max = 0.33 m). Đoạn cong quá thì giảm bước đẩy;
   vẫn quá thì bỏ lần cập nhật đó.
2. **Giới hạn bám UAV:** waypoint trong 1.5 m quanh một UAV dịch tối đa 0.04 m mỗi chu
   kỳ (UAV đứng yên đi được 0.06 m/chu kỳ).
3. **Kéo về:** UAV đã ra ngoài tube thì bao lồi cục bộ được nới để chứa vị trí của nó;
   đích phụ trên đường tâm kéo nó quay lại.

Test: `TubeLimitTests` (3 test). Kiểm tra trên 2 kịch bản không dùng để huấn luyện mô
hình §7. Mô hình §7 dùng lại nguyên, không huấn luyện lại.

| Kịch bản | Bật BVC | Giới hạn tube | Tới đích | t_finish (s) | d_min (m) | QP vô nghiệm / tổng | Hở thành tube min (m) | UAV–vật cản min (m) | Hở tube–vật cản min (m) |
|---|---|---|---|---|---|---|---|---|---|
| bài | luật bài | không | 10/12 | — | 0.196 | 1672 / 9000 | −0.461 | 0.930 | 0.641 |
| | biên 0.2 m | không | 11/12 | — | 0.383 | 39 / 9000 | −0.170 | 0.976 | 0.641 |
| | luật bài | đủ 3 | **12/12** | 45.4 | 0.292 | 348 / 2724 | −0.036 | 1.078 | 0.610 |
| | biên 0.2 m | đủ 3 | **12/12** | 26.8 | 0.310 | 47 / 1608 | −0.255 | 0.455 | 0.467 |
| | **học (§7)** | **đủ 3** | **12/12** | **24.4** | **0.374** | **17 / 1464** | −0.159 | 0.815 | 0.467 |
| | biên 0.2 m | chỉ độ cong | 11/12 | — | 0.383 | 39 / 9000 | −0.170 | 0.976 | 0.641 |
| | biên 0.2 m | chỉ bám UAV | 12/12 | 27.0 | 0.383 | 43 / 1620 | −0.163 | 0.562 | 0.467 |
| | biên 0.2 m | chỉ kéo về | 11/12 | — | 0.383 | 39 / 9000 | −0.172 | 0.976 | 0.641 |
| vật cản 0.4 m/s | luật bài | không | 10/12 | — | 0.236 | 1648 / 9000 | −0.254 | 0.525 | 0.133 |
| | biên 0.2 m | không | 11/12 | — | 0.341 | 746 / 9000 | −1.576 | 0.120 | 0.133 |
| | luật bài | đủ 3 | **12/12** | 51.4 | 0.304 | 361 / 3084 | −0.359 | 0.516 | 0.121 |
| | biên 0.2 m | đủ 3 | 11/12 | — | 0.371 | 19 / 9000 | −0.155 | 0.198 | **−0.061** |
| | **học (§7)** | **đủ 3** | **12/12** | **33.2** | **0.393** | **13 / 1992** | −0.420 | 0.170 | **−0.061** |

Tổng số QP khác nhau vì lần chạy dừng khi đủ đích. Bài báo cáo 12/12, 49.2 s, d_min
0.4062 m trong điều kiện khác (3D gốc, tham số không công bố), nên không so trực tiếp.

**Nhận xét.**

1. **Lần đầu đủ 12/12.** Thành phần quyết định là **giới hạn bám UAV**: chỉ riêng nó đã
   cho 12/12 (biên 0.2 m). Tube không trôi khỏi UAV nên không còn cặp kẹt ở ngoài tube.
2. **Giới hạn độ cong không bao giờ kích hoạt** với bán kính 1.0 m (0 chu kỳ bị giới
   hạn ở mọi lần chạy): kịch bản này không cong tới mức đó. Thành phần này chưa được
   kiểm chứng ở đây; cần kịch bản cong hơn hoặc giới hạn chặt hơn.
3. **Kéo về** chỉ có tác dụng khi đi cùng giới hạn bám UAV; riêng nó không đổi kết quả
   (lỗi kẹt gốc là do BVC, không do tube).
4. **AI (§7) giờ vượt luật chỉnh tay**: với cả 3 giới hạn, bản học tốt nhất ở cả hai
   kịch bản: 12/12, nhanh nhất (24.4 / 33.2 s), d_min cao nhất (0.374 / 0.393 m), ít QP
   vô nghiệm nhất (17 / 13). Khi chưa có giới hạn tube, bản học chưa thắng (§7).
5. **Cái giá:** tube nhường vật cản ít hơn. Khoảng hở tube–vật cản giảm 0.641 → 0.467 m;
   ở vật cản 0.4 m/s tube chồng lên vật cản 0.061 m. UAV vẫn không chạm vật cản (gần
   nhất 0.170 m), nhưng biên an toàn nhỏ đi. Đây là đánh đổi "bám UAV" với "né vật cản";
   vật cản nhanh hơn nữa sẽ lộ rõ (chưa chạy 0.5–0.6 m/s).
6. d_min vẫn dưới 0.4 m ở mọi bản (tốt nhất 0.393 m); hở thành tube vẫn âm nhẹ.

**Giới hạn.** Hai kịch bản, tham số giới hạn chọn một lần, mô phỏng 2D tất định. Chưa
chạy nhiều tốc độ vật cản để tìm ngưỡng "không né kịp".

### 8.1. Quét tốc độ vật cản và kịch bản xâm nhập sâu (2026-12-15)

Lệnh: `python -X utf8 -m drone_bench.cli.evaluate_tube_limits --suite sweep`; kết quả
`artifacts/dynamic_tube_dmpc/tube_limits/sweep/`. `speed_v`: cùng đường đi của bài, vật
cản đi v m/s. `deep`: tốc độ của bài, mỗi vật cản đi sâu thêm 1.3 m vào tube.

| Kịch bản | Bản | Tới đích | d_min (m) | QP vô nghiệm | UAV–vật cản min (m) | Hở tube–vật cản min (m) |
|---|---|---|---|---|---|---|
| 0.3 m/s (§8) | luật bài | 10/12 | 0.196 | 1672 | 0.930 | 0.641 |
| | tube giới hạn + học | 12/12 | 0.374 | 17 | 0.815 | 0.467 |
| 0.4 m/s (§8) | luật bài | 10/12 | 0.236 | 1648 | 0.525 | 0.133 |
| | tube giới hạn + học | 12/12 | 0.393 | 13 | 0.170 | −0.061 |
| 0.5 m/s | luật bài | 8/12 | 0.215 | 3002 | 0.290 | −0.288 |
| | tube giới hạn + biên 0.2 | 12/12 | 0.394 | 23 | **−0.226** | −0.428 |
| | tube giới hạn + học | 11/12 | 0.390 | 17 | **−0.444** | −0.428 |
| 0.6 m/s | luật bài | 8/12 | 0.249 | 2933 | 0.063 | −0.608 |
| | tube giới hạn + học | 12/12 | 0.356 | 18 | **−0.419** | −0.700 |
| 0.8 m/s | luật bài | 7/12 | 0.225 | 3630 | **−0.630** | −1.440 |
| | tube giới hạn + học | 12/12 | 0.394 | 19 | **−0.570** | −1.436 |
| sâu, 0.3 m/s | luật bài | 10/12 | 0.196 | 1672 | 0.081 | −1.435 |
| | tube giới hạn + học | 12/12 | 0.374 | 16 | 0.608 | −0.945 |

Bảng đầy đủ (cả biên 0.2 m và bản bỏ giới hạn độ cong): `sweep/comparison.md`.

**Nhận xét.**

1. **Ngưỡng "vật cản quá nhanh".** Tube chỉ dịch được tối đa 0.1 m mỗi 0.2 s = 0.5 m/s
   (max_step), và **0.04 m mỗi chu kỳ = 0.2 m/s ở gần UAV** khi bật giới hạn bám UAV.
   Vật cản nhanh hơn mức đó thì đè lên tube (hở tube–vật cản âm). Vì QP không có ràng
   buộc vật cản, UAV trong đoạn tube bị đè sẽ chạm vật cản:
   - luật bài, không giới hạn: không chạm tới 0.6 m/s (0.063 m), chạm ở 0.8 m/s;
   - tube giới hạn: không chạm tới 0.4 m/s (0.170 m), **chạm từ 0.5 m/s**.
   Giới hạn bám UAV đổi "không bỏ rơi UAV" lấy "né vật cản chậm hơn": phạm vi tốc độ
   vật cản an toàn hẹp lại, từ khoảng 0.6 xuống khoảng 0.4 m/s trong bộ thử này.
2. Tới đích và d_min vẫn tốt hơn hẳn luật bài ở mọi tốc độ (11–12/12, d_min ≈ 0.36–0.39
   so với 7–8/12, ≈ 0.22), nhưng **12/12 mà chạm vật cản thì không gọi là an toàn**.
3. **Giới hạn độ cong vẫn gần như không kích hoạt:** 0 chu kỳ ở kịch bản sâu, 7 chu kỳ
   ở 0.8 m/s (biên 0.2 m). Bản có và không có giới hạn độ cong ở kịch bản sâu cho kết
   quả trùng nhau. Bộ lọc Gaussian (±4 điểm, σ = 2) đã giữ đường tâm đủ trơn, nên giới
   hạn 1.0 m không chặt; muốn nó có tác dụng cần giới hạn lớn hơn, có lý do vật lý riêng.
4. Ở kịch bản sâu, kể cả luật bài cũng để vật cản đè lên tube (−1.4 m) dù tốc độ chỉ
   0.3 m/s: tube có hai đầu cố định và chỉ rộng 0.8 m nên không né kịp vật cản đi sâu.

**Hướng sửa tiếp theo (chưa làm):** để tube nhường vật cản khi vật cản tới gần (giới
hạn bám UAV chỉ áp dụng khi không có vật cản trong δ_safe), và/hoặc thêm ràng buộc
UAV–vật cản vào QP (nửa mặt phẳng theo vị trí dự báo của vật cản, như BVC). Cách thứ hai
cho UAV một lớp bảo vệ không phụ thuộc vào tube.

### 8.2. Thêm ràng buộc UAV–vật cản vào QP (E8c, 2026-12-15)

Lệnh: `... evaluate_tube_limits --suite obstacle`; kết quả `tube_limits/obstacle/`.
Hai thay đổi (không có trong bài), luôn kèm tube giới hạn đủ 3 và bản học §7:

- `obsqp`: với mỗi vật cản trong 3 m, mỗi bước dự báo k thêm nửa mặt phẳng
  n'p_k ≥ n'o_k + R_obs + r'/2, n là hướng từ vật cản tới APT của UAV. Vị trí vật cản dự
  báo **theo vận tốc hiện tại** (không dùng đường đi thật). Test:
  `ObstacleConstraintTests`.
- `yield`: waypoint trong δ_safe của vật cản không bị giới hạn bám UAV (tube ưu tiên né).

| Kịch bản | Bản | Tới đích | d_min (m) | QP vô nghiệm | UAV–vật cản min (m) |
|---|---|---|---|---|---|
| 0.3 m/s | tube giới hạn + học (§8) | 12/12 | 0.374 | 17 | 0.815 |
| | + obsqp | 12/12 | 0.374 | 17 | **0.931** |
| | + yield + obsqp | 8/12 | 0.267 | 2144 | −0.063 |
| 0.4 m/s | tube giới hạn + học (§8) | 12/12 | 0.393 | 13 | 0.170 |
| | + obsqp | 10/12 | 0.366 | 742 | −0.118 |
| | + yield + obsqp | 11/12 | 0.392 | 738 | −0.389 |
| 0.5 m/s | tube giới hạn + học (§8.1) | 11/12 | 0.390 | 17 | −0.444 |
| | + obsqp | 7/12 | 0.284 | 1487 | −0.273 |
| | + yield + obsqp | 11/12 | 0.371 | 765 | −0.280 |
| 0.6 m/s | tube giới hạn + học (§8.1) | 12/12 | 0.356 | 18 | −0.419 |
| | + obsqp | 6/12 | 0.268 | 2202 | 0.007 |
| | + yield + obsqp | 10/12 | 0.264 | 1521 | 0.199 |
| 0.8 m/s | tube giới hạn + học (§8.1) | 12/12 | 0.394 | 19 | −0.570 |
| | + obsqp | 9/12 | 0.336 | 775 | 0.118 |
| | + yield + obsqp | 9/12 | 0.362 | 889 | 0.112 |

**Nhận xét: cách sửa này chưa đạt mục tiêu E8c.**

1. Ở tốc độ của bài (0.3 m/s), obsqp không tốn gì mà tăng khoảng cách tới vật cản
   0.815 → 0.931 m. Ở 0.6–0.8 m/s nó giữ UAV không chạm vật cản (0.007–0.199 m), nhưng
   số UAV tới đích giảm còn 6–10/12.
2. Ở 0.4–0.5 m/s UAV **vẫn chạm** vật cản dù có ràng buộc. Lý do: khi vật cản đè lên
   tube, vùng "trong bao lồi" và vùng "ngoài vật cản" không còn giao nhau, QP vô nghiệm
   (742–2202 lần), và phương án phanh không biết vật cản nên UAV đứng yên trong khi vật
   cản đi tới. Ràng buộc cứng chỉ bảo vệ được khi QP còn nghiệm.
3. `yield` không giúp ổn định: kịch bản của bài tụt còn 8/12 vì tube nhường vật cản lại
   bỏ rơi UAV (2871 lần kéo về).
4. Kết luận: mâu thuẫn gốc là **tube và vật cản tranh nhau cùng một chỗ**. Khi tube bị đè,
   UAV phải được phép ra khỏi tube để né. Hướng tiếp theo: ràng buộc tube mềm (có biến
   slack, phạt nặng) để vật cản được ưu tiên, và phương án dự phòng né vật cản thay vì
   chỉ phanh. Chưa làm.

### 8.3. Tube mềm và né thay vì phanh (E8c lần 2, 2026-12-15)

Lệnh: `... evaluate_tube_limits --suite soft`; kết quả `tube_limits/soft/`. Luôn có
bản học §7 và ràng buộc UAV–vật cản §8.2. Hai thay đổi (không có trong bài):

- **Tube mềm:** một biến slack σ ∈ [0, 1 m] nới mọi cạnh bao lồi, phạt 10³σ² + 10²σ.
  BVC, vật cản và giới hạn v, a vẫn cứng. Khi bài toán cứng còn nghiệm thì σ ≈ 0 (test).
- **Né thay vì phanh:** khi QP vô nghiệm mà mặt vật cản trong 1 m, UAV bay thẳng ra xa
  vật cản ở v_max (gia tốc ≤ a_max); xa hơn thì phanh như cũ. Quỹ đạo này được phát làm APT.

Test: `SoftTubeAndEvadeTests` (3 test). `full` = có giới hạn tube §8; `none` = không.

| Kịch bản | Giới hạn tube §8 | Tới đích | t_finish (s) | d_min (m) | QP vô nghiệm | UAV–vật cản min (m) |
|---|---|---|---|---|---|---|
| 0.3 m/s | có | 12/12 | 27.4 | 0.371 | 8 | 0.350 |
| | **không** | **12/12** | **25.6** | **0.370** | 15 | **0.932** |
| 0.4 m/s | có | 10/12 | — | 0.133 | 1468 | 0.284 |
| | không | 10/12 | — | 0.174 | 1456 | 0.569 |
| 0.5 m/s | có | 8/12 | — | 0.066 | 2874 | 0.200 |
| | không | 11/12 | — | 0.193 | 31 | 0.200 |
| 0.6 m/s | có | 7/12 | — | 0.124 | 2852 | 0.197 |
| | không | 8/12 | — | 0.155 | 1423 | 0.198 |
| 0.8 m/s | có | 5/12 | — | 0.049 | 3659 | 0.133 |
| | không | 8/12 | — | 0.107 | 2170 | 0.170 |

**Nhận xét.**

1. **Không còn chạm vật cản ở mọi tốc độ tới 0.8 m/s** (gần nhất 0.133 m). Đây là lần
   đầu đạt được nửa mục tiêu E8c.
2. Nhưng **an toàn UAV–UAV xấu đi rõ** ở 0.4–0.8 m/s: d_min 0.05–0.19 m, so với
   0.36–0.39 m ở §8.1. Lý do: luật né chỉ nhìn vật cản, không nhìn hàng xóm, nên các UAV
   né dồn vào nhau. QP vẫn vô nghiệm nhiều (1400–3700 lần) vì BVC cứng và vật cản cứng
   mâu thuẫn nhau khi đàn bị dồn.
3. Khi đã có tube mềm, **giới hạn bám UAV §8 không còn cần thiết, thậm chí có hại** ở tốc
   độ cao (5–8/12, hàng nghìn lần kéo về). Ở 0.3 m/s, bản không giới hạn tube + vật cản
   cứng + tube mềm là bản cân bằng nhất từ trước tới nay: 12/12, 25.6 s, d_min 0.370 m,
   15 QP vô nghiệm, cách vật cản 0.93 m.
4. Mục tiêu E8c (không chạm tới 0.6 m/s **và** 12/12 ở 0.3–0.4 m/s) **chưa đạt**: đạt ở
   0.3 m/s, nhưng 0.4 m/s chỉ 10/12 và d_min 0.17 m.

**Hướng tiếp theo (chưa làm):** thay luật né tay bằng **thứ tự ưu tiên ràng buộc**. Khi QP
vô nghiệm, giải lại với vật cản cứng, BVC mềm (phạt rất nặng), tube mềm (phạt nhẹ hơn):
né vật cản trước, rồi giữ khoảng cách giữa UAV, cuối cùng mới tới tube.

### 8.4. Thứ tự ưu tiên khi QP vô nghiệm, đi vòng, đổi đích (E8c lần 3–5, 2026-12-15)

Lệnh: `... evaluate_tube_limits --suite priority | detour | swap`; kết quả
`tube_limits/priority/`, `tube_limits/detour/`, `tube_limits/swap/`. Nền chung: bản học §7,
ràng buộc vật cản §8.2, tube mềm + né §8.3, **không** giới hạn tube §8. Cả ba thay đổi đều
không có trong bài.

- **Lần 3, ưu tiên ràng buộc (`prio`):** QP cứng vô nghiệm thì giải lại một lần:
  vật cản và giới hạn v, a vẫn cứng; mọi hàng BVC chung một slack σ_B ∈ [0, 0.4 m], phạt
  10⁴σ_B² + 10³σ_B; tube mềm như §8.3. Bài giải lại có trạng thái `relaxed`, đếm riêng.
  Cột "QP vô nghiệm" chỉ đếm khi cả bài nới cũng vô nghiệm (khi đó mới né/phanh).
- **Lần 4, đi vòng phải (`detour`):** UAV chưa tới đích, |v| < 0.05 m/s suốt 25 chu kỳ
  thì trong 15 chu kỳ lấy đích tạm = p + 0.6·(phải) + 0.2·(trước).
- **Lần 5, đổi đích (`swap`):** cùng điều kiện đứng yên; nếu có UAV j **đã tới đích**,
  cách i < 0.6 m và gần đích của i hơn i, thì i và j đổi đích cho nhau (j tính lại là chưa
  tới). UAV coi như giống nhau, nên đây là **đổi bài toán**: "12/12" nghĩa là mọi ô đích
  đều có UAV, không phải UAV nào cũng về đúng ô ban đầu.

| Kịch bản | §8.3 (soft) | Lần 3 prio | Lần 4 +detour | **Lần 5 +swap** |
|---|---|---|---|---|
| bài báo 0.3 m/s | 12/12, 25.6 s, 0.370 | 12/12, 60.2 s, 0.400 | 12/12, 62.4 s, 0.400 | **12/12, 31.6 s, 0.400** |
| 0.4 m/s | 10/12, —, 0.174 | 12/12, 52.8 s, 0.303 | 11/12, —, 0.303 | **12/12, 36.8 s, 0.303** |
| 0.5 m/s | 11/12, —, 0.193 | 12/12, 40.0 s, 0.330 | 12/12, 40.0 s, 0.330 | **12/12, 40.0 s, 0.330** |
| 0.6 m/s | 8/12, —, 0.155 | 12/12, 92.0 s, 0.164 | 11/12, —, 0.164 | **12/12, 55.8 s, 0.164** |
| 0.8 m/s | 8/12, —, 0.107 | 10/12, —, 0.185 | 10/12, —, 0.185 | **12/12, 64.4 s, 0.185** |

Ô = tới đích, t_finish, d_min (m, tại knot). QP vô nghiệm thật ở lần 3–5: 0–2 lần mỗi
chạy (§8.3: 15–2170). Số bài `relaxed` ở lần 5: 11 / 88 / 45 / 364 / 165. Số lần đổi
đích: 1 / 1 / 0 / 5 / 2. Không chạm vật cản ở mọi chạy (gần nhất 0.17 m). Test:
`test_priority_fallback_relaxes_bvc_only_when_infeasible`.

**Nhận xét.**

1. **Lần 3 là thay đổi có tác dụng nhất:** QP vô nghiệm từ hàng nghìn xuống 0–2; số UAV
   tới đích 8 → 12 ở 0.6 m/s. Cặp UAV kẹt sát nhau cạnh vật cản (kiểu 1) được tách ra.
2. **Lần 4 thất bại:** đi vòng làm 0.4 và 0.6 m/s tụt còn 11/12, bài báo chậm hơn. Lý do
   (chẩn đoán bài báo, agent 5): đích của nó nằm sâu trong đội hình, hai UAV đã đứng ở đích
   cách nhau 0.46 m, cần khe ≥ 0.8 m mới lọt; đi vòng không giải được hình học này.
3. **Lần 5 giải kiểu 2 (kẹt ở đích):** 12/12 ở mọi tốc độ thử, thời gian về đích giảm
   (60.2 → 31.6 s, 92 → 55.8 s). Thực chất là lỗi gán đích trước: UAV tới trước chiếm ô ngoài
   rìa, chặn ô bên trong.
4. **Giá phải trả còn lại:** ở 0.4–0.8 m/s, d_min UAV–UAV 0.16–0.33 m < r'_min = 0.4 m.
   Do BVC bị nới (σ_B tới 0.4 m) khi vật cản dồn đàn. Ở 0.3 m/s vẫn giữ 0.400 m.
   Không được coi là an toàn bầy đàn khi d_min < r'_min.

### 8.5. Thử giữ d_min ≥ 0.4 m khi vật cản nhanh (E8e, 2026-12-15) — chưa đạt

Nền: §8.4 lần 5 (`none+obsqp+soft+prio+swap`, bản học). Lệnh `--suite sigma | keep | early`.
Kết quả `tube_limits/sigma/`, `tube_limits/keep/`, `tube_limits/early/`.

- **Lần 1, siết σ_B tối đa 0.1 / 0.2 m (`sigma`):** d_min **tệ hơn**: 0.6 m/s 0.033 / 0.023,
  0.8 m/s 0.010 / 0.029 (σ_B = 0.4: 0.164, 0.185). Chẩn đoán: d_min tụt khi 8 UAV cùng
  `relaxed` nhiều chu kỳ liền; nới nhỏ mỗi chu kỳ vẫn cộng dồn.
- **Lần 2, tầng "không gần hơn APT" (`priokeep`):** trước khi nới σ_B, giải với nửa mặt
  phẳng BVC dời về APT của chính mình (APT luôn thỏa, nên khó vô nghiệm). Bản đầu chỉ cho
  cặp đã bật BVC; bản sau (artifact hiện tại) cho mọi cặp trong 1.5 m, mọi k. Kiểm tra
  trực tiếp: cặp cùng `kept` không vi phạm. Nhưng d_min vẫn tụt vì tầng này **giữ** khoảng
  cách nhỏ có sẵn trong đuôi APT, do QP thường lập khi cặp chưa bật BVC.

  | Kịch bản | lần 5 §8.4 | keep bản đầu (không lưu artifact) | keep bản sau |
  |---|---|---|---|
  | bài báo | 31.6 s, 0.400 | **24.0 s, 0.400** | 24.4 s, 0.400 |
  | 0.4 m/s | 36.8 s, 0.303 | 39.4 s, 0.173 | 56.6 s, 0.150 |
  | 0.5 m/s | 40.0 s, 0.330 | 37.4 s, 0.281 | 44.6 s, 0.227 |
  | 0.6 m/s | 55.8 s, 0.164 | 57.4 s, 0.106 | 46.6 s, 0.095 |
  | 0.8 m/s | 64.4 s, 0.185 | 41.4 s, 0.064 | 51.2 s, 0.050 |

- **Lần 3, bật BVC sớm hơn (`early`), có tầng dự phòng:** mọi chạy 12/12, không chạm vật cản.

  | Kịch bản | học (§8.4) | margin 0.2 | always |
  |---|---|---|---|
  | bài báo | 31.6 s, 0.400 | 33.4 s, 0.393 | 33.0 s, 0.400 |
  | 0.4 m/s | 36.8 s, 0.303 | 73.4 s, 0.260 | 32.8 s, **0.397** |
  | 0.5 m/s | 40.0 s, 0.330 | 42.8 s, **0.393** | 46.2 s, 0.044 |
  | 0.6 m/s | 55.8 s, 0.164 | 35.8 s, **0.340** | 50.4 s, 0.139 |
  | 0.8 m/s | 64.4 s, 0.185 | 43.2 s, 0.288 | 52.4 s, **0.381** |

**Nhận xét.** Không có bản nào thắng ổn định. d_min ở vật cản nhanh nhảy 0.04–0.40 m giữa
các bản gần giống nhau (ví dụ always: 0.397 ở 0.4 m/s nhưng 0.044 ở 0.5 m/s). Nghĩa là
**một seed mỗi kịch bản không đủ** để kết luận về d_min; cần chạy nhiều seed (lệch thời
điểm/vị trí vật cản) rồi so trung vị và tỉ lệ chạy có d_min < 0.4 m. margin 0.2 có vẻ cân
bằng nhất (d_min ≥ 0.26 ở mọi tốc độ) nhưng chưa đủ bằng chứng. Mặc định vẫn là lần 5 §8.4.
