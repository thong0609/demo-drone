# Project III — Tìm hiểu Dynamic Tube-Based DMPC

Bản trình bày theo mẫu HUST trong
`../project3_dynamic_tube_horizon/Project-III-Tube-dong-Horizon-bao-cao.pptx`.
Giữ nhận diện, thông tin sinh viên và giảng viên; thay nội dung bằng bài của
Dai, Liao, Chen. Bản trình bày cũ được giữ nguyên.

- [PowerPoint](Project-III-Dynamic-Tube-DMPC-tim-hieu.pptx): 14 trang, gồm mở đầu,
  bìa và 12 trang nội dung. Văn bản, hộp và sơ đồ pipeline có thể chỉnh sửa.
- [PDF](Project-III-Dynamic-Tube-DMPC-tim-hieu.pdf): xuất từ PowerPoint bằng
  LibreOffice để kiểm tra bố cục.
- [Ghi chú thuyết trình](speaker_notes.md): giải thích từng trang; cũng có trong
  Notes của PowerPoint. Thời lượng gợi ý 12–15 phút.
- `assets/`: hình chụp Hình 2–4 từ PDF tác giả; chỉ cắt khung, không vẽ lại.
  `provenance.json` ghi trang, tọa độ cắt, DOI, giấy phép và hash nguồn.
- `content.json`, `deck_content.py`: nội dung và công thức.
- `layout-check.json`, `validation.json`: kết quả kiểm tra kỹ thuật.
- `rendered/`, `contact-sheet.png`: ảnh kiểm tra từ PDF kết xuất.

Mạch trình bày: bài toán và hai khó khăn → đầu vào/đầu ra/ràng buộc → pipeline
khép vòng → phần 1 (biến dạng tube và ràng buộc cục bộ) → phần 2 (dự báo nguy cơ
và kích hoạt tránh nhau) → ghép QP → thực hiện lệnh, đo và chia sẻ dự báo → ví
dụ định tính → phạm vi đã tìm hiểu.

Không đưa kết quả thí nghiệm vào phần trình bày. Ví dụ trên trang nội dung 11
chỉ giải thích quy trình, không phải dữ liệu mô phỏng. Các điểm cần kiểm chứng
được ghi ở trang cuối và notes; không mặc định mọi khẳng định an toàn trong bài
đều là bảo đảm đã được sinh viên xác minh. Không thay đổi solver hoặc mô phỏng.

Nguồn: *Safe Swarm Navigation in Constrained Environments: A Dynamic Tube-Based
Distributed MPC Approach*, Drones 2026, 10(3), 177,
[DOI](https://doi.org/10.3390/drones10030177). PDF người dùng cung cấp:
`/home/tts/Downloads/drones-10-00177-v2.pdf` (24 trang, CC BY 4.0).
Phần trọng tâm: §2–3, Hình 2–4, Algorithm 1.

Từ gốc repo:

```bash
python3 presentations/project3_dynamic_tube_dmpc/build_deck.py
libreoffice -env:UserInstallation=file:///tmp/lo_drone_dmpc_review \
  --headless --convert-to pdf --outdir presentations/project3_dynamic_tube_dmpc \
  presentations/project3_dynamic_tube_dmpc/Project-III-Dynamic-Tube-DMPC-tim-hieu.pptx
python3 presentations/project3_dynamic_tube_dmpc/verify_deck.py
```

Công thức là ảnh PNG, ký hiệu gốc giữ trong Notes và `content.json`. Không
chỉnh sửa công thức bằng textbox. Build cần mẫu PPTX nêu trên và các ảnh đã
trích trong `assets/`; không cần tải lại PDF. Đã kiểm tra bằng LibreOffice;
chưa kiểm tra bằng Microsoft PowerPoint.

## Bản thực nghiệm (2026-12-08) — chỉ kịch bản động

- [PowerPoint](Project-III-Dynamic-Tube-DMPC-thuc-nghiem.pptx): 16 trang (mở đầu, bìa,
  14 trang nội dung; 4 trang lý thuyết, 10 trang thực nghiệm). Bản cũ ở trên giữ nguyên.
- Mạch: bài toán → mỗi chu kỳ UAV làm 4 việc → phần 1 (tube cong ra, bao lồi) → phần 2
  (bật tránh nhau theo nguy cơ, QP) → cách làm thực nghiệm (theo bài / tự
  chọn) → kịch bản động → tube né vật cản → diễn biến → so với Bảng 2 → ba phát hiện
  → ablation → kết luận. **Không có kịch bản tĩnh.**
- Build trên Windows (font Arial/Cambria; tự chuyển sang font Linux nếu có):
  `python -X utf8 presentations/project3_dynamic_tube_dmpc/build_deck_experiment.py`.
  Nội dung: `deck_content_experiment.py`; ghi chú: `speaker_notes_experiment.md`;
  manifest: `content_experiment.json`; ảnh xem trước: `preview_experiment/`.
- Hình thực nghiệm lấy từ `docs/experiments/dynamic_tube_dmpc/figures/`;
  `assets/dyn_2_sequence_grid.png` là `dyn_2_sequence.png` xếp lại 2 cột;
  `assets/figure4b_local_tube.png` là phần (b) cắt từ `figure4_local_tube.png`.
- Số liệu: `artifacts/dynamic_tube_dmpc/dynamic/summary.json` và `comparison.md`.
- Chỉ kiểm bằng ảnh xem trước của builder (PIL) và python-pptx; chưa mở bằng
  PowerPoint hay LibreOffice.
- [Hướng dẫn thuyết trình](HUONG_DAN_THUYET_TRINH.md): giải thích từng trang, lời nói mẫu và câu hỏi hay gặp.
