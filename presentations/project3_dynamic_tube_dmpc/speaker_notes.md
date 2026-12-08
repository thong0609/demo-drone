# Ghi chú thuyết trình — Dynamic Tube-Based DMPC

Thời lượng gợi ý: 12–15 phút. Hai trang đầu giữ nhận diện HUST và bìa. Các mục dưới theo số nội dung 1–12 (trang PowerPoint 3–14). Đây là báo cáo đọc phương pháp, chưa tái hiện thí nghiệm.

## 1. BÀI TOÁN: ĐƯA CẢ ĐÀN QUA HÀNH LANG HẸP

Hình chụp từ PDF, chỉ cắt khung, không vẽ lại: Hình 4(a), trang 11: tube toàn cục và đoạn tube cục bộ. Dai et al., CC BY 4.0.

Mở bài khoảng 60 giây. Hãy chỉ rõ ba đối tượng trên hình: tube, các UAV, vật cản màu tím. Tube là hành lang dùng chung, không phải quỹ đạo cố định của một UAV. Bài toán gồm hai tương tác: môi trường với hành lang và UAV với UAV bên trong hành lang. Đây là hình khái niệm của tác giả, không phải kết quả do sinh viên chạy. Nguồn: §1, §2.4, Hình 4(a).

## 2. ĐẶT BÀI TOÁN: BIẾT GÌ, TÌM GÌ, GIỮ ĐIỀU GÌ?

Nguồn: §2.1 (1)–(5), §2.4 (10)–(15). Tác giả dùng mô hình tích phân kép rời rạc, trạng thái gồm vị trí và vận tốc; đầu vào là gia tốc. Đầu vào toàn hệ thống còn gồm thông tin môi trường và tuyến ban đầu, không phải phương pháp nhận diện vật thể từ ảnh. Giả thiết trao đổi dự báo đồng bộ được dùng ở §3.2. Đầu ra của tối ưu là cả chuỗi nhưng chỉ lệnh đầu được thực hiện; quỹ đạo dự báo được chia sẻ. Mục tiêu là tiến tới đích, điều khiển vừa phải và thay đổi lệnh êm. Không đồng nhất giải QP với vòng điều khiển động cơ.

## 3. PIPELINE TỪ ĐẦU VÀO ĐẾN CHUYỂN ĐỘNG

Đây là slide trọng tâm, nói chậm 90 giây. Đi theo mũi tên từ trái sang phải hàng trên, xuống rồi từ phải sang trái hàng dưới. Phần 1 xử lý hành lang với môi trường; phần 2 xử lý xung đột giữa các UAV. Hai phần gặp nhau trong QP, không phải hai bộ điều khiển độc lập cùng phát lệnh. Đường phản hồi giúp người nghe thấy kết quả lệnh quay lại thành trạng thái đầu vào. Các thông tin cảm biến và bộ điều khiển bám là giao diện của pipeline; bài không cung cấp một backend perception tổng quát. Tra Algorithm 1 trang 13; §2.4 nói chỉ thực hiện lệnh đầu. Thứ tự phát quỹ đạo và thực hiện lệnh được gom thành bước để dễ trình bày, không đặc tả thời gian mạng.

## 4. PHẦN 1 — ĐIỀU CHỈNH TUBE KHI BỊ XÂM NHẬP

Hình chụp từ PDF, chỉ cắt khung, không vẽ lại: Hình 3, trang 9: cơ chế tube thích nghi khi vật cản xâm nhập. Dai et al., CC BY 4.0.

Nguồn: §3.3, Hình 3, (28)–(30). Hãy chỉ vật cản xanh tiến gần và biên tube dịch sang phải. Nội dung văn bản của tác giả thực hiện biến dạng trên các waypoint của đường tâm. Không mô tả đây là chạy lại RRT* hoặc minimum snap của repo: đó là cơ chế khác. Tác giả mong duy trì tuyến liên thông như hạ tầng tồn tại lâu dài; không diễn giải mục tiêu đó thành chứng minh rằng luôn còn đường đi cho mọi vật cản. Đẩy hình học ra xa khác với điều khiển từng UAV tự né.

## 5. PHẦN 1 — TỪ LỰC ĐẨY ĐẾN ĐƯỜNG TÂM MỚI

Nguồn: (28)–(30), trang 10. Đổi chỉ số waypoint thành a và chỉ số vật cản thành j để tránh lẫn các chữ i,j của UAV; cấu trúc toán học giữ nguyên. Gradient âm chọn hướng giảm thế. (29) dùng gamma chia cho khoảng cách chuẩn hóa cộng zeta trong vùng ảnh hưởng; gamma điều chỉnh độ mạnh, zeta tránh kỳ dị. Bài chưa nêu đầy đủ luật tích phân hay step size của dịch waypoint, vì vậy không tự thêm l′=l+alpha f rồi gán cho tác giả. Lọc Gaussian là trung bình có trọng số các điểm lân cận. Giữ bán kính là yêu cầu hình học; muốn tái hiện vẫn cần kiểm tra lại khoảng hở sau làm trơn, toàn bộ thể tích tube và tính liên tục theo thời gian. Không coi lọc điểm rời rạc tự chứng minh C2 của mọi đường nội suy.

## 6. PHẦN 1 — ĐƯA TUBE VÀO RÀNG BUỘC TUYẾN TÍNH

Hình chụp từ PDF, chỉ cắt khung, không vẽ lại: Hình 4(a,b), trang 11: trích xuất và tái tạo tube cục bộ. Dai et al., CC BY 4.0.

Nguồn: §3.3, (31)–(32), Hình 4. Hình (a) cho biết vì sao không giải hình học toàn tuyến trong từng QP; hình (b) minh họa điều chỉnh đoạn cục bộ. Mỗi mặt phẳng thêm một bất đẳng thức tuyến tính. Slide viết hệ số a_tube,b_tube theo từng vị trí dự báo để diễn giải, không phải bản chép ma trận xếp chồng (32). Điểm cần kiểm chứng khi tái hiện: bao lồi của các điểm trong tube cong không tự nằm trong tube. Cần điều kiện chọn đoạn hay phép kiểm tra containment. Đây là giới hạn của lập luận hình học, không phải kết quả thí nghiệm báo lỗi. Phân biệt khẳng định của tác giả với phần tự kiểm tra ở PLANNER.md §18.4.

## 7. PHẦN 2 — VÌ SAO KHÔNG BẬT MỌI RÀNG BUỘC?

Hình chụp từ PDF, chỉ cắt khung, không vẽ lại: Hình 2, trang 8: tránh nhau với ràng buộc tĩnh và cơ chế theo nguy cơ dự báo. Dai et al., CC BY 4.0.

Nguồn: §3.2, Hình 2. Giải thích các chấm là vị trí dự báo, tam giác là đích tiếp theo. Luôn áp đặt nhiều mặt phẳng tránh nhau có thể làm bài toán khó có nghiệm dù vẫn có cách phối hợp theo thời gian. Cơ chế đề xuất chọn hàng xóm có nguy cơ thay vì đặt mọi ràng buộc cho mọi cặp ở mọi bước. Không nói mọi phương pháp BVC đều luôn thất bại, cũng không nói loại constraint tự bảo đảm luôn có nghiệm. Mục tiêu của hai cơ chế khác nhau: phần 1 sửa hành lang với vật cản, phần 2 giảm xung đột UAV với UAV.

## 8. PHẦN 2 — DỰ BÁO NGUY CƠ, BẬT ĐÚNG THỜI ĐIỂM

Nguồn: (26)–(27), §3.2. Hai công thức được rút gọn ký hiệu thời điểm hiện tại để dễ đọc. Thanh timeline được diễn giải bằng hai ô: các bước trước nguy cơ chưa bật BVC cho cặp xét; từ bước nguy cơ đầu tới K đều bật, không chỉ đúng một bước va chạm. Khi A_i rỗng, cơ chế này chưa kích hoạt constraint tránh nhau, nhưng các ràng buộc tube, động học vẫn còn. Ví dụ giả định: K=10, phát hiện lần đầu ở k=4 thì bật ở 4,5,...,10. Đây là ví dụ logic, không phải run hay số liệu bài. Mô hình vùng an toàn bao gồm downwash và margin định vị; không đồng nhất sai số Gaussian với bound tuyệt đối. Chưa chứng minh nghiệm mới không phát sinh nguy cơ khác chỉ từ việc hai quỹ đạo cũ an toàn.

## 9. HAI PHẦN GẶP NHAU TRONG BÀI TOÁN QP

Nguồn: (21)–(23), (27), (32)–(41). QP là tối ưu bậc hai với ràng buộc tuyến tính sau khi tác giả đưa bài toán về dạng tính toán. Không nói khoảng cách tránh nhau phi tuyến tự nhiên đã là tuyến tính. Dùng P_i=A_pos X_ti+B_pos U_i để thay vị trí dự báo thành hàm của biến U_i; do đó các mặt phẳng tube và tránh nhau thành bất đẳng thức đối với U_i. Hàm mục tiêu ba phần; penalty gia tốc là proxy công sức điều khiển, không phải đo điện năng pin trực tiếp. Công thức norm giới hạn ban đầu và dạng hộp trong (23) cần thống nhất nếu tái hiện, không tự coi chúng tương đương với mọi norm.

## 10. KHÉP VÒNG: TỐI ƯU XONG THÌ UAV LÀM GÌ?

Nguồn: §2.4 và Algorithm 1 trang 13. Chốt end to end: đầu vào không dừng ở tạo tube, đầu ra cũng không dừng ở nghiệm tối ưu. Cần có lệnh thực hiện, chuyển động, đo và phản hồi. Khi hàng xóm cũng đổi kế hoạch, mọi UAV cùng lặp logic này. Đó là phân tán ở mức thuật toán, không có nghĩa mọi thí nghiệm đã chạy onboard. Trong thử bay của tác giả, các bài toán cục bộ chạy thành luồng trên máy mặt đất và gửi lệnh tới máy bay. Không gán cho sinh viên đã thực hiện luồng hardware này. Bài để bất đồng bộ và trễ truyền thông làm hướng sau; trình bày đây là giả thiết, không thêm scheduler hay bảo đảm mới.

## 11. VÍ DỤ DIỄN GIẢI MỘT CHU KỲ CẬP NHẬT

Dành khoảng 45–60 giây kể lại toàn bộ phương pháp bằng lời của mình. Không dùng số đo khoảng cách hay thời gian giả làm dữ liệu thực nghiệm. Nếu được hỏi solver vô nghiệm thì sao: phần đã đọc chưa cung cấp một chính sách fallback đầy đủ cho mọi tình huống; không tự khẳng định hover là luôn an toàn. Ví dụ chỉ mô tả quy trình khi bài toán có nghiệm, chưa chứng minh sự tồn tại nghiệm. Có thể nhắc bất kỳ thay đổi tube nào cũng cần kiểm tra có phù hợp trạng thái hiện tại của UAV hay không.

## 12. PHẠM VI BÁO CÁO VÀ ĐIỀU CẦN NHỚ

Kết bài: hai cơ chế tạo ràng buộc, DMPC biến chúng thành lệnh, phản hồi đóng vòng. Không đưa bảng kết quả vào vì phạm vi trình bày là tìm hiểu phương pháp. Không có ADMM hoặc DCBF được triển khai trong báo cáo này. Các câu hỏi cuối là phân tích của người đọc: (1) containment của miền lồi trong tube cong; (2) tính khả thi khi tube thay đổi và không gian phanh, vì horizon dài hơn thời gian dừng chưa đủ; (3) tính nhất quán của kích hoạt theo quỹ đạo cũ với nghiệm mới và an toàn giữa mẫu. Khi hỏi sâu về (24)–(25), có kiểm tra dấu một chiều trong PLANNER.md §18.3; chưa đối chiếu code tác giả nên không kết luận implementation sai. Những điểm này để trao đổi, không biến phần trình bày hai cơ chế thành kết luận bác bỏ bài. Thời lượng gợi ý: 12–15 phút, ưu tiên slide pipeline và hai phần chính.
