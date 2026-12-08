"""Edit a local PowerPoint copy using standard-library OOXML and Pillow.

Preserves the source package's HUST templates and first title slide. All explanatory
text is editable; displayed math is rasterized at high resolution and repeated
as plain notation in slide notes and the content manifest.
"""
from pathlib import Path
from copy import deepcopy
import zipfile,xml.etree.ElementTree as ET,json,math,re,unicodedata
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/'project3_dynamic_tube_horizon'/'Project-III-Tube-dong-Horizon-bao-cao.pptx'
OUTPUT=ROOT/'Project-III-Dynamic-Tube-DMPC-tim-hieu.pptx'
A='http://schemas.openxmlformats.org/drawingml/2006/main';P='http://schemas.openxmlformats.org/presentationml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';REL='http://schemas.openxmlformats.org/package/2006/relationships'
for prefix,uri in [('a',A),('p',P),('r',R)]:ET.register_namespace(prefix,uri)
def tag(ns,name):return '{'+ns+'}'+name
def sub(parent,ns,local_name,**attrs):return ET.SubElement(parent,tag(ns,local_name),{k:str(v) for k,v in attrs.items()})
def xml(root):return ET.tostring(root,encoding='utf-8',xml_declaration=True)
EMU=914400;SCALE=140;W=13.333333;H=7.5
REG='/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf';BOLD='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf';MATH='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
RED='BC1F32';INK='25364A';GRAY='526175';LIGHT='F3F5F8';GOLD='D99B00'
files={}
with zipfile.ZipFile(SOURCE) as source:files={n:source.read(n) for n in source.namelist()}
background=Image.open(__import__('io').BytesIO(files['ppt/media/image3.png'])).convert('RGB').resize((round(W*SCALE),round(H*SCALE)))

# A small, deterministic math layout engine supporting scripts and fractions.
def math_text(value,size):
    font=ImageFont.truetype(MATH,size);ascent,descent=font.getmetrics();width=max(1,math.ceil(font.getlength(value)))
    im=Image.new('RGBA',(width+4,ascent+descent+6),(255,255,255,0));ImageDraw.Draw(im).text((2,ascent+2),value,font=font,fill='#172B40',anchor='ls')
    return im,ascent+2

def join(parts):
    if not parts:return math_text('',50)
    baseline=max(b for _,b in parts);bottom=max(im.height-b for im,b in parts)
    canvas=Image.new('RGBA',(sum(im.width for im,_ in parts),baseline+bottom),(255,255,255,0));x=0
    for im,b in parts:canvas.alpha_composite(im,(x,baseline-b));x+=im.width
    return canvas,baseline

class MathParser:
    def __init__(self,text,size=58):self.text=text;self.i=0;self.size=size
    def group(self,size):
        if self.i<len(self.text) and self.text[self.i]=='{':
            self.i+=1;result=self.parse(size,True);return result
        char=self.text[self.i];self.i+=1;return math_text(char,size)
    def parse(self,size=None,stop=False):
        size=size or self.size;parts=[]
        while self.i<len(self.text):
            char=self.text[self.i]
            if char=='}' and stop:self.i+=1;break
            if self.text.startswith('\\frac',self.i):
                self.i+=5;n,nb=self.group(round(size*.85));d,db=self.group(round(size*.85))
                width=max(n.width,d.width)+12;im=Image.new('RGBA',(width,n.height+d.height+12),(255,255,255,0));im.alpha_composite(n,((width-n.width)//2,0));ImageDraw.Draw(im).line((2,n.height+4,width-2,n.height+4),fill='#172B40',width=2);im.alpha_composite(d,((width-d.width)//2,n.height+10));base=n.height+10+db-size//3
            elif char=='{':self.i+=1;im,base=self.parse(size,True)
            else:
                self.i+=1
                while self.i<len(self.text) and unicodedata.combining(self.text[self.i]):
                    char+=self.text[self.i];self.i+=1
                im,base=math_text(char,size)
            superscript=None;subscript=None
            while self.i<len(self.text) and self.text[self.i] in '^_':
                symbol=self.text[self.i];self.i+=1;script=self.group(max(18,round(size*.6)))
                if symbol=='^':superscript=script
                else:subscript=script
            if superscript or subscript:
                extra=max((v[0].width for v in (superscript,subscript) if v),default=0)
                top=max(0,(superscript[0].height+round(size*.1)-base*.55) if superscript else 0);top=math.ceil(top)
                height=top+im.height+(round(size*.42) if subscript else 0)
                canvas=Image.new('RGBA',(im.width+extra,height),(255,255,255,0));canvas.alpha_composite(im,(0,top))
                if superscript:canvas.alpha_composite(superscript[0],(im.width,max(0,round(top+base*.55-superscript[0].height))))
                if subscript:canvas.alpha_composite(subscript[0],(im.width,round(top+base-size*.05)))
                im,base=canvas,base+top
            parts.append((im,base))
        return join(parts)

math_files={};manifest=[];previews=[];layout_warnings=[]

class Slide:
    def __init__(self,title,subtitle,footer,source,number):
        self.number=number;self.id=1;self.notes=[];self.maths=[];self.texts=[]
        self.root=ET.Element(tag(P,'sld'),{'showMasterSp':'0'});cs=sub(self.root,P,'cSld');bg=sub(cs,P,'bg');bp=sub(bg,P,'bgPr');fill=sub(bp,A,'blipFill');sub(fill,A,'blip',**{tag(R,'embed'):'rId2'});st=sub(fill,A,'stretch');sub(st,A,'fillRect')
        self.tree=sub(cs,P,'spTree');nv=sub(self.tree,P,'nvGrpSpPr');sub(nv,P,'cNvPr',id=1,name='');sub(nv,P,'cNvGrpSpPr');sub(nv,P,'nvPr');gp=sub(self.tree,P,'grpSpPr');xf=sub(gp,A,'xfrm');sub(xf,A,'off',x=0,y=0);sub(xf,A,'ext',cx=0,cy=0);sub(xf,A,'chOff',x=0,y=0);sub(xf,A,'chExt',cx=0,cy=0)
        co=sub(self.root,P,'clrMapOvr');sub(co,A,'masterClrMapping')
        self.rels=ET.Element(tag(REL,'Relationships'));self.relate('rId1','slideLayout','../slideLayouts/slideLayout12.xml');self.relate('rId2','image','../media/image3.png')
        self.image=background.copy();self.draw=ImageDraw.Draw(self.image)
        self.text(.37,.10,12.55,.48,title,25,True,'FFFFFF')
        self.text(.58,.95,12.15,.55,subtitle,20,True)
        self.rect(.55,5.77,12.22,.84,'F3F5F8')
        self.text(.71,5.86,11.85,.66,footer,12.2,False,GRAY)
        self.text(4.12,6.87,8.4,.22,source,9.4,False,GRAY)
        self.text(12.45,7.11,.45,.22,str(number),11,False,INK)
    def relate(self,id,kind,target):sub(self.rels,REL,'Relationship',Id=id,Type=R+'/'+kind,Target=target)
    def shape(self,name,x,y,w,h):
        self.id+=1;s=sub(self.tree,P,'sp');nv=sub(s,P,'nvSpPr');sub(nv,P,'cNvPr',id=self.id,name=name);sub(nv,P,'cNvSpPr',txBox='1');sub(nv,P,'nvPr');pr=sub(s,P,'spPr');xf=sub(pr,A,'xfrm');sub(xf,A,'off',x=round(x*EMU),y=round(y*EMU));sub(xf,A,'ext',cx=round(w*EMU),cy=round(h*EMU));geo=sub(pr,A,'prstGeom',prst='rect');sub(geo,A,'avLst');return s,pr
    def rect(self,x,y,w,h,color,border=None):
        s,pr=self.shape('Panel',x,y,w,h);f=sub(pr,A,'solidFill');sub(f,A,'srgbClr',val=color);ln=sub(pr,A,'ln',w=10000)
        if border:f=sub(ln,A,'solidFill');sub(f,A,'srgbClr',val=border)
        else:sub(ln,A,'noFill')
        self.draw.rectangle((x*SCALE,y*SCALE,(x+w)*SCALE,(y+h)*SCALE),fill='#'+color,outline='#'+(border or color),width=1)
    def text(self,x,y,w,h,text,size=22,bold=False,color=INK,align='l'):
        text=text.replace('ₜ₊₁','_(t+1)').replace('ₜ₋₁','_(t−1)').replace('ₜ','_t')
        # Pre-wrap to keep Office layout deterministic and match the preview.
        font=ImageFont.truetype(BOLD if bold else REG,round(size*SCALE/72))
        lines=[]
        for paragraph in text.split('\n'):
            line=''
            for word in paragraph.split(' '):
                candidate=(line+' '+word).strip()
                if font.getlength(candidate)>w*SCALE and line:lines.append(line);line=word
                else:line=candidate
            lines.append(line)
        line_h=size*SCALE/72*1.15
        if len(lines)*line_h>h*SCALE+8:layout_warnings.append((self.number,text[:65],len(lines)*line_h/SCALE,h))
        s,pr=self.shape('Text',x,y,w,h);sub(pr,A,'noFill');ln=sub(pr,A,'ln');sub(ln,A,'noFill');body=sub(s,P,'txBody');bp=sub(body,A,'bodyPr',wrap='none',lIns=0,rIns=0,tIns=0,bIns=0);sub(bp,A,'noAutofit');sub(body,A,'lstStyle')
        for j,line in enumerate(lines):
            p=sub(body,A,'p');pp=sub(p,A,'pPr',algn=align);sp=sub(pp,A,'lnSpc');sub(sp,A,'spcPct',val=115000);sub(pp,A,'buNone');r=sub(p,A,'r');rp=sub(r,A,'rPr',lang='vi-VN',sz=round(size*100),b='1' if bold else '0');f=sub(rp,A,'solidFill');sub(f,A,'srgbClr',val=color);sub(rp,A,'latin',typeface='Arial');sub(rp,A,'ea',typeface='Arial');sub(rp,A,'cs',typeface='Arial');sub(r,A,'t').text=line
            xx=x*SCALE
            if align=='ctr':xx+=(w*SCALE-font.getlength(line))/2
            self.draw.text((xx,y*SCALE+j*line_h),line,font=font,fill='#'+color,anchor='lt')
        self.texts.append(text)
    def formula(self,x,y,w,h,expression):
        im,base=MathParser(expression).parse();bounds=im.getbbox();im=im.crop(bounds)
        # White paper backgrounds in formula panels, keeping a clean original style.
        raw=Image.new('RGB',im.size,'white');raw.paste(im,(0,0),im)
        key=f'mpc_math_{self.number}_{len(self.maths)}.png';buffer=__import__('io').BytesIO();raw.save(buffer,format='PNG');math_files['ppt/media/'+key]=buffer.getvalue()
        ratio=min(w/raw.width,h/raw.height);ww=raw.width*ratio;hh=raw.height*ratio;xx=x+(w-ww)/2;yy=y+(h-hh)/2
        self.id+=1;pic=sub(self.tree,P,'pic');nv=sub(pic,P,'nvPicPr');sub(nv,P,'cNvPr',id=self.id,name='Math '+str(len(self.maths)+1),descr=expression);sub(nv,P,'cNvPicPr');sub(nv,P,'nvPr');bf=sub(pic,P,'blipFill');rid=f'rId{len(self.rels)+1}';self.relate(rid,'image','../media/'+key);sub(bf,A,'blip',**{tag(R,'embed'):rid});st=sub(bf,A,'stretch');sub(st,A,'fillRect');pr=sub(pic,P,'spPr');xf=sub(pr,A,'xfrm');sub(xf,A,'off',x=round(xx*EMU),y=round(yy*EMU));sub(xf,A,'ext',cx=round(ww*EMU),cy=round(hh*EMU));geo=sub(pr,A,'prstGeom',prst='rect');sub(geo,A,'avLst')
        self.image.paste(raw.resize((max(1,round(ww*SCALE)),max(1,round(hh*SCALE)))),(round(xx*SCALE),round(yy*SCALE)))
        self.maths.append(expression)
    def card(self,x,y,w,h,heading,body):
        self.rect(x,y,w,h,LIGHT,'E2E6EC');self.rect(x,y,.055,h,RED)
        if h<1.7:
            self.text(x+.2,y+.1,w-.4,.35,heading,20,True,RED)
            self.text(x+.2,y+.55,w-.4,h-.65,body,18)
        else:
            self.text(x+.2,y+.16,w-.4,.5,heading,22,True,RED)
            self.text(x+.2,y+.83,w-.4,h-.96,body,20)
    def save(self,index):
        notes_index=index-2;rid=f'rId{len(self.rels)+1}';self.relate(rid,'notesSlide',f'../notesSlides/notesSlide{notes_index}.xml')
        files[f'ppt/slides/slide{index}.xml']=xml(self.root);files[f'ppt/slides/_rels/slide{index}.xml.rels']=xml(self.rels)
        notes=ET.Element(tag(P,'notes'));cs=sub(notes,P,'cSld');tree=sub(cs,P,'spTree');nv=sub(tree,P,'nvGrpSpPr');sub(nv,P,'cNvPr',id=1,name='');sub(nv,P,'cNvGrpSpPr');sub(nv,P,'nvPr');sub(tree,P,'grpSpPr');s=sub(tree,P,'sp');nv=sub(s,P,'nvSpPr');sub(nv,P,'cNvPr',id=2,name='Notes');sub(nv,P,'cNvSpPr');np=sub(nv,P,'nvPr');sub(np,P,'ph',type='body',idx=1);sub(s,P,'spPr');tb=sub(s,P,'txBody');sub(tb,A,'bodyPr');sub(tb,A,'lstStyle')
        note_text='\n'.join(self.texts+self.maths+self.notes+['Phân biệt nội dung bài gốc, đề xuất mới và kết quả mô phỏng riêng; chưa tuyên bố an toàn toàn hệ thống.','Nguồn: Dai, Liao, Chen. Safe Swarm Navigation in Constrained Environments: A Dynamic Tube-Based Distributed MPC Approach. Drones 2026, 10(3), 177. DOI 10.3390/drones10030177. PDF: /home/tts/Downloads/drones-10-00177-v2.pdf. Báo cáo tìm hiểu phương pháp; sinh viên chưa tái hiện thí nghiệm.'])
        for line in note_text.split('\n'):p=sub(tb,A,'p');r=sub(p,A,'r');sub(r,A,'t').text=line
        co=sub(notes,P,'clrMapOvr');sub(co,A,'masterClrMapping');files[f'ppt/notesSlides/notesSlide{notes_index}.xml']=xml(notes)
        rel=ET.Element(tag(REL,'Relationships'));sub(rel,REL,'Relationship',Id='rId1',Type=R+'/notesMaster',Target='../notesMasters/notesMaster1.xml');sub(rel,REL,'Relationship',Id='rId2',Type=R+'/slide',Target=f'../slides/slide{index}.xml');files[f'ppt/notesSlides/_rels/notesSlide{notes_index}.xml.rels']=xml(rel)
        previews.append(self.image);(ROOT/'preview').mkdir(exist_ok=True);self.image.save(ROOT/'preview'/f'slide_{index:02}.png')
        manifest.append(dict(slide=index,title=self.texts[0],texts=self.texts,equations=self.maths,notes=self.notes))



exec(compile((ROOT/'deck_content.py').read_text(), str(ROOT/'deck_content.py'), 'exec'))

# Preserve the source's branded opener and identity, update only cover topic.
cover=ET.fromstring(files['ppt/slides/slide2.xml'])
for shape in cover.iter(tag(P,'sp')):
 body=shape.find(tag(P,'txBody'))
 if body is None:continue
 text=''.join(t.text or '' for t in body.iter(tag(A,'t')))
 if 'Tube động để' in text:
  shape.remove(body);body=sub(shape,P,'txBody');bp=sub(body,A,'bodyPr',wrap='none',lIns=0,rIns=0,tIns=0,bIns=0);sub(bp,A,'noAutofit');sub(body,A,'lstStyle')
  for line in ['Safe Swarm Navigation in Constrained Environments:','A Dynamic Tube-Based Distributed MPC Approach','Dai, Liao, Chen • Drones 2026 • Báo cáo tìm hiểu phương pháp']:
   p=sub(body,A,'p');pp=sub(p,A,'pPr');sp=sub(pp,A,'lnSpc');sub(sp,A,'spcPct',val=110000);r=sub(p,A,'r');rp=sub(r,A,'rPr',sz=2000,lang='vi-VN');f=sub(rp,A,'solidFill');sub(f,A,'srgbClr',val=INK);sub(rp,A,'latin',typeface='Arial');sub(r,A,'t').text=line
files['ppt/slides/slide2.xml']=xml(cover)
files.update(math_files)
# Clean old edit history, retain all branded templates and package relationships.
for name in list(files):
 if name.startswith('ppt/changesInfos/'):del files[name]
rels=ET.fromstring(files['ppt/_rels/presentation.xml.rels'])
for e in list(rels):
 if e.attrib.get('Type','').endswith('/changesInfo'):rels.remove(e)
files['ppt/_rels/presentation.xml.rels']=xml(rels)
ct=ET.fromstring(files['[Content_Types].xml'])
for e in list(ct):
 if 'changesInfo' in e.attrib.get('PartName',''):ct.remove(e)
if not any(e.attrib.get('Extension')=='png' for e in ct):sub(ct,'http://schemas.openxmlformats.org/package/2006/content-types','Default',Extension='png',ContentType='image/png')
files['[Content_Types].xml']=xml(ct)
# OPC readers expect default namespaces for package metadata.
ET.register_namespace('',REL)
for part in list(files):
 if part.endswith('.rels'):files[part]=xml(ET.fromstring(files[part]))
ET.register_namespace('','http://schemas.openxmlformats.org/package/2006/content-types')
files['[Content_Types].xml']=xml(ET.fromstring(files['[Content_Types].xml']))
with zipfile.ZipFile(OUTPUT,'w',zipfile.ZIP_DEFLATED) as z:
 for name,data in files.items():z.writestr(name,data)
(ROOT/'content.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(ROOT/'speaker_notes.md').write_text(
    '# Ghi chú thuyết trình — Dynamic Tube-Based DMPC\n\n'
    'Thời lượng gợi ý: 12–15 phút. Hai trang đầu giữ nhận diện HUST và bìa. '
    'Các mục dưới theo số nội dung 1–12 (trang PowerPoint 3–14). '
    'Đây là báo cáo đọc phương pháp, chưa tái hiện thí nghiệm.\n\n'
    + '\n\n'.join('## '+str(item['slide']-2)+'. '+item['title']+'\n\n'
                  +'\n\n'.join(item['notes']) for item in manifest)+'\n')
(ROOT/'layout-check.json').write_text(json.dumps(dict(slides=14,warnings=layout_warnings),ensure_ascii=False,indent=2))
print(OUTPUT);print('Layout warnings:',layout_warnings)
