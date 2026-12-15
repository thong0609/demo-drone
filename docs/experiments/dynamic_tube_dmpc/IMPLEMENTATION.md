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
