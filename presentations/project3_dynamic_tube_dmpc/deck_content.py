"""Slide content loaded by the HUST OOXML builder in build_deck.py."""
SOURCE_FOOT='Dai, Liao, Chen • Drones 2026, 10(3), 177 • DOI: 10.3390/drones10030177'

def make(title,subtitle,legend,num):
    return Slide(title,subtitle,legend,SOURCE_FOOT,num)

def picture(slide,x,y,w,h,name,caption):
    path=ROOT/'assets'/name
    raw=Image.open(path).convert('RGB')
    ratio=min(w/raw.width,h/raw.height)
    ww=raw.width*ratio;hh=raw.height*ratio;xx=x+(w-ww)/2;yy=y+(h-hh)/2
    key='paper_'+name;math_files['ppt/media/'+key]=path.read_bytes()
    slide.id+=1;pic=sub(slide.tree,P,'pic');nv=sub(pic,P,'nvPicPr')
    sub(nv,P,'cNvPr',id=slide.id,name='Paper figure',descr=caption)
    sub(nv,P,'cNvPicPr');sub(nv,P,'nvPr');bf=sub(pic,P,'blipFill')
    rid=f'rId{len(slide.rels)+1}';slide.relate(rid,'image','../media/'+key)
    sub(bf,A,'blip',**{tag(R,'embed'):rid});st=sub(bf,A,'stretch');sub(st,A,'fillRect')
    pr=sub(pic,P,'spPr');xf=sub(pr,A,'xfrm');sub(xf,A,'off',x=round(xx*EMU),y=round(yy*EMU))
    sub(xf,A,'ext',cx=round(ww*EMU),cy=round(hh*EMU));geo=sub(pr,A,'prstGeom',prst='rect');sub(geo,A,'avLst')
    slide.image.paste(raw.resize((round(ww*SCALE),round(hh*SCALE))),(round(xx*SCALE),round(yy*SCALE)))
    slide.notes.append('Hình chụp từ PDF, chỉ cắt khung, không vẽ lại: '+caption)

def label(s,x,y,w,text):s.text(x,y,w,.38,text,11.5,False,GRAY)

def finish(s,index,notes):
    s.notes.append(notes)
    s.save(index)

def node(s,x,y,w,h,heading,body,color=RED):
    s.rect(x,y,w,h,LIGHT,'E2E6EC');s.rect(x,y,.055,h,color)
    s.text(x+.16,y+.10,w-.32,.34,heading,18,True,color)
    s.text(x+.16,y+.56,w-.32,h-.64,body,17)

def arrow(s,x,y,w,h,direction='→'):s.text(x,y,w,h,direction,27,True,RED,'ctr')

s=make('BÀI TOÁN: ĐƯA CẢ ĐÀN QUA HÀNH LANG HẸP',
       'Đàn UAV phải tới đích trong tube, trong khi vật cản có thể đi vào hành lang.',
       'Tube: miền không gian được phép bay. Đường tâm mô tả tuyến; UAV có thể chọn quỹ đạo khác nhau bên trong.\nHôm nay: tìm hiểu bài toán và hai cơ chế chính của tác giả; chưa tái hiện mô phỏng hoặc bay thử.',1)
picture(s,.75,1.85,7.2,2.1,'figure4a_global_tube.png','Hình 4(a), trang 11: tube toàn cục và đoạn tube cục bộ. Dai et al., CC BY 4.0.')
label(s,.85,4.05,7.1,'Hình 4(a), tr. 11 • Tube toàn cục và vùng quan sát cục bộ • CC BY 4.0')
node(s,8.3,1.75,4.25,1.4,'1. VẬT CẢN XÂM NHẬP','Tube cố định có thể bị chặn.')
node(s,8.3,3.35,4.25,1.4,'2. UAV TRÁNH NHAU','Tube hẹp hạn chế chỗ cơ động.')
s.text(.85,4.85,7.05,.64,'Cần đồng thời: không chạm vật cản, không ra ngoài tube và không va nhau.',21,True)
finish(s,3,'Mở bài khoảng 60 giây. Hãy chỉ rõ ba đối tượng trên hình: tube, các UAV, vật cản màu tím. Tube là hành lang dùng chung, không phải quỹ đạo cố định của một UAV. Bài toán gồm hai tương tác: môi trường với hành lang và UAV với UAV bên trong hành lang. Đây là hình khái niệm của tác giả, không phải kết quả do sinh viên chạy. Nguồn: §1, §2.4, Hình 4(a).')

s=make('ĐẶT BÀI TOÁN: BIẾT GÌ, TÌM GÌ, GIỮ ĐIỀU GÌ?',
       'Tại mỗi chu kỳ, mỗi UAV tìm một chuỗi gia tốc cho K bước tiếp theo.',
       'p_i, v_i, u_i: vị trí, vận tốc, gia tốc của UAV i; h: chu kỳ cập nhật; K: số bước dự báo.\nKh là thời gian nhìn trước. Đầu vào u_i ở tầng lập kế hoạch, không phải lệnh trực tiếp cho từng động cơ.',2)
node(s,.75,1.7,3.85,2.06,'ĐẦU VÀO','Tube ban đầu, đích cục bộ\nTrạng thái UAV, vật cản\nQuỹ đạo dự báo hàng xóm')
node(s,4.8,1.7,3.75,2.06,'BIẾN CẦN TÌM','Chuỗi gia tốc U_i\nSuy ra vị trí, vận tốc\ntrong K bước tương lai')
node(s,8.75,1.7,3.85,2.06,'RÀNG BUỘC','Ở trong tube cập nhật\nGiữ khoảng cách UAV\nGiới hạn tốc độ, gia tốc')
s.formula(.9,4.04,11.5,.48,'v_i[t+h]=v_i[t]+hu_i[t]')
s.formula(.9,4.73,11.5,.65,'p_i[t+h]=p_i[t]+hv_i[t]+0.5h^2u_i[t]')
finish(s,4,'Nguồn: §2.1 (1)–(5), §2.4 (10)–(15). Tác giả dùng mô hình tích phân kép rời rạc, trạng thái gồm vị trí và vận tốc; đầu vào là gia tốc. Đầu vào toàn hệ thống còn gồm thông tin môi trường và tuyến ban đầu, không phải phương pháp nhận diện vật thể từ ảnh. Giả thiết trao đổi dự báo đồng bộ được dùng ở §3.2. Đầu ra của tối ưu là cả chuỗi nhưng chỉ lệnh đầu được thực hiện; quỹ đạo dự báo được chia sẻ. Mục tiêu là tiến tới đích, điều khiển vừa phải và thay đổi lệnh êm. Không đồng nhất giải QP với vòng điều khiển động cơ.')

s=make('PIPELINE TỪ ĐẦU VÀO ĐẾN CHUYỂN ĐỘNG',
       'Hai cơ chế của tác giả tạo ràng buộc; DMPC biến ràng buộc thành lệnh cho từng UAV.',
       'Sơ đồ do người trình bày tổng hợp từ Algorithm 1 và §2–3; mũi tên thể hiện luồng xử lý trong một chu kỳ.\nĐỏ: cập nhật tube; xanh: dự báo nguy cơ giữa UAV. Mỗi UAV giải bài toán riêng với thông tin hàng xóm.',3)
node(s,.8,1.75,3.65,1.36,'1. NHẬN DỮ LIỆU','Trạng thái, vật cản,\ntube và đích cục bộ')
node(s,4.85,1.75,3.65,1.36,'2. CẬP NHẬT TUBE','Biến dạng → làm trơn\n→ ràng buộc biên tube')
node(s,8.9,1.75,3.65,1.36,'3. DỰ BÁO XUNG ĐỘT','Nhận quỹ đạo hàng xóm\n→ bật ràng buộc cần thiết',color='24677A')
arrow(s,4.45,2.13,.4,.55);arrow(s,8.5,2.13,.4,.55);arrow(s,10.3,3.1,.6,.5,'↓')
node(s,8.9,3.65,3.65,1.36,'4. GIẢI QP CỦA UAV i','Biên tube + tránh nhau\n+ mô hình và giới hạn')
node(s,4.85,3.65,3.65,1.36,'5. THỰC HIỆN LỆNH','Lấy gia tốc đầu tiên\n→ bộ điều khiển bám')
node(s,.8,3.65,3.65,1.36,'6. PHẢN HỒI / CHIA SẺ','Đo trạng thái mới\nPhát quỹ đạo dự báo')
arrow(s,8.5,4.02,.4,.55,'←');arrow(s,4.45,4.02,.4,.55,'←')
s.text(.9,5.21,11.6,.36,'Lặp lại: dùng trạng thái mới, cập nhật dữ liệu và giải lại cho tới khi cả đàn qua tube.',16.5,True)
finish(s,5,'Đây là slide trọng tâm, nói chậm 90 giây. Đi theo mũi tên từ trái sang phải hàng trên, xuống rồi từ phải sang trái hàng dưới. Phần 1 xử lý hành lang với môi trường; phần 2 xử lý xung đột giữa các UAV. Hai phần gặp nhau trong QP, không phải hai bộ điều khiển độc lập cùng phát lệnh. Đường phản hồi giúp người nghe thấy kết quả lệnh quay lại thành trạng thái đầu vào. Các thông tin cảm biến và bộ điều khiển bám là giao diện của pipeline; bài không cung cấp một backend perception tổng quát. Tra Algorithm 1 trang 13; §2.4 nói chỉ thực hiện lệnh đầu. Thứ tự phát quỹ đạo và thực hiện lệnh được gom thành bước để dễ trình bày, không đặc tả thời gian mạng.')

s=make('PHẦN 1 — ĐIỀU CHỈNH TUBE KHI BỊ XÂM NHẬP',
       'Giữ tuyến chung, nhường chỗ cục bộ tại khu vực vật cản tiến gần.',
       'Đầu vào: tube hiện tại và vị trí vật cản. Đầu ra: đường tâm cập nhật, làm cơ sở dựng lại biên tube.\nHình minh họa cơ chế biến dạng; lực ảo dùng để sửa hình học, không phải lực tác động trực tiếp lên UAV.',4)
picture(s,.85,1.72,4.75,3.32,'figure3_elastic.png','Hình 3, trang 9: cơ chế tube thích nghi khi vật cản xâm nhập. Dai et al., CC BY 4.0.')
label(s,.85,5.18,5.1,'Hình 3, tr. 9 • Mũi tên đỏ: lực đẩy ảo • CC BY 4.0')
node(s,6.1,1.72,6.35,1.0,'PHÁT HIỆN VÙNG ẢNH HƯỞNG','Vật cản vào ngưỡng δ_safe → kích hoạt sửa cục bộ.')
node(s,6.1,2.98,6.35,1.0,'DỊCH CÁC ĐIỂM ĐƯỜNG TÂM','Đẩy waypoint ra xa vật cản tại vùng bị ảnh hưởng.')
node(s,6.1,4.24,6.35,1.0,'LÀM TRƠN, DỰNG LẠI TUBE','Giữ bán kính; giữ hai đầu; hạn chế thay đổi xa xung đột.')
finish(s,6,'Nguồn: §3.3, Hình 3, (28)–(30). Hãy chỉ vật cản xanh tiến gần và biên tube dịch sang phải. Nội dung văn bản của tác giả thực hiện biến dạng trên các waypoint của đường tâm. Không mô tả đây là chạy lại RRT* hoặc minimum snap của repo: đó là cơ chế khác. Tác giả mong duy trì tuyến liên thông như hạ tầng tồn tại lâu dài; không diễn giải mục tiêu đó thành chứng minh rằng luôn còn đường đi cho mọi vật cản. Đẩy hình học ra xa khác với điều khiển từng UAV tự né.')

s=make('PHẦN 1 — TỪ LỰC ĐẨY ĐẾN ĐƯỜNG TÂM MỚI',
       'Hai phép toán chính: lấy gradient thế đẩy và lọc Gaussian các waypoint sau dịch.',
       'l_a: waypoint đường tâm; O_j: vật cản; U_obs: thế đẩy; w_q: trọng số Gaussian; m: nửa bề rộng bộ lọc.\nl′ là waypoint sau dịch; l_new là sau làm trơn. Biểu thức thứ hai viết lại (30) theo chỉ số từng waypoint.',5)
s.text(.9,1.71,11.5,.36,'Bước 1 — hướng dịch chuyển ra xa vật cản',20,True,RED)
s.formula(.95,2.25,11.4,.70,'f_{total}(l_a,t)=−∇∑_j U_{obs}(l_a,O_j(t))')
s.text(.95,3.02,11.2,.5,'Trong ngưỡng ảnh hưởng: thế đẩy tăng khi khoảng cách giảm; ngoài ngưỡng: thế bằng 0.',18)
s.text(.9,3.86,11.5,.36,'Bước 2 — làm mượt các waypoint đã dịch',20,True,RED)
s.formula(.95,4.37,11.4,.75,'l_{a,new}=(∑_q w_q l′_{a+q}) / (∑_q w_q)')
finish(s,7,'Nguồn: (28)–(30), trang 10. Đổi chỉ số waypoint thành a và chỉ số vật cản thành j để tránh lẫn các chữ i,j của UAV; cấu trúc toán học giữ nguyên. Gradient âm chọn hướng giảm thế. (29) dùng gamma chia cho khoảng cách chuẩn hóa cộng zeta trong vùng ảnh hưởng; gamma điều chỉnh độ mạnh, zeta tránh kỳ dị. Bài chưa nêu đầy đủ luật tích phân hay step size của dịch waypoint, vì vậy không tự thêm l′=l+alpha f rồi gán cho tác giả. Lọc Gaussian là trung bình có trọng số các điểm lân cận. Giữ bán kính là yêu cầu hình học; muốn tái hiện vẫn cần kiểm tra lại khoảng hở sau làm trơn, toàn bộ thể tích tube và tính liên tục theo thời gian. Không coi lọc điểm rời rạc tự chứng minh C2 của mọi đường nội suy.')

s=make('PHẦN 1 — ĐƯA TUBE VÀO RÀNG BUỘC TUYẾN TÍNH',
       'Mỗi UAV chỉ dùng đoạn tube cục bộ, rồi biểu diễn biên bằng các mặt phẳng.',
       'a_tube, b_tube: hệ số mô tả biên; p̂_i[k]: vị trí UAV dự báo tại bước k.\nTheo tác giả: cập nhật đoạn cục bộ khi quá hạn, vật cản thay đổi hoặc UAV gần đích cục bộ.',6)
picture(s,.75,1.75,6.4,3.3,'figure4_local_tube.png','Hình 4(a,b), trang 11: trích xuất và tái tạo tube cục bộ. Dai et al., CC BY 4.0.')
label(s,.8,5.24,6.4,'Hình 4, tr. 11 • Vùng cục bộ trước và sau cập nhật • CC BY 4.0')
s.text(7.55,1.78,4.8,.55,'TUBE → MIỀN LỒI → QP',20,True,RED)
s.text(7.55,2.6,4.8,1.15,'Cắt theo vùng quan sát.\nTạo miền lồi cục bộ.\nChuyển biên thành bất đẳng thức.',19)
s.formula(7.45,4.2,4.9,.65,'a_{tube}^T p̂_i[k]≤b_{tube}')
finish(s,8,'Nguồn: §3.3, (31)–(32), Hình 4. Hình (a) cho biết vì sao không giải hình học toàn tuyến trong từng QP; hình (b) minh họa điều chỉnh đoạn cục bộ. Mỗi mặt phẳng thêm một bất đẳng thức tuyến tính. Slide viết hệ số a_tube,b_tube theo từng vị trí dự báo để diễn giải, không phải bản chép ma trận xếp chồng (32). Điểm cần kiểm chứng khi tái hiện: bao lồi của các điểm trong tube cong không tự nằm trong tube. Cần điều kiện chọn đoạn hay phép kiểm tra containment. Đây là giới hạn của lập luận hình học, không phải kết quả thí nghiệm báo lỗi. Phân biệt khẳng định của tác giả với phần tự kiểm tra ở PLANNER.md §18.4.')

s=make('PHẦN 2 — VÌ SAO KHÔNG BẬT MỌI RÀNG BUỘC?',
       'Trong tube hẹp, nhiều miền tránh nhau có thể thu hẹp mạnh không gian tìm nghiệm.',
       'BVC: Buffered Voronoi Cell — miền phân chia có chừa khoảng cách an toàn giữa các UAV.\nHình là minh họa lập luận của tác giả; báo cáo này chưa có thực nghiệm so sánh để định lượng lợi ích.',7)
picture(s,.85,1.78,11.6,2.57,'figure2_risk.png','Hình 2, trang 8: tránh nhau với ràng buộc tĩnh và cơ chế theo nguy cơ dự báo. Dai et al., CC BY 4.0.')
label(s,.9,4.46,11.4,'Hình 2, tr. 8 • Trái: hạn chế bởi phân chia tĩnh; phải: cập nhật theo nguy cơ • CC BY 4.0')
s.text(.95,4.96,11.2,.68,'Ý tưởng: chỉ kích hoạt tránh nhau cho cặp UAV và các bước dự báo có nguy cơ.',20,True,RED)
finish(s,9,'Nguồn: §3.2, Hình 2. Giải thích các chấm là vị trí dự báo, tam giác là đích tiếp theo. Luôn áp đặt nhiều mặt phẳng tránh nhau có thể làm bài toán khó có nghiệm dù vẫn có cách phối hợp theo thời gian. Cơ chế đề xuất chọn hàng xóm có nguy cơ thay vì đặt mọi ràng buộc cho mọi cặp ở mọi bước. Không nói mọi phương pháp BVC đều luôn thất bại, cũng không nói loại constraint tự bảo đảm luôn có nghiệm. Mục tiêu của hai cơ chế khác nhau: phần 1 sửa hành lang với vật cản, phần 2 giảm xung đột UAV với UAV.')

s=make('PHẦN 2 — DỰ BÁO NGUY CƠ, BẬT ĐÚNG THỜI ĐIỂM',
       'Kiểm tra khoảng cách giữa hai quỹ đạo dự báo tại cùng một bước tương lai.',
       'p̄_i, p̄_j: quỹ đạo giả định đã biết; Θ_r: hệ số vùng an toàn theo hướng; r′_min: ngưỡng có đệm sai số.\nk_risk: bước đầu phát hiện nguy cơ. h là chu kỳ, K là số bước; không dùng horizon để thay cho kiểm tra khoảng cách.',8)
s.formula(.9,1.75,11.5,.64,'d_{ij}[k]=‖Θ_r^{−1}(p̄_i[k]−p̄_j[k])‖')
s.formula(.9,2.76,11.5,.64,'j∈A_i  ⇔  min_{1≤k≤K} d_{ij}[k]≤r′_{min},  j≠i')
node(s,.85,3.9,5.55,1.28,'TRƯỚC k_risk','Chưa bật BVC cho cặp này\nở các bước trước nguy cơ.',color='24677A')
node(s,6.8,3.9,5.55,1.28,'TỪ k_risk ĐẾN K','Bật ràng buộc tránh nhau\ncho cặp UAV đã được chọn.',color='24677A')
finish(s,10,'Nguồn: (26)–(27), §3.2. Hai công thức được rút gọn ký hiệu thời điểm hiện tại để dễ đọc. Thanh timeline được diễn giải bằng hai ô: các bước trước nguy cơ chưa bật BVC cho cặp xét; từ bước nguy cơ đầu tới K đều bật, không chỉ đúng một bước va chạm. Khi A_i rỗng, cơ chế này chưa kích hoạt constraint tránh nhau, nhưng các ràng buộc tube, động học vẫn còn. Ví dụ giả định: K=10, phát hiện lần đầu ở k=4 thì bật ở 4,5,...,10. Đây là ví dụ logic, không phải run hay số liệu bài. Mô hình vùng an toàn bao gồm downwash và margin định vị; không đồng nhất sai số Gaussian với bound tuyệt đối. Chưa chứng minh nghiệm mới không phát sinh nguy cơ khác chỉ từ việc hai quỹ đạo cũ an toàn.')

s=make('HAI PHẦN GẶP NHAU TRONG BÀI TOÁN QP',
       'Mỗi UAV tối ưu tiến tới đích, công sức điều khiển và độ êm của lệnh.',
       'U_i: chuỗi gia tốc; F_pos: phạt cách đích; F_u: phạt độ lớn gia tốc; F_Δu: phạt thay đổi gia tốc.\nA_all, b_all gom các ràng buộc tuyến tính. Đây là bài toán cục bộ cho một UAV, không phải tối ưu tập trung cả đàn.',9)
s.formula(.85,1.7,11.65,.65,'min_{U_i} F_i(U_i)=F_{pos,i}+F_{u,i}+F_{Δu,i}')
s.formula(.85,2.72,11.65,.55,'A_{all}U_i≤b_{all}')
node(s,.85,3.78,3.7,1.55,'BIÊN TUBE','Đến từ phần 1:\nmiền bay cục bộ\nsau điều chỉnh.')
node(s,4.8,3.78,3.7,1.55,'TRÁNH UAV','Đến từ phần 2:\nnhững cặp, bước\nđã kích hoạt.',color='24677A')
node(s,8.75,3.78,3.7,1.55,'GIỚI HẠN UAV','Mô hình dự báo\nvà giới hạn\nvận tốc, gia tốc.')
finish(s,11,'Nguồn: (21)–(23), (27), (32)–(41). QP là tối ưu bậc hai với ràng buộc tuyến tính sau khi tác giả đưa bài toán về dạng tính toán. Không nói khoảng cách tránh nhau phi tuyến tự nhiên đã là tuyến tính. Dùng P_i=A_pos X_ti+B_pos U_i để thay vị trí dự báo thành hàm của biến U_i; do đó các mặt phẳng tube và tránh nhau thành bất đẳng thức đối với U_i. Hàm mục tiêu ba phần; penalty gia tốc là proxy công sức điều khiển, không phải đo điện năng pin trực tiếp. Công thức norm giới hạn ban đầu và dạng hộp trong (23) cần thống nhất nếu tái hiện, không tự coi chúng tương đương với mọi norm.')

s=make('KHÉP VÒNG: TỐI ƯU XONG THÌ UAV LÀM GÌ?',
       'Tính nhiều bước tương lai, chỉ thực hiện bước đầu rồi dùng phản hồi để lập kế hoạch lại.',
       'u_i* là chuỗi tối ưu. Bộ điều khiển bám chuyển lệnh kế hoạch thành chuyển động; trạng thái đo quay về đầu vào.\nAPT: quỹ đạo dự báo giả định được trao đổi giữa UAV; bài dùng giả thiết chia sẻ thông tin đồng bộ.',10)
node(s,.85,1.85,3.65,1.5,'NGHIỆM QP','U_i* → quỹ đạo P_i*\nChọn gia tốc đầu tiên')
node(s,4.85,1.85,3.65,1.5,'ĐIỀU KHIỂN / UAV','Thực hiện trong h\nTrạng thái thực thay đổi')
node(s,8.85,1.85,3.65,1.5,'ĐO VÀ GIẢI LẠI','Đọc p_i, v_i mới\nCập nhật tube, dự báo')
arrow(s,4.45,2.3,.4,.6);arrow(s,8.45,2.3,.4,.6)
s.rect(.9,3.85,11.5,1.26,'EDF3F5')
s.text(1.1,4.0,11.1,.83,'Chia sẻ P_i* cho hàng xóm → nhận dự báo của họ ở chu kỳ sau.\nLặp: trạng thái mới → hai cơ chế ràng buộc → QP → lệnh mới.',21,True,'24677A')
finish(s,12,'Nguồn: §2.4 và Algorithm 1 trang 13. Chốt end to end: đầu vào không dừng ở tạo tube, đầu ra cũng không dừng ở nghiệm tối ưu. Cần có lệnh thực hiện, chuyển động, đo và phản hồi. Khi hàng xóm cũng đổi kế hoạch, mọi UAV cùng lặp logic này. Đó là phân tán ở mức thuật toán, không có nghĩa mọi thí nghiệm đã chạy onboard. Trong thử bay của tác giả, các bài toán cục bộ chạy thành luồng trên máy mặt đất và gửi lệnh tới máy bay. Không gán cho sinh viên đã thực hiện luồng hardware này. Bài để bất đồng bộ và trễ truyền thông làm hướng sau; trình bày đây là giả thiết, không thêm scheduler hay bảo đảm mới.')

s=make('VÍ DỤ DIỄN GIẢI MỘT CHU KỲ CẬP NHẬT',
       'Một vật cản tiến vào tube, đồng thời hai UAV dự kiến đi quá gần nhau.',
       'Ví dụ định tính do người trình bày đặt ra để giải thích pipeline, không phải mô phỏng hoặc kết quả của bài.\nHai cơ chế cùng tham gia một lần giải: vật cản tác động hình học tube; xung đột UAV tác động ràng buộc tránh nhau.',11)
node(s,.85,1.75,3.7,2.38,'TRƯỚC CẬP NHẬT','Có tube và trạng thái mới.\nVật cản gần hành lang.\nDự báo hai UAV có\nkhoảng cách dưới ngưỡng.')
node(s,4.8,1.75,3.7,2.38,'TRONG LẦN GIẢI','1. Dịch, làm trơn tube.\n2. Tạo biên cục bộ.\n3. Bật BVC cần thiết.\n4. Ghép constraint, giải QP.')
node(s,8.75,1.75,3.7,2.38,'SAU KHI CÓ NGHIỆM','Lấy lệnh đầu để bám.\nPhát quỹ đạo mới.\nĐo lại trạng thái.\nKiểm tra ở chu kỳ sau.')
s.text(.95,4.65,11.2,.72,'Đường đi của UAV nằm trong tube đã sửa và chịu ràng buộc tránh nhau tại các bước được kích hoạt.',21,True)
finish(s,13,'Dành khoảng 45–60 giây kể lại toàn bộ phương pháp bằng lời của mình. Không dùng số đo khoảng cách hay thời gian giả làm dữ liệu thực nghiệm. Nếu được hỏi solver vô nghiệm thì sao: phần đã đọc chưa cung cấp một chính sách fallback đầy đủ cho mọi tình huống; không tự khẳng định hover là luôn an toàn. Ví dụ chỉ mô tả quy trình khi bài toán có nghiệm, chưa chứng minh sự tồn tại nghiệm. Có thể nhắc bất kỳ thay đổi tube nào cũng cần kiểm tra có phù hợp trạng thái hiện tại của UAV hay không.')

s=make('PHẠM VI BÁO CÁO VÀ ĐIỀU CẦN NHỚ',
       'Đã tìm hiểu cách ghép tube thích nghi với tránh nhau theo nguy cơ trong DMPC.',
       'Nguồn chính: Dai, Liao, Chen, Drones 2026, 10(3), 177; §2–3, Hình 2–4 và Algorithm 1.\nDOI: 10.3390/drones10030177. Hình trích từ PDF của tác giả, CC BY 4.0. Báo cáo này chưa có thí nghiệm riêng.',12)
node(s,.85,1.75,5.55,2.52,'HAI Ý CHÍNH','1. Sửa hành lang khi vật cản xâm nhập.\n2. Bật tránh nhau theo quỹ đạo dự báo.\nCùng tạo ràng buộc cho QP\ncủa mỗi UAV.')
node(s,6.8,1.75,5.55,2.52,'GIỚI HẠN PHẦN ĐÃ LÀM','Đã đọc và phân tích phương pháp.\nChưa viết solver hoặc tái hiện.\nChưa đo hiệu quả và độ trễ.\nChưa kết luận tốt hơn repo hiện tại.')
s.text(.95,4.72,11.2,.70,'Cần kiểm tra thêm: miền lồi có nằm trong tube? Tube đổi còn khả thi? Nghiệm mới có phát sinh xung đột?',20,True)
finish(s,14,'Kết bài: hai cơ chế tạo ràng buộc, DMPC biến chúng thành lệnh, phản hồi đóng vòng. Không đưa bảng kết quả vào vì phạm vi trình bày là tìm hiểu phương pháp. Không có ADMM hoặc DCBF được triển khai trong báo cáo này. Các câu hỏi cuối là phân tích của người đọc: (1) containment của miền lồi trong tube cong; (2) tính khả thi khi tube thay đổi và không gian phanh, vì horizon dài hơn thời gian dừng chưa đủ; (3) tính nhất quán của kích hoạt theo quỹ đạo cũ với nghiệm mới và an toàn giữa mẫu. Khi hỏi sâu về (24)–(25), có kiểm tra dấu một chiều trong PLANNER.md §18.3; chưa đối chiếu code tác giả nên không kết luận implementation sai. Những điểm này để trao đổi, không biến phần trình bày hai cơ chế thành kết luận bác bỏ bài. Thời lượng gợi ý: 12–15 phút, ưu tiên slide pipeline và hai phần chính.')
