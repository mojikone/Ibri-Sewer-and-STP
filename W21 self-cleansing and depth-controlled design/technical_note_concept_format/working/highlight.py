import pymupdf as m,sys
from pathlib import Path
d=Path('Mara_2001')
a=m.open(d/'PC_based_Simplified_Sewer_Design_2001.pdf')
b=m.open(sys.argv[1])
pages=[a[23],a[28],a[29],b[28]]
names=['Mara_2001_p12','Mara_2001_p17','Mara_2001_p18','Nama_PAM-GUD-203_p29']
boxes=[[(72,307,526,320),(72,321,526,334),(72,335,526,348),(72,349,526,362),(72,363,169,375)],[(180,126,349,144),(480,129,524,143),(72,412,331,425),(241,468,371,481),(241,482,371,495)],[(108,114,526,127),(108,128,452,141),(108,155,340,169)],[(160,384,435,400)]]
for i,p in enumerate(pages):
 for rect in boxes[i]:
  ann=p.add_highlight_annot(m.Rect(rect));ann.set_colors(stroke=(1,.65,.48));ann.update()
 p.get_pixmap(dpi=300).save(str(d/(names[i]+'_Highlighted.png')))
 p.get_pixmap(clip=m.Rect(50,[280,109,90,330][i],550,[405,515,200,440][i]),dpi=91).save(f'working/hl{i}.png')

