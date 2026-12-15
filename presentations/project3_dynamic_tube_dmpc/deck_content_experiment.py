"""Slide content for build_deck_experiment.py: method (condensed) + dynamic-scenario experiment.

Static scenario is deliberately excluded. Numbers come from
artifacts/dynamic_tube_dmpc/dynamic/summary.json, artifacts/dynamic_tube_dmpc/comparison.md
and docs/experiments/dynamic_tube_dmpc/IMPLEMENTATION.md §6 (2026-12-08).
"""
SOURCE_FOOT='Dai, Liao, Chen • Drones 2026, 10(3), 177 • DOI: 10.3390/drones10030177'
EXP_FOOT='Thực nghiệm tự hiện thực (adaptation 2D) • 2026-12-08 • kịch bản động • configs/experiments/dynamic_tube_dmpc_dynamic.json'
TEAL='24677A'
EXP_SOURCE=None  # marker: experiment slide, no source line shown

def make(title,subtitle,legend,num,source=SOURCE_FOOT):
    # Legend and experiment source line are not shown on the slide (user request 2026-12-08);
    # they are kept in the speaker notes so no information is lost.
    s=Slide(title,subtitle,'',source,num)
    s.notes.append('Chú thích: '+legend.replace(chr(10),' '))
    if source is EXP_SOURCE:s.notes.append('Nguồn: '+EXP_FOOT)
    return s

def picture(slide,x,y,w,h,path,caption,prefix='paper_'):
    raw=Image.open(path).convert('RGB')
    ratio=min(w/raw.width,h/raw.height)
    ww=raw.width*ratio;hh=raw.height*ratio;xx=x+(w-ww)/2;yy=y+(h-hh)/2
    key=prefix+path.name;math_files['ppt/media/'+key]=path.read_bytes()
    slide.id+=1;pic=sub(slide.tree,P,'pic');nv=sub(pic,P,'nvPicPr')
    sub(nv,P,'cNvPr',id=slide.id,name='Figure',descr=caption)
    sub(nv,P,'cNvPicPr');sub(nv,P,'nvPr');bf=sub(pic,P,'blipFill')
    rid=f'rId{len(slide.rels)+1}';slide.relate(rid,'image','../media/'+key)
    sub(bf,A,'blip',**{tag(R,'embed'):rid});st=sub(bf,A,'stretch');sub(st,A,'fillRect')
    pr=sub(pic,P,'spPr');xf=sub(pr,A,'xfrm');sub(xf,A,'off',x=round(xx*EMU),y=round(yy*EMU))
    sub(xf,A,'ext',cx=round(ww*EMU),cy=round(hh*EMU));geo=sub(pr,A,'prstGeom',prst='rect');sub(geo,A,'avLst')
    slide.image.paste(raw.resize((round(ww*SCALE),round(hh*SCALE))),(round(xx*SCALE),round(yy*SCALE)))
    return xx,yy,ww,hh

def paper(slide,x,y,w,h,name,caption):
    picture(slide,x,y,w,h,ROOT/'assets'/name,caption)
    slide.notes.append('Hình chụp từ PDF tác giả, chỉ cắt khung: '+caption)

def figure(slide,x,y,w,h,name,caption):
    r=picture(slide,x,y,w,h,FIGURES/name,caption,'exp_')
    slide.notes.append('Hình do thực nghiệm tạo (drone_bench/cli/plot_dynamic_tube_dmpc.py): '+caption)
    return r

def label(s,x,y,w,text):s.text(x,y,w,.3,text,11,False,GRAY)

def finish(s,index,notes):
    s.notes.append(notes)
    s.save(index)

def node(s,x,y,w,h,heading,body,color=RED,size=17):
    s.rect(x,y,w,h,LIGHT,'E2E6EC');s.rect(x,y,.055,h,color)
    s.text(x+.16,y+.10,w-.32,.34,heading,size+1,True,color)
    s.text(x+.16,y+.54,w-.32,h-.62,body,size)

def arrow(s,x,y,w,h,direction='→'):s.text(x,y,w,h,direction,27,True,RED,'ctr')

def table(s,x,y,widths,row_h,rows,size=15,marks=None,first_bold=False):
    marks=marks or {}
    for r,row in enumerate(rows):
        xx=x;fill='FFFFFF' if r%2 else LIGHT
        if r==0:fill=INK
        for c,cell in enumerate(row):
            s.rect(xx,y+r*row_h,widths[c],row_h,fill,'D5DBE3')
            color=marks.get((r,c),'FFFFFF' if r==0 else INK)
            pad=(row_h-size*1.15/72)/2
            s.text(xx+.1,y+r*row_h+pad,widths[c]-.2,size*1.15/72+.02,cell,size,r==0 or (r,c) in marks or (first_bold and r==1),color,'l' if c==0 else 'ctr')
            xx+=widths[c]

def stat(s,x,y,w,value,caption,color=RED):
    s.text(x,y,w,.62,value,34,True,color)
    s.text(x,y+.66,w,.5,caption,14,False,GRAY)

# 1 ------------------------------------------------------------------------------------------
s=make('BÀI TOÁN: CẢ ĐÀN BAY QUA HÀNH LANG HẸP',
       'Cả đàn phải bay tới đích trong tube, mà vật cản lại có thể đi vào tube.',
       'Tube là hành lang được phép bay. Mỗi UAV tự chọn đường đi riêng bên trong tube.\nLần này: tóm tắt phương pháp, rồi tới phần mình tự code và chạy kịch bản vật cản động.',1)
paper(s,.75,1.85,7.2,2.1,'figure4a_global_tube.png','Hình 4(a), trang 11: tube toàn cục và đoạn tube cục bộ. Dai et al., CC BY 4.0.')
label(s,.85,4.05,7.1,'Hình 4(a), tr. 11 • Tube toàn cục và đoạn tube cục bộ • CC BY 4.0')
node(s,8.3,1.7,4.25,1.15,'VẬT CẢN ĐI VÀO','Tube phải cong ra để né.')
node(s,8.3,2.98,4.25,1.15,'UAV TRÁNH NHAU','Tube hẹp nên rất chật.')
node(s,8.3,4.26,4.25,1.15,'ĐÃ CHẠY THỬ','12 UAV, 2 vật cản động.',color=TEAL)
s.text(.85,4.6,7.05,.9,'Phải làm được cả ba: không chạm vật cản, không ra khỏi tube, không đâm nhau.',21,True)
finish(s,3,'Khoảng 1 phút. Chỉ trên hình: tube, các UAV, vật cản màu tím. Tube là hành lang dùng chung chứ không phải quỹ đạo của một con. Khác lần trước là lần trước mới đọc bài, lần này đã tự code lại và chạy kịch bản vật cản động của bài, làm ở 2D. Nguồn: §1, §2.4, Hình 4(a).')

# 2 ------------------------------------------------------------------------------------------
s=make('MỖI CHU KỲ, MỖI UAV LÀM 4 VIỆC',
       'Hai việc đầu lo vật cản, việc thứ ba lo đâm nhau, việc cuối gom hết lại để ra lệnh.',
       'UAV được coi là chất điểm: biết vị trí, vận tốc, điều khiển bằng gia tốc. Chu kỳ 0.2 s, nhìn trước 15 bước (3 s).\nAPT: quỹ đạo dự báo mà mỗi UAV gửi cho hàng xóm. Bài giả sử cả đàn gửi nhận cùng lúc.',2)
steps=[('1. SỬA TUBE','Vật cản tới gần thì\nđẩy tube ra, làm mượt.',RED),
       ('2. LẤY ĐOẠN TUBE','Đoạn tube trong tầm\nnhìn → bao lồi.',RED),
       ('3. XEM HÀNG XÓM','Dự báo sắp gần quá\nthì mới bật tránh nhau.',TEAL),
       ('4. GIẢI QP, BAY','Ra 15 bước gia tốc,\nchỉ bay bước đầu.',INK)]
for k,(h,b,c) in enumerate(steps):
    x=.8+k*3.0
    node(s,x,1.85,2.6,1.55,h,b,color=c,size=15)
    if k<3:arrow(s,x+2.6,2.35,.4,.55)
s.rect(.85,3.85,11.7,1.1,'EDF3F5')
s.text(1.05,3.97,11.3,.9,'Bay xong một bước thì đo lại, gửi APT mới cho hàng xóm, rồi lặp lại từ đầu.\nCode của mình làm đúng vòng này cho cả 12 UAV cùng lúc.',18,True,TEAL)
finish(s,4,'Trang này thay cho ba trang đặt bài toán, pipeline và khép vòng ở bản trước. Việc 1 và 2 là phần thứ nhất của bài: tube né vật cản. Việc 3 là phần thứ hai: tránh nhau theo nguy cơ. Việc 4 là DMPC: mỗi UAV giải một bài QP riêng, ra cả chuỗi gia tốc nhưng chỉ dùng bước đầu, chu kỳ sau giải lại. Nguồn: §2.1 (1)–(5), §2.4, Algorithm 1 trang 13.')

# 3 ------------------------------------------------------------------------------------------
s=make('PHẦN 1: TUBE CONG RA ĐỂ NÉ VẬT CẢN',
       'Vật cản tới gần thì đẩy đường tâm ra; UAV chỉ cần biết đoạn tube ngay trước mặt.',
       'Lưu ý khi code: bài không cho hệ số đẩy, bước dịch, cửa sổ làm mượt, nên phải tự chọn (trang 5).\nBao lồi của đoạn tube cong có thể lòi ra ngoài tube. Và QP không có ràng buộc nào với vật cản: chỉ có tube giữ UAV tránh vật cản.',3)
paper(s,.75,1.65,4.4,2.85,'figure3_elastic.png','Hình 3, trang 9: tube thích nghi khi vật cản xâm nhập. Dai et al., CC BY 4.0.')
paper(s,5.6,1.65,7.0,2.85,'figure4b_local_tube.png','Hình 4(b), trang 11: tube cục bộ và bao lồi khi vật cản tới gần (cắt từ Hình 4). Dai et al., CC BY 4.0.')
s.text(.85,4.65,4.3,.85,'Vào vùng ảnh hưởng thì đẩy các điểm đường tâm ra xa, rồi làm mượt lại.',16,True,RED)
s.text(5.7,4.65,6.8,.85,'Lấy đoạn tube trong tầm nhìn, bọc bằng bao lồi; mỗi cạnh thành một ràng buộc tuyến tính trong QP.',16,True,RED)
finish(s,5,'Trang này gộp bốn trang biến dạng tube và ràng buộc tube của bản trước. Công thức đầy đủ (28)–(32) để trong IMPLEMENTATION.md, không đưa lên slide. Biến dạng: lực đẩy là gradient của thế đẩy, chỉ khác 0 trong ngưỡng δ_safe; sau đó lọc Gaussian. Lực này chỉ để sửa hình dạng tube, không đẩy UAV. Bao lồi: mỗi cạnh cho một bất đẳng thức a^T p ≤ b trên vị trí dự báo. Hai điểm cần nói: bao lồi của đoạn cong có thể chứa phần ngoài tube (có hình chứng minh ở trang 12), và QP không có hàng nào giữ UAV cách vật cản.')

# 4 ------------------------------------------------------------------------------------------
s=make('PHẦN 2: SẮP GẦN NHAU THÌ MỚI BẬT TRÁNH NHAU',
       'Chỉ bật tránh nhau khi quỹ đạo dự báo của hai UAV sắp gần hơn 0.4 m.',
       'BVC: nửa mặt phẳng chia đôi khoảng giữa hai UAV, có chừa khoảng an toàn. QP: tối ưu bậc hai với ràng buộc tuyến tính.\nCông thức (25) trong bài bị in ngược dấu (thành kéo hai UAV lại gần nhau); code dùng dạng đúng và có test kiểm tra.',4)
paper(s,1.6,1.6,10.1,2.05,'figure2_risk.png','Hình 2, trang 8: tránh nhau với ràng buộc tĩnh và theo nguy cơ dự báo. Dai et al., CC BY 4.0.')
node(s,.85,3.8,5.6,1.6,'Ý TÁC GIẢ','Bật hết thì tube hẹp quá, khó có\nnghiệm. Nên chỉ bật khi cần.',color=TEAL,size=15)
node(s,6.85,3.8,5.7,1.6,'GOM VÀO QP','Tới đích, gia tốc nhỏ, đổi lệnh êm.\nRàng buộc: tube, BVC, giới hạn v, a.',size=15)
finish(s,6,'Trang này gộp bốn trang tránh nhau, QP và khép vòng của bản trước. Khi nào bật: nếu ở bước dự báo k nào đó hai APT cách nhau dưới r′_min = 0.4 m thì bật BVC cho cặp đó từ bước đó tới hết 15 bước. Hàm mục tiêu có ba phần: cách đích, độ lớn gia tốc, độ thay đổi gia tốc. Bài không nói QP vô nghiệm thì làm gì; code chọn phanh và gửi quỹ đạo phanh cho hàng xóm. Để ý ý tưởng bật muộn này, phần thực nghiệm sẽ thấy chính nó gây vô nghiệm. Nguồn: (24)–(27), (33)–(41), §3.2, Hình 2.')

# 5 ------------------------------------------------------------------------------------------
s=make('THỰC NGHIỆM: CÁI NÀO THEO BÀI, CÁI NÀO TỰ CHỌN',
       'Không có code tác giả nên mình tự code lại: làm theo bài, không phải tái hiện y hệt.',
       'Code: drone_bench/algorithms/dynamic_tube_dmpc/ (Python, numpy/scipy), có 14 test. Mô phỏng 2D, không nhiễu,\nđo đạc hoàn hảo, cả đàn cập nhật cùng lúc. Mỗi lần chạy lưu lại config, mọi trạng thái QP và replay.',5,EXP_SOURCE)
node(s,.85,1.65,5.6,3.05,'THEO BÀI','Mô hình và QP như bài\nh 0.2 s, K 15, v_max 1, a_max 3\nr′_min 0.4 m, bật tránh nhau theo nguy cơ\n12 UAV, tube dài 19.5 m, R = 1 m\n2 vật cản, 0.3 m/s, rồi dừng',color=TEAL,size=16)
node(s,6.8,1.65,5.75,3.05,'TỰ CHỌN (BÀI KHÔNG CHO)','Hệ số đẩy γ 1, ζ 0.1, α 0.3\nMỗi chu kỳ dịch ≤ 0.1 m, lọc ±4 điểm\nTrọng số 1 / 10 / 0.05 / 0.5\nTầm nhìn 1.5 m, bao lồi ≤ 8 đỉnh\nCỡ, đường đi vật cản: ước từ Hình 8',color=GOLD,size=16)
s.text(.9,4.95,11.6,.55,'Hệ số đẩy chỉ chỉnh một lần, lúc chạy tube với vật cản mà chưa có UAV. Không chỉnh theo kết quả của đàn.',16,True,INK)
finish(s,7,'Nhấn mạnh cột phải là mình tự chọn. α và bước dịch: bộ đầu (0.06; 0.05) chậm quá, vật cản vượt qua tube; bộ đang dùng cho khoảng hở tube–vật cản nhỏ nhất 0.64 m, cỡ giống Hình 8. a_max: Bảng 1 ghi 3, văn bản §4.1 ghi 2; chọn 3, có chạy thêm với 2. Solver đầu tiên (Hildreth, giống qp.c của repo) không hội tụ cả với bài khả thi nên bỏ hết kết quả lần đầu, đổi sang phương pháp điểm trong.')

# 6 ------------------------------------------------------------------------------------------
s=make('KỊCH BẢN ĐỘNG: 12 UAV, 2 VẬT CẢN CẮT NGANG TUBE',
       'Một vật cản đi từ trên xuống ở x = 8, một từ dưới lên ở x = 16, tới 13–14 s thì dừng.',
       'Vòng đứt là vùng ảnh hưởng δ_safe = 3.15 m (bán kính tube 1.0 + vật cản 0.65 + ngưỡng 1.5 m của bài).\nĐích của mỗi UAV gắn theo tube, nên tube cong thì đích cũng đi theo.',6,EXP_SOURCE)
figure(s,.7,1.65,8.3,3.6,'dyn_1_scenario.png','Trạng thái đầu kịch bản động: tube, 12 UAV, đường đi hai vật cản và vòng δ_safe.')
node(s,9.3,1.65,3.3,1.15,'ĐÀN','12 UAV, 4 cột × 3',size=16)
node(s,9.3,2.95,3.3,1.15,'VẬT CẢN','r 0.65 m, 0.3 m/s',size=16)
node(s,9.3,4.25,3.3,1.15,'DỪNG','150 s hoặc đủ đích',size=16)
finish(s,8,'Chỉ đàn ở bên trái, hai vật cản và mũi tên. Bài chỉ cho tốc độ 0.3 m/s, còn cỡ và đường đi là ước từ Hình 8. Tới đích khi cách đích dưới 0.2 m. Hàng đầu cách đầu tube 0.4 m, các cột cách nhau 0.6 m, ba làn lệch −0.5, 0, 0.5 m. Con ở hàng đầu nhận đích xa nhất để khỏi cắt nhau.')

# 7 ------------------------------------------------------------------------------------------
s=make('KẾT QUẢ 1: TUBE NÉ ĐƯỢC VẬT CẢN',
       'Phần tube cong ra chạy đúng ý: không UAV nào chạm vật cản.',
       'Hai khoảng hở bên phải là mình đo thêm; Bảng 2 của bài không có hai số này.\nVật cản dừng rồi mà tube vẫn trôi nhẹ (trung bình 0.22 m trong 80–150 s), do lực đẩy và bộ lọc kéo qua kéo lại.',7,EXP_SOURCE)
figure(s,.7,1.7,8.6,3.0,'dyn_3_deformation.png','Phóng to quanh vật cản 1 tại t = 2, 8, 14 s: đường tâm bị đẩy và lọc.')
stat(s,9.65,1.65,3.0,'4.31 m','đường tâm bị đẩy xa nhất (x ≈ 8.1)')
stat(s,9.65,2.95,3.0,'0.64 m','tube cách vật cản gần nhất')
stat(s,9.65,4.25,3.0,'0.93 m','UAV cách mặt vật cản gần nhất',TEAL)
finish(s,9,'Nói cái tốt trước: phần 1 của bài làm được việc. Ba khung là t = 2, 8, 14 s quanh vật cản 1. Đường tâm bị đẩy xa nhất 4.31 m, cỡ giống Hình 8. Nhưng đây là sau khi đã chỉnh hệ số đẩy một lần; với bộ đầu tiên, vật cản đi xuyên qua tube và UAV đi vào trong vật cản. Tube trôi sau khi vật cản dừng là do biến dạng cộng dồn; bài không nói tube có quay về hay không.')

# 8 ------------------------------------------------------------------------------------------
s=make('DIỄN BIẾN THEO THỜI GIAN',
       '10 UAV tới đích trong khoảng 24–34 s; còn 2 con kẹt gần đầu tube tới hết 150 s.',
       'Hình trái: t = 5, 10, 14, 25, 40 s, có đánh số UAV 6 và 9. Số liệu lấy từ steps.json và summary.json của lần chạy chính.\nReplay đầy đủ: artifacts/dynamic_tube_dmpc/dynamic/report.html (chưa bấm thử nút Chạy trên trình duyệt).',8,EXP_SOURCE)
picture(s,.6,1.6,7.2,4.0,ROOT/'assets'/'dyn_2_sequence_grid.png','Ảnh chụp kịch bản động tại t = 5, 10, 14, 25, 40 s.','exp_')
s.notes.append('Hình do thực nghiệm tạo (dyn_2_sequence.png, xếp lại thành lưới 2 cột trong assets/dyn_2_sequence_grid.png).')
rows=[('0–3.5 s','Cứ cách một chu kỳ là cả 12 QP vô nghiệm.',RED),
      ('5.6 s','UAV 6 và 9 cách nhau 0.196 m, ở x ≈ 2.9.',RED),
      ('13–14 s','Vật cản dừng; tube bị đẩy xa nhất 4.31 m.',TEAL),
      ('24–34 s','10/12 UAV tới đích.',TEAL),
      ('150 s','UAV 6, 9 vẫn kẹt, nằm ngoài tube 0.31 / 0.46 m.',RED)]
for k,(t,txt,c) in enumerate(rows):
    y=1.6+k*.81
    s.rect(8.05,y,4.55,.73,LIGHT,'E2E6EC');s.rect(8.05,y,.055,.73,c)
    s.text(8.2,y+.05,4.3,.3,t,14,True,c)
    s.text(8.2,y+.37,4.3,.3,txt,12.5)
finish(s,10,'Kể theo dòng thời gian. Ba mốc đỏ là ba chuyện xấu, hai trang sau sẽ giải thích: dao động lúc đầu, cặp 6–9 sát nhau rồi kẹt, tube bỏ lại hai con. Mốc xanh là chuyện tốt: vật cản dừng, phần lớn đàn qua được. Không có nhiễu hay seed, chạy lại là ra đúng kết quả này.')

# 9 ------------------------------------------------------------------------------------------
s=make('SO VỚI BẢNG 2 CỦA BÀI (CA ĐỘNG)',
       'Với bộ tham số mình chọn, không đạt được mức an toàn như bài báo cáo.',
       'QP vô nghiệm đã kiểm lại bằng LP (scipy HiGHS), tức là vô nghiệm thật chứ không phải solver chưa hội tụ.\nThời gian: Python trên laptop, bài dùng MATLAB trên i7-13700KF nên không so thẳng được. Bài tự ghi lệch: 1.46 ms (Bảng 2), 2.95 ms (văn bản).',9,EXP_SOURCE)
B=RED
table(s,.85,1.6,[4.6,3.45,3.55],.43,[
    ('Chỉ số','Bài (Bảng 2)','Mình chạy'),
    ('Tới đích','12/12','10/12 (hết 150 s)'),
    ('Thời gian xong','49.2 s','— (10 con: 24–34 s)'),
    ('d_min, ngưỡng 0.4 m','0.4062 m','0.196 m'),
    ('s_margin','+1.54 %','−50.9 %'),
    ('QP vô nghiệm / tổng','không báo','1672 / 9000'),
    ('UAV cách thành tube, nhỏ nhất','> 0 (ngầm)','−0.461 m'),
    ('UAV cách mặt vật cản, nhỏ nhất','không báo','0.930 m'),
    ('Giải QP TB / max','1.46 hoặc 2.95 / 43.8 ms','8.1 / 115 ms'),
],15,{(1,2):B,(3,2):B,(4,2):B,(5,2):B,(6,2):B})
finish(s,11,'Đọc cột phải. Chỗ đỏ là chỗ lệch xa bài: 2 con không tới đích, có cặp chỉ cách 0.196 m (một nửa ngưỡng), 1672 QP vô nghiệm thật, có con ra ngoài tube 0.46 m. Nhưng không con nào chạm vật cản. s_margin = (d_min − r′)/r′. Thời gian giải: summary.json hiện tại ghi 8.1 / 115 ms, còn IMPLEMENTATION.md §6.1 ghi 4.6 / 35 ms từ một lần chạy riêng trước đó; cần chạy lại một mình để chốt. Đây là bản mình tự code với nhiều tham số tự chọn, nên không kết luận là bài sai.')

# 10 -----------------------------------------------------------------------------------------
s=make('PHÁT HIỆN 1: BẬT TRÁNH NHAU MUỘN QUÁ NÊN VÔ NGHIỆM',
       'Đợi dự báo dưới 0.4 m mới bật thì thường đã muộn, UAV không lùi kịp.',
       'Từ đứng yên, một bước UAV chỉ đi được ½·a_max·h² = ½·3·0.2² = 0.06 m. BVC đòi lùi nhiều hơn thế là QP vô nghiệm.\nGiải thích từng bước kèm ví dụ số: docs/experiments/dynamic_tube_dmpc/GUIDE_DYNAMIC.md.',10,EXP_SOURCE)
figure(s,.65,1.6,6.6,3.75,'dyn_5_dmin.png','d_min theo thời gian và số QP vô nghiệm mỗi chu kỳ, kịch bản động.')
steps=['1. Dự báo hai con < 0.4 m → bật BVC.',
       '2. Quỹ đạo cũ của chính nó đã vi phạm BVC.',
       '3. Phải lùi > 0.06 m/bước → vô nghiệm.',
       '4. Phanh → hết nguy cơ → tắt BVC.',
       '5. Lại tiến vào → lại bật: cứ bật rồi tắt.']
for k,t in enumerate(steps):
    s.text(7.55,1.68+k*.6,5.1,.5,t,16,k in (2,4),RED if k in (2,4) else INK)
s.rect(7.5,4.75,5.1,.7,'EDF3F5')
s.text(7.65,4.86,4.85,.5,'Ngược với ý của Hình 2 trong bài.',16,True,TEAL)
finish(s,12,'Đồ thị trên: khoảng cách gần nhất giữa hai UAV theo thời gian, vạch đỏ là 0.4 m. Đồ thị dưới: số QP vô nghiệm mỗi chu kỳ. 3.5 s đầu là răng cưa đều: cứ cách một chu kỳ cả 12 QP vô nghiệm. Nói gọn là mất tính khả thi đệ quy: lúc BVC vừa bật thì quỹ đạo cũ không còn là nghiệm, và BVC từ nhiều hàng xóm có thể không có điểm chung. Nếu bật BVC luôn thì quỹ đạo cũ luôn thỏa, nhưng ở ca động bản đó lại thua vì lý do khác (trang 13). Bật sớm hơn 0.1 m chỉ đỡ chút ít (d_min 0.237).')

# 11 -----------------------------------------------------------------------------------------
s=make('PHÁT HIỆN 2: UAV 6 VÀ 9 KẸT, TUBE TRÔI ĐI BỎ LẠI',
       'Hai con sát nhau quá thì vô nghiệm mãi; tube lại trôi đi, để hai con nằm ngoài tube.',
       'Ra ngoài tube thì bao lồi không chứa UAV nữa, QP lại càng vô nghiệm. Bài không có ràng buộc UAV–vật cản, cũng không có\ncách kéo UAV về lại tube. Chỗ này liên quan hướng C2 của đề tài: giao tube mới cho đàn đang bay.',11,EXP_SOURCE)
figure(s,.6,1.6,7.9,3.6,'dyn_6_stuck.png','UAV 6 và 9 tại t = 14 s và t = 150 s.')
s.rect(8.8,1.65,3.8,3.75,'FFF4DA','E8C766')
s.text(9.0,1.75,3.45,.36,'VÌ SAO KẸT',18,True,RED)
s.text(9.0,2.22,3.5,3.1,'Cách nhau 0.196 m.\nMuốn đủ 0.4 m thì mỗi con phải lùi ≈ 0.10 m ngay bước đầu.\nNhưng chỉ đi được 0.06 m.\n→ 735 chu kỳ vô nghiệm liền.\nPhanh nên đứng im.\nTube trôi: ra ngoài 0.31 / 0.46 m.',15.5)
finish(s,13,'Lần trước mình nói nhầm chỗ kẹt là đáy khúc cong; đúng ra là gần đầu tube, x khoảng 2.9. Phép tính: thiếu 0.4 − 0.196 ≈ 0.2 m, BVC chia đôi nên mỗi con phải lùi khoảng 0.10 m ngay bước đầu. Từ đứng yên một bước chỉ đi được 0.06 m. Không có gì phá được thế kẹt: phanh thì đứng im, mà quỹ đạo phanh gửi đi vẫn làm hàng xóm thấy nguy cơ. Trong lúc đó tube trôi dần nên hai con nằm ngoài tube, và lúc này không còn gì giữ chúng tránh vật cản.')

# 12 -----------------------------------------------------------------------------------------
s=make('PHÁT HIỆN 3: MẤY CHỖ CHƯA KHỚP TRONG BÀI',
       'Bao lồi lòi ra ngoài tube cong, và một số công thức, số liệu trong bài không khớp nhau.',
       'Hình: t = 10 s, cạnh trên của bao lồi đi ra ngoài tube, về phía vật cản.\nSố lần kế hoạch có điểm ra ngoài tube: 5 ở lần chạy chính, tới 635 ở bản đích phụ lệch.',12,EXP_SOURCE)
figure(s,.65,1.6,5.8,3.8,'dyn_4_hull.png','Bao lồi cục bộ tại t = 10 s vượt ra ngoài tube.')
items=[('Bao lồi lòi ra ngoài tube','Bài nói bao lồi nằm trong tube; hình bên thì không.'),
       ('Không có ràng buộc vật cản','Chỉ có tube giữ UAV tránh vật cản.'),
       ('Công thức (25) ngược dấu','Thành kéo hai UAV lại gần nhau.'),
       ('Số liệu lệch nhau','a_max: 3 (Bảng 1) / 2 (§4.1). t_average: 1.46 / 2.95 ms.')]
for k,(h,b) in enumerate(items):
    y=1.62+k*.95
    s.rect(6.8,y,5.8,.83,LIGHT,'E2E6EC');s.rect(6.8,y,.055,.83,GOLD)
    s.text(6.97,y+.07,5.5,.33,h,16,True,RED)
    s.text(6.97,y+.44,5.5,.33,b,14.5)
finish(s,14,'Mấy chỗ này là do phải code nên mới đọc kỹ ra, không phải để bác bỏ bài. Bao lồi: code làm đúng như bài tả, và đo được kế hoạch có điểm ra ngoài tube thật. Dấu (25): với a_ij = Θ^{-2}(p̄_i − p̄_j), dạng in trong bài bắt UAV i nằm về phía UAV j; có test kiểm tra, nhưng chưa có code tác giả để đối chiếu. a_max: trang sau có chạy thử với 2 m/s², ca động vẫn 10/12.')

# 13 -----------------------------------------------------------------------------------------
s=make('ĐỔI MỘT THAM SỐ LÀ KẾT QUẢ ĐỔI HẲN (CA ĐỘNG)',
       'Không có bản nào vừa đủ 12/12, vừa d_min ≥ 0.4 m, vừa không chạm vật cản.',
       'Cột vật cản mà âm nghĩa là UAV đi vào trong vật cản. Mỗi dòng chỉ đổi một thứ so với cấu hình chính.\nThời gian giải ở đây không dùng được (chạy song song 14 tiến trình). Bảng đầy đủ: artifacts/dynamic_tube_dmpc/comparison.md.',13,EXP_SOURCE)
table(s,.85,1.58,[4.7,2.0,1.7,2.0,1.6],.4,[
    ('Đổi gì','Tới đích','d_min (m)','UAV–vật cản (m)','QP vô nghiệm'),
    ('Cấu hình chính','10/12','0.196','0.930','1672'),
    ('Luôn bật BVC','8/12','0.264','−0.566','2674'),
    ('Tắt biến dạng tube','10/12','0.211','−0.649','3240'),
    ('Luôn bật BVC + tắt biến dạng','12/12, 20.8 s','0.400','−0.647','0'),
    ('Bật sớm hơn 0.1 m','10/12','0.237','0.937','1509'),
    ('Đích phụ lệch theo từng UAV','7/12','0.256','−0.337','3034'),
    ('a_max = 2 (theo §4.1)','10/12','0.267','0.953','1640'),
    ('Tầm nhìn 1.0 m','12/12, 57.4 s','0.287','1.146','600'),
    ('Tầm nhìn 2.5 m','10/12','0.274','1.080','1793'),
],14,{(2,3):RED,(3,3):RED,(4,3):RED,(6,3):RED,(4,1):TEAL,(8,1):TEAL},first_bold=True)
finish(s,15,'Ba dòng đáng nói. Luôn bật BVC + tắt biến dạng: đủ 12/12 nhanh nhất, d_min đúng 0.400, nhưng UAV đi xuyên vật cản 0.65 m vì không còn gì đẩy UAV tránh vật cản. Luôn bật BVC mà còn biến dạng: tube trượt đi bỏ UAV lại, 8/12 và có chạm vật cản. Tầm nhìn 1.0 m: đủ 12/12 nhưng chậm, 57.4 s, d_min 0.287. Tóm lại kết quả rất nhạy với mấy tham số bài không cho, nên chưa thể đánh giá phương pháp gốc chỉ từ một bộ tham số.')

# 14 -----------------------------------------------------------------------------------------
s=make('KẾT LUẬN VÀ VIỆC TIẾP THEO',
       'Phần tube né vật cản chạy tốt; chỗ yếu là phần tránh nhau và chuyện QP vô nghiệm.',
       'Tiếp theo: thử thêm cách xếp đàn và kịch bản vật cản khác (E5b); bấm thử replay trên trình duyệt;\nso với hướng A (horizon + lập lại RRT*) và C2 (giao tube cho đàn đang bay) (E6, docs/dynamic_tube/ISSUES.md).',14,EXP_SOURCE)
node(s,.85,1.6,6.5,3.15,'BA ĐIỀU RÚT RA','1. Đợi sắp gần mới bật tránh nhau thì\n    hay vô nghiệm, đàn bị giật bật–tắt.\n2. Chỉ có tube giữ UAV tránh vật cản;\n    tube trôi đi là bỏ UAV lại luôn.\n3. Rất nhạy với tham số bài không cho,\n    nên chưa kết luận về bài gốc được.',size=16)
node(s,7.65,1.6,4.95,3.15,'GIỚI HẠN','Làm 2D, tham số tự chọn.\nMô hình lý tưởng, không nhiễu,\nđo đạc hoàn hảo, đồng bộ.\nMới một kịch bản, một đội hình.\nThời gian đo bằng Python.',color=GRAY,size=16)
s.rect(.85,4.95,11.75,.6,'EDF3F5')
s.text(1.05,5.05,11.4,.45,'Với đề tài: tube an toàn về hình học chưa có nghĩa là cả đàn an toàn.',18,True,TEAL)
finish(s,16,'Chốt khoảng 1 phút. Điều rút ra cho đề tài chính: tube đúng về hình học thì chưa đủ để nói cả đàn an toàn; cần thêm ràng buộc hoặc cơ chế giữ UAV khi tube thay đổi, đúng câu hỏi của hướng C2. Kết quả chỉ đúng trong phạm vi bộ thử này, không gọi là tái hiện y hệt Bảng 2. Nếu thầy hỏi sửa thế nào: có thể thử luôn bật BVC kèm ràng buộc UAV–vật cản, hoặc giới hạn tube không được trôi xa khỏi UAV; cả hai chưa thử.')
