"""The one-page list of what the package holds -> OUTPUT/0 Contents.pdf"""
import os, fitz
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT")
R = [("1 QGIS", "One project, <b>Ibri sewer project.qgz</b>. Open it and choose one of the 17 ready views with the eye button above the layer list.<br/>Study area, settlements (original and modified boundaries), land use plots with population and wastewater flow, electricity meters, roads, streams and catchments, flood hazard (10 to 500 years), terrain, existing networks, treatment plants and treated effluent, identified projects, and the sewer network of SC1 to SC4 for 2051, 2056 and 2061."),
     ("2 Reports", "Concept Design Report and Technical Note on self-cleansing at 1 Pa, Word and PDF."), ("3 Presentations", "Concept Design Workshop, Concept Design Milestone, Self-cleansing at 1 Pa (SC1)."),
     ("4 SewerGEMS model", "One model with the 12 designs, SC1 to SC4 for 2051, 2056 and 2061, each with its 2031 flow. Keep all files of this folder together."),
     ("5 KMZ", "Sewer network of SC1 to SC4, design year 2056, for Google Earth."), ("6 DWG", "Sewer network of SC1 to SC4, design year 2056, with flow arrows. UTM zone 40N, metres."),
     ("7 Excel", "BOQ and capital cost; financial comparison; tractive force and minimum slope (171 L/person/day, 4.8 persons per proposed plot); population and flow for every year, per settlement and per plot; the SewerGEMS pipe and manhole tables of the 12 designs."),
     ("8 Maps", "Report maps, report figures and charts, and additional maps (A3)."), ("9 Standards", "Nama (guidelines, specifications, standard drawings, GIS requirements) and Haya (design manuals, specifications, standard details)."),
     ("10 Technical references", "Self-cleansing (Mara, Sleigh and Tayler 2001) and NCSI population statistics.")]
S = "SC1: treatment at STP-1. &nbsp; SC2: treatment at STP-2. &nbsp; SC3: treatment at STP-1 and STP-3. &nbsp; SC4: treatment at STP-2 and STP-3."
H = f"<h1>Ibri sewer project: contents</h1><p class='s'>Consultancy Services for Design and Supervision for STP, Sewer and TE Networks in Ibri</p>" + "".join(f"<h2>{a}</h2><p>{b}</p>" for a, b in R) + f"<h2>Scenarios</h2><p>{S}</p><h2>Network values</h2><p>The sewer network in QGIS, KMZ, DWG and the design tables holds the values of the SewerGEMS model.</p>"
C = "* {font-family: sans-serif; color: #1b1b1b} h1 {font-size: 17px; margin: 0 0 2px 0} .s {color: #555; font-size: 9px; margin: 0 0 8px 0} h2 {font-size: 11px; margin: 8px 0 1px 0; color: #1a5f9a} p {font-size: 10px; line-height: 1.35; margin: 0}"
st = fitz.Story(html=H, user_css=C); f = os.path.join(OUT, "0 Contents.pdf"); w = fitz.DocumentWriter(f); more, n = 1, 0; box = fitz.paper_rect("a4")
while more: d = w.begin_page(box); more, _ = st.place(box + (56, 50, -56, -50)); st.draw(d); w.end_page(); n += 1
w.close(); print(f, n, "page")
