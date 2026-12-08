"""Verify the generated OOXML package, PDF and figure provenance."""
from pathlib import Path
import hashlib,json,posixpath,re,subprocess,zipfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
deck=ROOT/'Project-III-Dynamic-Tube-DMPC-tim-hieu.pptx'
pdf=deck.with_suffix('.pdf')
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/presentationml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
errors=[]
with zipfile.ZipFile(deck) as z:
    names=set(z.namelist())
    bad=z.testzip()
    if bad:errors.append('Bad ZIP member: '+bad)
    for name in names:
        if not name.endswith(('.xml','.rels')):continue
        tree=ET.fromstring(z.read(name))
        if not name.endswith('.rels'):continue
        base=posixpath.dirname(posixpath.dirname(name))
        for rel in tree:
            if rel.get('TargetMode')=='External':continue
            target=rel.get('Target','').split('#')[0]
            if not target:continue
            normalized=posixpath.normpath(posixpath.join(base,target)).lstrip('/')
            if normalized not in names:errors.append(f'Broken relationship: {name} -> {target}')
    pres=ET.fromstring(z.read('ppt/presentation.xml'))
    slide_ids=list(pres.find(f'{{{P}}}sldIdLst'))
    if len(slide_ids)!=14:errors.append('Slide count != 14')
    visible=[]
    for n in range(1,15):
        tree=ET.fromstring(z.read(f'ppt/slides/slide{n}.xml'))
        visible.extend(e.text or '' for e in tree.iter(f'{{{A}}}t'))
    text='\n'.join(visible)
    for old in ['Enhanced RRT','540 lượt','612 lượt','TUẦN SAU','Yuan et al.']:
        if old in text:errors.append('Old content visible: '+old)
    for n in range(1,13):
        note=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{n}.xml'))
        if not list(note.iter(f'{{{A}}}t')):errors.append(f'Missing note {n}')
    figures=[name for name in names if name.startswith('ppt/media/paper_')]
    if len(figures)!=4:errors.append('Expected four figure assets (including panel crop)')

info=subprocess.check_output(['pdfinfo',str(pdf)],text=True)
pages=int(re.search(r'Pages:\s+(\d+)',info).group(1))
if pages!=14:errors.append('PDF page count != 14')
if pdf.stat().st_mtime < deck.stat().st_mtime:
    errors.append('PDF predates the PowerPoint; export again')
layout=json.loads((ROOT/'layout-check.json').read_text())
if layout['warnings']:errors.append('Builder layout warnings')
provenance=json.loads((ROOT/'assets/provenance.json').read_text())
source=Path(provenance['source'])
if source.exists() and hashlib.sha256(source.read_bytes()).hexdigest()!=provenance['sha256']:
    errors.append('Source PDF hash mismatch')
content=json.loads((ROOT/'content.json').read_text())
if len(content)!=12:errors.append('Content manifest count != 12')
report=dict(pptx=str(deck.name),pdf=str(pdf.name),slides=14,content_slides=12,
            pdf_pages=pages,notes_slides=12,paper_figure_assets=figures,
            template='../project3_dynamic_tube_horizon/Project-III-Tube-dong-Horizon-bao-cao.pptx',
            template_sha256=hashlib.sha256((ROOT.parent/'project3_dynamic_tube_horizon'/
                'Project-III-Tube-dong-Horizon-bao-cao.pptx').read_bytes()).hexdigest(),
            pptx_sha256=hashlib.sha256(deck.read_bytes()).hexdigest(),
            pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
            errors=errors,status='passed' if not errors else 'failed',
            render_engine='LibreOffice',microsoft_powerpoint_checked=False)
(ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
if errors:raise SystemExit(1)
