"""Build the research manuscript from Markdown and saved experiment reports.

Run from the repository root with reportlab and pymupdf available.
The optional tmp/paper-deps directory is used for isolated document dependencies.
"""
from pathlib import Path
import sys, re, json, html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tmp/paper-deps'))
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether, Preformatted, PageBreak)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from research_figures import adaptation_chart, cached_chart, research_flow

OUT = ROOT / 'output/pdf/understand_kamba_research.pdf'
QA = ROOT / 'tmp/pdfs/kamba-research'
OUT.parent.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)
FONTS = Path('C:/Windows/Fonts')
for name, file in [('Research','times.ttf'),('ResearchBold','timesbd.ttf'),
                   ('ResearchItalic','timesi.ttf'),('ResearchBoldItalic','timesbi.ttf'),
                   ('Mono','consola.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS/file)))
pdfmetrics.registerFontFamily('Research', normal='Research', bold='ResearchBold',
                            italic='ResearchItalic', boldItalic='ResearchBoldItalic')

W = A4[0] - 112
styles = {
 'body': ParagraphStyle('body',fontName='Research',fontSize=10.8,leading=14.2,
     alignment=TA_JUSTIFY,spaceAfter=6.5,splitLongWords=True),
 'title': ParagraphStyle('title',fontName='ResearchBold',fontSize=22,leading=27,
     alignment=TA_CENTER,spaceAfter=9),
 'subtitle': ParagraphStyle('subtitle',fontName='Research',fontSize=15,leading=19,
     alignment=TA_CENTER,spaceAfter=20),
 'meta': ParagraphStyle('meta',fontName='Research',fontSize=11,leading=15,
     alignment=TA_CENTER,spaceAfter=10),
 'abstract': ParagraphStyle('abstract',fontName='ResearchBold',fontSize=11,leading=14,
     alignment=TA_CENTER,spaceBefore=8,spaceAfter=8,keepWithNext=True),
 'h2': ParagraphStyle('h2',fontName='ResearchBold',fontSize=14,leading=18,
     spaceBefore=15,spaceAfter=8,keepWithNext=True),
 'h3': ParagraphStyle('h3',fontName='ResearchBold',fontSize=11.7,leading=15,
     spaceBefore=9,spaceAfter=5,keepWithNext=True),
 'caption': ParagraphStyle('caption',fontName='Research',fontSize=9.1,leading=12,
     spaceAfter=10),
 'cell': ParagraphStyle('cell',fontName='Research',fontSize=9.1,leading=11.6,
     splitLongWords=True),
 'cellhead': ParagraphStyle('cellhead',fontName='ResearchBold',fontSize=9.1,leading=11.6),
 'ref': ParagraphStyle('ref',fontName='Research',fontSize=10,leading=13.5,
     spaceAfter=8,leftIndent=18,firstLineIndent=-18,allowWidows=0,allowOrphans=0),
 'code': ParagraphStyle('code',fontName='Mono',fontSize=8,leading=11),
}

def inline(s):
    s=html.escape(s)
    s=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<link href="\2" color="#153c68">\1</link>',s)
    s=re.sub(r'`([^`]+)`',r'<font name="Mono" size="8.5">\1</font>',s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'\*([^*]+)\*',r'<i>\1</i>',s)
    return s

def P(s, sty='body'):
    return Paragraph(inline(s),styles[sty])

def make_table(rows, widths=None):
    n=len(rows[0])
    if widths is None:
        lengths=[max(min(len(str(r[i])),70) for r in rows) for i in range(n)]
        weights=[max(16,x)**0.8 for x in lengths]
        widths=[W*x/sum(weights) for x in weights]
    else: widths=[W*x/sum(widths) for x in widths]
    data=[[P(str(v),'cellhead' if i==0 else 'cell') for v in row] for i,row in enumerate(rows)]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LINEABOVE',(0,0),(-1,0),0.8,colors.black),
        ('LINEBELOW',(0,0),(-1,0),0.5,colors.black),
        ('LINEBELOW',(0,-1),(-1,-1),0.6,colors.black),
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#f1f2f3')),
        ('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
    ]))
    return t

def read(name):return json.loads((ROOT/'eval/results'/name).read_text(encoding='utf-8'))
mt=read('mt_flores_devtest.json'); ft=read('finetune_nllb_1.3B.json')
asr=read('asr_fleurs_test.json');tts=read('tts_asr_roundtrip.json')
def valci(d,key,scale=1):
    a,b=d[key+'_ci95']
    return f'{d[key]*scale:.2f} [{a*scale:.2f}, {b*scale:.2f}]'

tables={}
rows=[['NLLB model','Direction','chrF++ [95% CI]','BLEU']]
for dr,label in [('kam_to_en','Kikamba to English'),('en_to_kam','English to Kikamba')]:
    for model,d in mt['directions'][dr]['tiers']['T0'].items():
        rows.append([model.replace('nllb-',''),label,valci(d,'chrf++'),f"{d['bleu']:.2f}"])
tables['MT_TABLE']=make_table(rows,[0.17,0.30,0.37,0.16])
rows=[['NLLB model','T0 raw chrF++','T1 folded chrF++ [95% CI]','Change']]
for model,d in mt['directions']['en_to_kam']['tiers']['T0'].items():
    f=mt['directions']['en_to_kam']['tiers']['T1'][model]
    rows.append([model.replace('nllb-',''),f"{d['chrf++']:.2f}",valci(f,'chrf++'),f"+{f['chrf++']-d['chrf++']:.2f}"])
tables['ORTHOGRAPHY_TABLE']=make_table(rows,[0.18,0.22,0.43,0.17])
rows=[['Test set','Direction','Base 1.3B','Adapted 1.3B','Change']]
for key,b in ft['base'].items():
    ds,dr=key.split('/');f=ft['finetuned'][key]
    rows.append(['Stories (91)' if ds=='stories' else 'FLORES (1,012)',
                 'Kikamba to English' if dr=='kam_to_en' else 'English to Kikamba',f'{b:.2f}',f'{f:.2f}',f'+{f-b:.2f}'])
tables['FINETUNE_TABLE']=make_table(rows,[0.23,0.28,0.16,0.18,0.15])
rows=[['Recogniser','Tier','CER % [95% CI]','WER % [95% CI]']]
for model,d in asr['systems'].items():
    for tier,s in d.items():rows.append(['Farmerline' if model=='farmerline' else 'MMS Kamba',tier,valci(s,'cer',100),valci(s,'wer',100)])
tables['ASR_TABLE']=make_table(rows,[0.22,0.10,0.34,0.34])
rows=[['Voice condition','K1 CER % [95% CI]','K1 WER %','K0 CER %']]
labels={'real':'Real FLEURS recordings','omnivoice-female':'OmniVoice female reference','omnivoice-male':'OmniVoice male reference','mms-swh':'MMS Swahili','mms-kik':'MMS Kikuyu'}
for model,s in tts['voices'].items():
    rows.append([labels[model],valci(s,'cer_k1',100),f"{s['wer_k1']*100:.2f}",f"{s['cer_k0']*100:.2f}"])
tables['TTS_TABLE']=make_table(rows,[0.34,0.34,0.16,0.16])

cached=json.loads((ROOT/'eval/research/cached_int8_evaluation.json').read_text(encoding='utf-8'))
rows=[['Domain / direction','n','Raw chrF++ [95% CI]','Folded chrF++ [95% CI]']]
for domain, domain_label in [('flores100','FLORES first 100'),('stories','Stories')]:
    for direction, direction_label in [('kam_to_en','Kikamba to English'),('en_to_kam','English to Kikamba')]:
        raw=cached['results'][f'{domain}/{direction}/T0/all']
        def interval(s):return f"{s['chrf++']:.2f} [{s['ci95'][0]:.2f}, {s['ci95'][1]:.2f}]"
        folded=interval(cached['results'][f'{domain}/{direction}/T1/all']) if direction=='en_to_kam' else 'Not applied'
        rows.append([f'{domain_label}: {direction_label}',str(raw['n']),interval(raw),folded])
tables['CACHED_TABLE']=make_table(rows,[.35,.07,.29,.29])
figures={'ADAPTATION_CHART':adaptation_chart(W,ft),'CACHED_CHART':cached_chart(W,cached),'RESEARCH_FLOW':research_flow(W)}
from reportlab.graphics import renderSVG
figure_dir=ROOT/'output/figures'
figure_dir.mkdir(parents=True,exist_ok=True)
for key, drawing in figures.items():
    renderSVG.drawToFile(drawing,str(figure_dir/(key.lower()+'.svg')))

def architecture():
    d=Drawing(W,184)
    def box(x,y,w,h,title,sub):
        d.add(Rect(x,y,w,h,fillColor=colors.HexColor('#f5f6f7'),strokeColor=colors.HexColor('#454545'),strokeWidth=.6))
        d.add(String(x+w/2,y+h-17,title,fontName='ResearchBold',fontSize=10,textAnchor='middle'))
        d.add(String(x+w/2,y+12,sub,fontName='Research',fontSize=9,textAnchor='middle'))
    box(0,134,W,44,'Browser interface','Text, audio, playback and contribution forms')
    box(0,73,W,44,'FastAPI service in a Gradio Space','Request handling, model identity and CPU fallback paths')
    widths=(W-20)/3
    for i,(a,b) in enumerate([('Translation','NLLB and LoRA adaptation'),('Recognition','Kamba CTC recogniser'),('Synthesis','OmniVoice or MMS voice')]):
        box(i*(widths+10),6,widths,47,a,b)
    for x,y1,y2 in [(W/2,134,117),(W/2,73,61)]:
        d.add(Line(x,y1,x,y2,strokeWidth=.8))
    d.add(Line(widths/2,61,W-widths/2,61,strokeWidth=.8))
    for i in range(3):
        x=i*(widths+10)+widths/2
        d.add(Line(x,61,x,53,strokeWidth=.8))
    return d

class ResearchDoc(SimpleDocTemplate):
    def afterFlowable(self,f):
        if isinstance(f,Paragraph) and f.style.name in ['h2','h3']:
            text=f.getPlainText();key=f'section-{self.page}-{abs(hash(text))}'
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text,key,level=0 if f.style.name=='h2' else 1,closed=False)

def footer(c,doc):
    c.setFont('Research',9)
    c.drawCentredString(A4[0]/2,27,str(doc.page))

lines=(ROOT/'paper/understand_kamba_research.md').read_text(encoding='utf-8').splitlines()
story=[];i=0;in_refs=False;title_done=False
while i<len(lines):
    line=lines[i].strip()
    if not line:i+=1;continue
    if line.startswith('# '):story.extend([Spacer(1,12),P(line[2:],'title')]);i+=1;continue
    if line.startswith('## ') and not title_done:
        story.append(P(line[3:],'subtitle'));title_done=True;i+=1;continue
    if line=='Lawrence Maluki' or line.startswith('Preprint | '):
        story.append(P(line,'meta'));i+=1;continue
    if line.startswith('## '):
        text=line[3:];in_refs=text=='References'
        story.append(P(text,'h2'));i+=1;continue
    if line.startswith('### '):
        story.append(P(line[4:],'abstract' if line[4:]=='Abstract' else 'h3'));i+=1;continue
    if line.startswith('```'):
        block=[];i+=1
        while i<len(lines) and not lines[i].startswith('```'):block.append(lines[i]);i+=1
        i+=1
        story.append(KeepTogether([Spacer(1,3),Preformatted('\n'.join(block),styles['code']),Spacer(1,9)]));continue
    if line.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            row=[x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?',x) for x in row):rows.append(row)
            i+=1
        flow=make_table(rows)
    elif line.startswith('{{'):
        key=line[2:-2]
        if key=='ARCHITECTURE':flow=architecture()
        elif key in figures:flow=figures[key]
        elif key=='EQUATION':
            flow=P('CER = 100 × (total character substitutions + deletions + insertions) / total reference characters. WER uses word-level edits and reference words.','caption')
        else:flow=tables[key]
        i+=1
    else:
        para=[line];i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#|\||```|\{\{)',lines[i]):para.append(lines[i].strip());i+=1
        text=' '.join(para)
        story.append(P(text,'caption' if re.match(r'^(Table|Figure) [A-Z]?\d+\.',text) else 'ref' if in_refs else 'body'))
        continue
    # Attach captions to figures and tables, avoiding stranded caption paragraphs.
    j=i
    while j<len(lines) and not lines[j].strip():j+=1
    if j<len(lines) and re.match(r'^(Table|Figure) [A-Z]?\d+\.',lines[j]):
        story.append(KeepTogether([Spacer(1,4),flow,Spacer(1,5),P(lines[j],'caption')]))
        i=j+1
    else:story.extend([Spacer(1,4),flow,Spacer(1,8)])

# Headings immediately before an unbreakable table belong inside its group.
# Otherwise an initial spacer can satisfy keepWithNext and strand the heading.
grouped=[]
for flow in story:
    if isinstance(flow,KeepTogether):
        preceding=[]
        while grouped and isinstance(grouped[-1],Paragraph) and grouped[-1].style.name in ('h2','h3'):
            preceding.insert(0,grouped.pop())
        if preceding:flow=KeepTogether(preceding+flow._content)
    grouped.append(flow)

doc=ResearchDoc(str(OUT),pagesize=A4,leftMargin=56,rightMargin=56,topMargin=45,
    bottomMargin=45,title='Understand Kamba - Building Evaluating and Improving Machine Translation for Kikamba',
    author='Lawrence Maluki',subject='Machine translation research for an underrepresented Kenyan language')
doc.build(grouped,onFirstPage=footer,onLaterPages=footer)

import pymupdf
pdf=pymupdf.open(OUT)
all_text=[]
for n,p in enumerate(pdf):
    all_text.append(p.get_text())
    p.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4)).save(QA/f'page-{n+1:02d}.png')
(QA/'extracted.txt').write_text('\n'.join(all_text),encoding='utf-8')
assert '{{' not in '\n'.join(all_text)
print(f'Wrote {OUT} ({len(pdf)} pages)')
print(f'Page renders: {QA}')
