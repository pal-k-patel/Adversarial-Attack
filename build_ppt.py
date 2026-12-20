"""
Zero-Dependency Beamer-Styled PowerPoint (.pptx) Builder
Uses ONLY Python's built-in standard library (zipfile, struct, os, xml.sax.saxutils)
so it never triggers Windows Application Control / DLL blocking errors!

Usage:
    E:\python\python.exe build_ppt.py
"""

import os
import struct
import zipfile
from xml.sax.saxutils import escape

# ==============================================================================
# THEME COLORS (Matching malware_beamer.pdf)
# ==============================================================================
WHITE = "FFFFFF"
BLACK = "1E1E1E"
GRAY_TEXT = "5A5A5A"
DIVIDER_GRAY = "EBEBEB"
CRIMSON = "B31B1B"        # Beamer title red
NAVY = "0F1973"           # Beamer block/bullet navy
NAVY_DARK = "0A125A"
LIGHT_BLUE_BG = "EEF0FA"
LIGHT_RED_BG = "FDEDED"
LIGHT_GREEN_BG = "EBF8EE"
GREEN_TEXT = "14732D"
ORANGE_BG = "FFF4E5"
ORANGE_BORDER = "BE640A"
YELLOW_BG = "FFFCDE"
YELLOW_BORDER = "A08200"
BORDER_GRAY = "D2D6E1"
ROW_ALT = "F6F8FD"

EMU_PER_INCH = 914400
SLIDE_W = int(round(13.333333 * EMU_PER_INCH))   # 12192000 (16:9)
SLIDE_H = int(round(7.5 * EMU_PER_INCH))         # 6858000

ROLL_TEXT = "Roll No: 23BIT066, 23BIT082"
AUTHORS = [
    ("23BIT066", "Pal Patel"),
    ("23BIT082", "Prasham Patel"),
]
TOTAL_SLIDES = 18


def emu(inches):
    return int(round(inches * EMU_PER_INCH))


def xml_text(text):
    return escape(str(text))


def get_png_size(path):
    with open(path, "rb") as f:
        header = f.read(24)
    if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", header[16:24])
        return w, h
    return 1600, 900


def make_run(text, size_pt=16, bold=False, color=BLACK, font="Calibri"):
    b_attr = ' b="1"' if bold else ""
    return (
        f'<a:r>'
        f'<a:rPr lang="en-US" sz="{int(round(size_pt * 100))}"{b_attr} dirty="0">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="{font}"/>'
        f'</a:rPr>'
        f'<a:t>{xml_text(text)}</a:t>'
        f'</a:r>'
    )


def make_paragraph(runs_xml, align="l", space_after_pt=4, space_before_pt=0):
    spc_bef = f'<a:spcBef><a:spcPts val="{int(round(space_before_pt * 100))}"/></a:spcBef>' if space_before_pt > 0 else ""
    spc_aft = f'<a:spcAft><a:spcPts val="{int(round(space_after_pt * 100))}"/></a:spcAft>' if space_after_pt > 0 else ""
    return (
        f'<a:p>'
        f'<a:pPr algn="{align}">{spc_bef}{spc_aft}<a:buNone/></a:pPr>'
        f'{"".join(runs_xml)}'
        f'</a:p>'
    )


class SlideBuilder:
    def __init__(self):
        self.shapes = []
        self.next_id = 2
        self.rels = []   # list of (rId, rel_type, target)
        self.next_rid = 2  # rId1 is reserved for slideLayout1

    def _alloc_id(self):
        sid = self.next_id
        self.next_id += 1
        return sid

    def add_textbox(self, left, top, width, height, paragraphs_xml, anchor="t", margin_lr=0.05, margin_tb=0.03):
        sid = self._alloc_id()
        x, y, cx, cy = emu(left), emu(top), emu(width), emu(height)
        mlr, mtb = emu(margin_lr), emu(margin_tb)
        self.shapes.append(
            f'<p:sp>'
            f'<p:nvSpPr><p:cNvPr id="{sid}" name="TextBox {sid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>'
            f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:noFill/>'
            f'</p:spPr>'
            f'<p:txBody>'
            f'<a:bodyPr wrap="square" lIns="{mlr}" rIns="{mlr}" tIns="{mtb}" bIns="{mtb}" anchor="{anchor}"/>'
            f'<a:lstStyle/>'
            f'{"".join(paragraphs_xml)}'
            f'</p:txBody>'
            f'</p:sp>'
        )

    def add_shape(self, prst, left, top, width, height, fill_color=None, border_color=None, border_pt=1.0,
                  paragraphs_xml=None, anchor="ctr", adj=None, margin_lr=0.12, margin_tb=0.06):
        sid = self._alloc_id()
        x, y, cx, cy = emu(left), emu(top), emu(width), emu(height)
        av_lst = f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>' if adj is not None else '<a:avLst/>'
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill_color}"/></a:solidFill>' if fill_color else '<a:noFill/>'
        if border_color:
            ln_xml = f'<a:ln w="{int(round(border_pt * 12700))}"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'

        if paragraphs_xml:
            mlr, mtb = emu(margin_lr), emu(margin_tb)
            tx_xml = (
                f'<p:txBody>'
                f'<a:bodyPr wrap="square" lIns="{mlr}" rIns="{mlr}" tIns="{mtb}" bIns="{mtb}" anchor="{anchor}"/>'
                f'<a:lstStyle/>'
                f'{"".join(paragraphs_xml)}'
                f'</p:txBody>'
            )
        else:
            tx_xml = (
                f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/>'
                f'<a:p><a:pPr algn="ctr"/><a:endParaRPr lang="en-US"/></a:p></p:txBody>'
            )

        self.shapes.append(
            f'<p:sp>'
            f'<p:nvSpPr><p:cNvPr id="{sid}" name="Shape {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>'
            f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}">{av_lst}</a:prstGeom>'
            f'{fill_xml}{ln_xml}'
            f'</p:spPr>'
            f'{tx_xml}'
            f'</p:sp>'
        )

    def add_header_footer(self, title_text, slide_num, total_slides=TOTAL_SLIDES):
        self.add_textbox(
            0.6, 0.30, 12.1, 0.65,
            [make_paragraph([make_run(title_text, size_pt=27, bold=False, color=CRIMSON)], space_after_pt=0)],
            margin_lr=0, margin_tb=0
        )
        self.add_shape("rect", 0.6, 0.94, 12.1, 0.015, fill_color=DIVIDER_GRAY, border_color=None)
        self.add_textbox(
            0.6, 7.05, 6.0, 0.30,
            [make_paragraph([make_run(ROLL_TEXT, size_pt=12, color=BLACK)], space_after_pt=0)],
            margin_lr=0, margin_tb=0
        )
        self.add_textbox(
            11.4, 7.05, 1.33, 0.30,
            [make_paragraph([make_run(f"{slide_num} / {total_slides}", size_pt=12, color=BLACK)], align="r", space_after_pt=0)],
            margin_lr=0, margin_tb=0
        )

    def add_beamer_block(self, left, top, width, height, header_text, body_lines,
                         header_bg=NAVY, body_bg=LIGHT_BLUE_BG, body_size=14.5, space_after_pt=5):
        hdr_h = 0.44
        body_paras = []
        for item in body_lines:
            if isinstance(item, tuple):
                b_txt, r_txt = item
                runs = [
                    make_run(b_txt, size_pt=body_size, bold=True, color=BLACK),
                    make_run(r_txt, size_pt=body_size, bold=False, color=BLACK),
                ]
            else:
                runs = [make_run(item, size_pt=body_size, bold=False, color=BLACK)]
            body_paras.append(make_paragraph(runs, space_after_pt=space_after_pt))

        self.add_shape(
            "rect", left, top + hdr_h - 0.04, width, height - hdr_h + 0.04,
            fill_color=body_bg, border_color=BORDER_GRAY, border_pt=0.75,
            paragraphs_xml=body_paras, anchor="t", margin_lr=0.18, margin_tb=0.12
        )
        hdr_paras = [make_paragraph([make_run(header_text, size_pt=15.5, bold=True, color=WHITE)], space_after_pt=0)]
        self.add_shape(
            "roundRect", left, top, width, hdr_h,
            fill_color=header_bg, border_color=None,
            paragraphs_xml=hdr_paras, anchor="ctr", adj=8000, margin_lr=0.18, margin_tb=0.02
        )

    def add_bullet_list(self, left, top, width, height, items, font_size=15.5, space_after=10, numbered=False):
        paras = []
        for idx, item in enumerate(items):
            bullet_str = f"{idx + 1}.  " if numbered else "•  "
            runs = [make_run(bullet_str, size_pt=font_size, bold=True, color=NAVY)]
            if isinstance(item, tuple):
                runs.append(make_run(item[0], size_pt=font_size, bold=True, color=BLACK))
                runs.append(make_run(item[1], size_pt=font_size, bold=False, color=BLACK))
            else:
                runs.append(make_run(item, size_pt=font_size, bold=False, color=BLACK))
            paras.append(make_paragraph(runs, space_after_pt=space_after))
        self.add_textbox(left, top, width, height, paras, margin_lr=0, margin_tb=0)

    def add_table(self, left, top, width, height, headers, rows, font_size=12, col_widths=None, center_from_col=2):
        sid = self._alloc_id()
        x, y, cx, cy = emu(left), emu(top), emu(width), emu(height)
        n_cols = len(headers)
        n_rows = len(rows) + 1

        if col_widths is None:
            col_w_emus = [cx // n_cols] * n_cols
        else:
            col_w_emus = [emu(w) for w in col_widths]

        row_h_emu = cy // n_rows
        grid_xml = "".join(f'<a:gridCol w="{w}"/>' for w in col_w_emus)

        def make_cell(text, bg_color, fg_color, bold=False, align="l"):
            para = make_paragraph([make_run(text, size_pt=font_size, bold=bold, color=fg_color)], align=align, space_after_pt=0)
            return (
                f'<a:tc>'
                f'<a:txBody><a:bodyPr wrap="square" lIns="68580" rIns="68580" tIns="45720" bIns="45720" anchor="ctr"/>'
                f'<a:lstStyle/>{para}</a:txBody>'
                f'<a:tcPr anchor="ctr">'
                f'<a:lnL w="6350"><a:solidFill><a:srgbClr val="{BORDER_GRAY}"/></a:solidFill></a:lnL>'
                f'<a:lnR w="6350"><a:solidFill><a:srgbClr val="{BORDER_GRAY}"/></a:solidFill></a:lnR>'
                f'<a:lnT w="6350"><a:solidFill><a:srgbClr val="{BORDER_GRAY}"/></a:solidFill></a:lnT>'
                f'<a:lnB w="6350"><a:solidFill><a:srgbClr val="{BORDER_GRAY}"/></a:solidFill></a:lnB>'
                f'<a:solidFill><a:srgbClr val="{bg_color}"/></a:solidFill>'
                f'</a:tcPr>'
                f'</a:tc>'
            )

        trs_xml = []
        hdr_cells = [
            make_cell(h, NAVY, WHITE, bold=True, align=("l" if i == 0 else "ctr"))
            for i, h in enumerate(headers)
        ]
        trs_xml.append(f'<a:tr h="{row_h_emu}">{"".join(hdr_cells)}</a:tr>')

        for r_idx, row in enumerate(rows):
            bg = WHITE if r_idx % 2 == 0 else ROW_ALT
            cells = [
                make_cell(val, bg, BLACK, bold=(c_idx == 0), align=("l" if c_idx < center_from_col else "ctr"))
                for c_idx, val in enumerate(row)
            ]
            trs_xml.append(f'<a:tr h="{row_h_emu}">{"".join(cells)}</a:tr>')

        self.shapes.append(
            f'<p:graphicFrame>'
            f'<p:nvGraphicFramePr><p:cNvPr id="{sid}" name="Table {sid}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid_xml}</a:tblGrid>{"".join(trs_xml)}</a:tbl>'
            f'</a:graphicData></a:graphic>'
            f'</p:graphicFrame>'
        )

    def add_picture(self, img_path, left, top, width_in, media_registry):
        if not os.path.exists(img_path):
            print(f"  [Warning] Image not found, skipping: {img_path}")
            return
        w_px, h_px = get_png_size(img_path)
        height_in = width_in * (h_px / w_px)

        media_name = f"image{len(media_registry) + 1}.png"
        media_registry.append((media_name, img_path))

        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        self.rels.append((
            rid,
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
            f"../media/{media_name}"
        ))

        sid = self._alloc_id()
        x, y, cx, cy = emu(left), emu(top), emu(width_in), emu(height_in)
        self.shapes.append(
            f'<p:pic>'
            f'<p:nvPicPr><p:cNvPr id="{sid}" name="Picture {sid}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'</p:pic>'
        )

    def add_flow_box(self, left, top, width, height, step_num, title, subtitle, box_fill=LIGHT_BLUE_BG, badge_color=NAVY):
        paras = [
            make_paragraph([make_run(title, size_pt=15.5, bold=True, color=BLACK)], align="ctr", space_after_pt=6)
        ]
        for line in subtitle.split("\n"):
            paras.append(make_paragraph([make_run(line, size_pt=12.5, color=GRAY_TEXT)], align="ctr", space_after_pt=2))

        self.add_shape(
            "roundRect", left, top, width, height,
            fill_color=box_fill, border_color=badge_color, border_pt=1.2,
            paragraphs_xml=paras, anchor="ctr", adj=8000, margin_lr=0.10, margin_tb=0.22
        )
        badge_d = 0.44
        badge_paras = [make_paragraph([make_run(str(step_num), size_pt=13.5, bold=True, color=WHITE)], align="ctr", space_after_pt=0)]
        self.add_shape(
            "ellipse", left + (width - badge_d) / 2, top - badge_d / 2, badge_d, badge_d,
            fill_color=badge_color, border_color=None,
            paragraphs_xml=badge_paras, anchor="ctr", margin_lr=0, margin_tb=0
        )

    def to_xml(self):
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld>'
            '<p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
            '<p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(self.shapes)}'
            '</p:spTree>'
            '</p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            '</p:sld>'
        )

    def rels_xml(self):
        rel_items = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        ]
        for rid, rtype, target in self.rels:
            rel_items.append(f'<Relationship Id="{rid}" Type="{rtype}" Target="{target}"/>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rel_items)}'
            '</Relationships>'
        )


def build_slides():
    slides = []
    media_registry = []

    # ==========================================================================
    # SLIDE 1: TITLE SLIDE
    # ==========================================================================
    s1 = SlideBuilder()
    s1.add_textbox(
        1.0, 1.80, 11.333, 2.0,
        [
            make_paragraph([make_run("Adaptive Adversarial Attack and Defence", size_pt=38, color=NAVY)], align="ctr", space_after_pt=12),
            make_paragraph([make_run("Robustness Evaluation of Seven Unsupervised PE Malware Detectors", size_pt=22, color=NAVY)], align="ctr", space_after_pt=4),
            make_paragraph([make_run("Against Four Domain-Constrained Adversarial Attacks", size_pt=22, color=NAVY)], align="ctr", space_after_pt=0),
        ]
    )
    s1.add_textbox(
        3.0, 4.25, 7.333, 1.5,
        [make_paragraph([make_run(f"{roll}    {name}", size_pt=20, color=BLACK)], align="ctr", space_after_pt=8) for roll, name in AUTHORS]
    )
    slides.append(s1)

    # ==========================================================================
    # SLIDE 2: OUTLINE
    # ==========================================================================
    s2 = SlideBuilder()
    s2.add_header_footer("Outline", 2)
    outline_items = [
        "Introduction and Motivation",
        "Objectives",
        "Literature Survey",
        "Research Gaps",
        "Challenges Faced and Solutions",
        "Proposed Methodology & System Architecture",
        "Work Done Summary (7 Models & 4 Attacks)",
        "Results Obtained (Clean Baseline & 7 x 4 Matrix)",
        "Conclusion and Future Work",
    ]
    for i, text in enumerate(outline_items):
        y = 1.35 + i * 0.58
        s2.add_shape(
            "ellipse", 1.35, y + 0.04, 0.32, 0.32,
            fill_color=NAVY_DARK, border_color=None,
            paragraphs_xml=[make_paragraph([make_run(str(i + 1), size_pt=12, bold=True, color=WHITE)], align="ctr", space_after_pt=0)],
            anchor="ctr", margin_lr=0, margin_tb=0
        )
        s2.add_textbox(
            1.85, y, 9.5, 0.42,
            [make_paragraph([make_run(text, size_pt=19.5, color=BLACK)], space_after_pt=0)],
            margin_lr=0, margin_tb=0.02
        )
    slides.append(s2)

    # ==========================================================================
    # SLIDE 3: INTRODUCTION TO TOPIC
    # ==========================================================================
    s3 = SlideBuilder()
    s3.add_header_footer("Introduction: The PE Malware & Adversarial Threat", 3)
    s3.add_bullet_list(
        0.65, 1.32, 7.3, 5.4,
        [
            ("Portable Executable (PE) Files: ", "EXEs and DLLs are the primary attack vector on Windows systems; structural headers and byte entropies expose malicious patterns."),
            ("Limits of Signature-Based AV: ", "Traditional hash/signature databases fail against zero-day, packed, and polymorphic malware variants."),
            ("Unsupervised Anomaly Detection: ", "Models train strictly on benign software to learn normal PE profiles—flagging unseen deviations without labeled malware."),
            ("The Adversarial Evasion Threat: ", "Attackers add small, functionality-preserving perturbations (δ) to PE features so detectors misclassify malware as benign."),
            ("Core Research Question: ", "Which unsupervised detector architectures remain reliable when attacked under realistic PE constraints?"),
        ],
        font_size=15.5, space_after=13
    )

    diag_steps = [
        ("Malicious PE File\n(15 Header & Entropy Features)", LIGHT_RED_BG, CRIMSON),
        ("+ Small Perturbation δ\n(PE Constraints Preserved)", ORANGE_BG, ORANGE_BORDER),
        ("Unsupervised ML/DL Detector\n(Trained on Benign Only)", LIGHT_BLUE_BG, NAVY),
        ("Evaded: Classified as Benign ✗\n(Unless Model is Robust)", YELLOW_BG, YELLOW_BORDER),
    ]
    for idx, (label, fill_c, border_c) in enumerate(diag_steps):
        top_y = 1.45 + idx * 1.35
        l1, l2 = label.split("\n")
        paras = [
            make_paragraph([make_run(l1, size_pt=13.5, bold=True, color=BLACK)], align="ctr", space_after_pt=2),
            make_paragraph([make_run(l2, size_pt=12.5, bold=False, color=BLACK)], align="ctr", space_after_pt=0),
        ]
        s3.add_shape("roundRect", 8.4, top_y, 4.25, 0.88, fill_color=fill_c, border_color=border_c, border_pt=1.2, paragraphs_xml=paras, adj=12000)
        if idx < len(diag_steps) - 1:
            s3.add_shape("downArrow", 10.40, top_y + 0.94, 0.25, 0.34, fill_color=GRAY_TEXT, border_color=None)
    slides.append(s3)

    # ==========================================================================
    # SLIDE 4: OBJECTIVES (3 POINTS + PRIMARY OBJECTIVE)
    # ==========================================================================
    s4 = SlideBuilder()
    s4.add_header_footer("Objectives", 4)
    s4.add_beamer_block(
        0.75, 1.35, 11.8, 1.45,
        "Primary Objective",
        ["Design, implement, and benchmark an end-to-end, leak-free adversarial malware detection framework evaluating seven diverse unsupervised anomaly detectors against four domain-constrained evasion attacks on Windows PE files."],
        body_size=15.5
    )
    s4.add_bullet_list(
        0.85, 3.22, 11.6, 3.4,
        [
            ("Unsupervised Multi-Model Baseline: ", "Train and calibrate seven distinct benign-only detectors (Isolation Forest, One-Class SVM, LOF, HBOS, Fuzzy Logic, Autoencoder, Deep SVDD) on sanitized PE header data to detect zero-day malware."),
            ("Domain-Valid Adversarial Attack Suite: ", "Craft four adversarial evasion attacks (FGSM, PGD, MalGAN, Carlini & Wagner) guided by a differentiable neural surrogate while enforcing strict Windows PE structural and entropy invariants."),
            ("Cross-Model Robustness Evaluation: ", "Execute a full 7 x 4 (28 combinations) evaluation matrix measuring Adversarial Recall and Conditional Attack Success Rate (ASR) to identify the most resilient detection architectures."),
        ],
        font_size=16, space_after=18, numbered=True
    )
    slides.append(s4)

    # ==========================================================================
    # SLIDE 5: LITERATURE SURVEY PART 1 (FROM MINOR PROJECT PDF)
    # ==========================================================================
    s5 = SlideBuilder()
    s5.add_header_footer("Literature Survey (Part 1: Adversarial Malware & PE Studies)", 5)
    lit_headers = ["Paper / Study", "Dataset & Models", "Technique / Defense", "Attack Type Studied"]
    lit_rows_1 = [
        [
            "1. Evaluating Robustness of Adversarial Defenses in Malware Detection",
            "MalScan (30,715 APKs); DNN, ICNN, KDE, DLA, PAD-SMA",
            "Adversarial Training (AT-rFGSM, AT-MaxMA), σ-binary + Prioritized Binary Rounding (PBR)",
            "FGSM, PGD-L1/L2/L∞, BCA, BGA, C&W, Mimicry"
        ],
        [
            "2. AdvAttack: Adversarial Attack vs. ML Malware Detectors",
            "AndroZoo, CICMalDroid; APIGraph, MaMaDroid, CNN-LSTM",
            "Sensitive Function Call Graph (SFCG) + BERT semantic aggregation + Iterative Query Mechanism",
            "Black-box evasion + data poisoning (GenDroid, EvadeDroid)"
        ],
        [
            "3. Adversarial Collapse to Robust Recovery (Malware Detection)",
            "MalDroid, Drebin; MLP, CNN, XGBoost, Autoencoder + XGBoost",
            "Mixed adversarial retraining across feature-space & semantic attacks",
            "FGSM, PGD, Feature Insertion (FI), semantic manipulation"
        ],
        [
            "4. Multi-Line Defense Using Windows PE Information",
            "BODMAS, AhnLab, System DLLs; MalConv (PE binary)",
            "PE header manipulation check + null-padding ablation + Sequential Hypothesis Testing",
            "PE evasion: FGSM padding+slack, GAMMA, CodeCave, PartialDOS"
        ],
        [
            "5. DeepTrust: Multi-Step Classification via Dissimilar Representations",
            "ELSA-RAMD; MLP DNNs, Random Forest, Isolation Forest",
            "Sequential classification, label smoothing, Isolation Forest anomaly detection",
            "Feature-space, problem-space APK & adaptive evasion"
        ],
    ]
    s5.add_table(0.55, 1.25, 12.2, 5.45, lit_headers, lit_rows_1, font_size=11.5, col_widths=[2.9, 2.8, 3.5, 3.0])
    slides.append(s5)

    # ==========================================================================
    # SLIDE 6: LITERATURE SURVEY PART 2 (GOOGLE SCHOLAR - ALL MODELS & ATTACKS)
    # ==========================================================================
    s6 = SlideBuilder()
    s6.add_header_footer("Literature Survey (Part 2: Unsupervised Models & Attacks)", 6)
    lit_headers_2 = ["Paper / Authors (Google Scholar)", "Model / Attack Covered", "Core Methodology", "Relevance to Our Work"]
    lit_rows_2 = [
        [
            "Schölkopf et al. (2001) — Estimating Support of High-Dim Distribution",
            "One-Class SVM (RBF)",
            "Maps benign data via RBF kernel to separate normal support from origin with parameter ν",
            "Core kernel boundary detector (ranked #1 most robust: 0.00% ASR)"
        ],
        [
            "Liu et al. (2008) Isolation Forest & Breunig et al. (2000) LOF",
            "Isolation Forest & LOF",
            "Random recursive feature partitioning (path length) & local k-NN reachability density",
            "Tree ensemble & density-based detectors in our 7-model suite"
        ],
        [
            "Goldstein & Dengel (2012) HBOS & Ruff et al. (2018) Deep SVDD",
            "HBOS & Deep SVDD",
            "Univariate histogram density O(N) scoring; Deep NN minimizing hypersphere volume around center c",
            "Custom histogram & neural hypersphere detectors in our benchmark"
        ],
        [
            "Huang et al. (2011) FUZZ-IEEE & Seyfari & Meimandi (2023)",
            "Fuzzy Logic Malware Detection",
            "Fuzzy membership degrees & rule inference over ambiguous malware behavioral/feature metrics",
            "Inspires our Gaussian membership fuzzy anomaly detector"
        ],
        [
            "Hu & Tan (2017) MalGAN; Carlini & Wagner (2017); Madry et al. (2018)",
            "MalGAN, C&W, PGD Attacks",
            "Black-box GAN substitute detector; L2/L∞ optimization evasion & iterative PGD adversary",
            "Theoretical basis for our 4-attack suite & surrogate transfer"
        ],
    ]
    s6.add_table(0.55, 1.25, 12.2, 5.45, lit_headers_2, lit_rows_2, font_size=11.5, col_widths=[3.1, 2.3, 3.7, 3.1])
    slides.append(s6)

    # ==========================================================================
    # SLIDE 7: RESEARCH GAPS & OUR CONTRIBUTION (2 POINTS ONLY - POINT 3 REMOVED)
    # ==========================================================================
    s7 = SlideBuilder()
    s7.add_header_footer("Research Gaps and Our Contribution", 7)
    gaps = [
        (
            "Gap 1: Supervised Reliance & Rigid Thresholds",
            "Most existing malware detectors rely on supervised classifiers trained on labeled malware (weak to zero-day variants) or static thresholds that raise false alarms on boundary files.",
            "Our Work",
            "Benign-only unsupervised training across 7 diverse detection paradigms with validation F1-calibrated thresholds and continuous Fuzzy Gaussian membership scoring."
        ),
        (
            "Gap 2: Unconstrained Perturbations Break PE Files",
            "Standard gradient attacks (FGSM, PGD, C&W) modify features freely, producing negative counts, impossible byte entropies (> 8.0), or corrupted Windows PE headers.",
            "Our Work",
            "Enforces apply_pe_constraints() freezing immutable structural headers (SizeOfOptionalHeader, Subsystem, SectionsNb) while preserving Shannon entropy bounds and invariants."
        ),
    ]
    for col_idx, (g_title, g_body, o_title, o_body) in enumerate(gaps):
        x = 0.8 + col_idx * 6.05
        w = 5.65
        s7.add_beamer_block(x, 1.35, w, 2.55, g_title, [g_body], header_bg=CRIMSON, body_bg=LIGHT_RED_BG, body_size=15)
        s7.add_beamer_block(x, 4.15, w, 2.45, o_title, [o_body], header_bg=GREEN_TEXT, body_bg=LIGHT_GREEN_BG, body_size=15)
    slides.append(s7)

    # ==========================================================================
    # SLIDE 8: CHALLENGES FACED & HOW WE OVERCAME THEM (3 POINTS ONLY - POINT 4 REMOVED)
    # ==========================================================================
    s8 = SlideBuilder()
    s8.add_header_footer("Challenges Faced and How We Overcame Them", 8)
    challenges = [
        [
            "1. Gradient Attacks vs. Non-Differentiable Models & MalGAN",
            "FGSM, PGD & C&W require calculus gradients, whereas tree/density models (Isolation Forest, LOF, HBOS) have no gradients and MalGAN uses a generative proxy.",
            "Built a differentiable 2-layer MLP SurrogateDetector using central-difference numerical gradients for black-box transfer attacks, paired with a MalGAN proxy."
        ],
        [
            "2. Critical PE Features Getting Corrupted During Attacks",
            "Unconstrained attack perturbations alter immutable Windows loader fields or violate Shannon entropy limits (> 8.0 or Max < Mean).",
            "Implemented apply_pe_constraints() to freeze structural indices (0, 6, 8), enforce non-negativity & [0, 8] entropy bounds in raw space, and maintain Max >= Mean >= Min."
        ],
        [
            "3. Cross-Class Collisions & Index Leakage in Dataset",
            "Raw CSVs contained 'Unnamed: 0' row-index artifacts plus 85 identical 15-feature vectors appearing in BOTH Benign and Malware classes.",
            "Dropped 'Unnamed: 0', removed all 85 conflicting vectors from the benign pool (leaving 75,387 pure benign samples), and applied RobustScaler fit strictly on train data."
        ],
    ]
    s8.add_table(0.55, 1.35, 12.2, 5.1, ["Challenge Faced", "Root Cause / Problem", "How We Overcame It"], challenges, font_size=14, col_widths=[3.2, 4.3, 4.7])
    slides.append(s8)

    # ==========================================================================
    # SLIDE 9: PROPOSED METHODOLOGY & ARCHITECTURE (FLOW ONLY - NO KEY DESIGN BLOCK)
    # ==========================================================================
    s9 = SlideBuilder()
    s9.add_header_footer("Proposed Methodology & System Architecture", 9)
    flow_steps = [
        (1, "PE Dataset & Hygiene", "216,352 PE samples;\ndrop index + 85 conflicts;\n80/20 + Val/Test split", LIGHT_BLUE_BG, NAVY),
        (2, "Robust Scaling", "RobustScaler fit ONLY\non 60,309 benign train\n(median & IQR)", LIGHT_BLUE_BG, NAVY),
        (3, "7 Detectors", "IForest, OCSVM, LOF,\nHBOS, Fuzzy Logic,\nAutoencoder, Deep SVDD", LIGHT_BLUE_BG, NAVY),
        (4, "Surrogate + Rules", "MLP Gradient Proxy +\nPE Domain Projector\n(apply_pe_constraints)", LIGHT_GREEN_BG, GREEN_TEXT),
        (5, "7 x 4 Benchmark", "FGSM, PGD, MalGAN, C&W\non 2,500 malware samples;\nASR & Recall Matrix", ORANGE_BG, CRIMSON),
    ]
    for idx, (num, title, sub, fill_c, badge_c) in enumerate(flow_steps):
        left_x = 0.55 + idx * 2.5
        s9.add_flow_box(left_x, 2.45, 2.2, 2.4, num, title, sub, fill_c, badge_c)
        if idx < len(flow_steps) - 1:
            s9.add_shape("rightArrow", left_x + 2.24, 3.52, 0.22, 0.26, fill_color=GRAY_TEXT, border_color=None)
    slides.append(s9)

    # ==========================================================================
    # SLIDE 10: WORK DONE SUMMARY (DATA & 7 MODEL NAMES ONLY - NO EXPLANATIONS)
    # ==========================================================================
    s10 = SlideBuilder()
    s10.add_header_footer("Work Done Summary: Data Pipeline & 7 Unsupervised Models", 10)
    s10.add_beamer_block(
        0.6, 1.35, 6.2, 5.25,
        "Dataset Sanitization & Split (Done)",
        [
            ("Raw Data: ", "75,503 Benign + 140,849 Malware = 216,352 rows (15 PE header & entropy features)."),
            ("Conflict Removal: ", "Dropped 'Unnamed: 0' index artifact and isolated 85 cross-class duplicate vectors → 75,387 pure benign rows."),
            ("80/20 Partitioning: ", "60,309 Benign-only training samples (80%); 43,248 held-out samples (20%) split 50/50 into Validation (21,624) & Final Test (21,624)."),
            ("Preprocessing: ", "RobustScaler fit strictly on benign train data; all 7 trained checkpoints saved in saved_models/."),
        ],
        body_size=14.5, space_after_pt=8
    )
    s10.add_beamer_block(
        7.15, 1.35, 5.55, 5.25,
        "7 Unsupervised Models Used",
        [
            "1.  Isolation Forest",
            "2.  One-Class SVM",
            "3.  Local Outlier Factor (LOF)",
            "4.  Histogram-Based Outlier Score (HBOS)",
            "5.  Fuzzy Logic Anomaly Detector",
            "6.  Deep Autoencoder",
            "7.  Deep SVDD",
        ],
        body_size=16, space_after_pt=10
    )
    slides.append(s10)

    # ==========================================================================
    # SLIDE 11: WORK DONE SUMMARY (PE CONSTRAINTS & 4 ATTACKS)
    # ==========================================================================
    s11 = SlideBuilder()
    s11.add_header_footer("Work Done Summary: PE Constraints & 4 Adversarial Attacks", 11)
    s11.add_beamer_block(
        0.6, 1.35, 5.6, 5.25,
        "Surrogate & PE Constraints (Done)",
        [
            ("SurrogateDetector: ", "2-layer MLP (32→16) trained on validation data; computes central-difference numerical gradients across all 15 features (eps = 0.0001)."),
            ("Rule 1 (Immutability): ", "Freezes SizeOfOptionalHeader (0), Subsystem (6), and SectionsNb (8)."),
            ("Rule 2 (Non-negativity): ", "Clips negative values to 0.0 in raw PE space."),
            ("Rule 3 (Entropy Bounds): ", "Caps all 5 entropy features within [0.0, 8.0] and enforces Max >= Mean >= Min invariants."),
        ],
        body_size=14
    )
    s11.add_beamer_block(
        6.5, 1.35, 6.25, 5.25,
        "4 Adversarial Attacks Saved in saved_attacks/ (Done)",
        [
            ("1. FGSM (Fast Gradient Sign): ", "Single-step perturbation of size ε = 0.15 along negative gradient sign."),
            ("2. PGD (Projected Gradient Descent): ", "Random restart in [-0.15, +0.15] + 10 iterative steps (α = 0.03) with PE projection every step."),
            ("3. MalGAN (Generative Proxy): ", "MLP generator proxy + randomized per-feature shift magnitudes in [0.01, 0.12] guided by surrogate gradients."),
            ("4. Carlini & Wagner (C&W): ", "L2-normalized gradient optimization scaling perturbation proportionally to feature sensitivity (c = 1.0)."),
            ("Target Dataset: ", "2,500 test malware samples perturbed per attack (saved as .npz)."),
        ],
        body_size=14
    )
    slides.append(s11)

    # ==========================================================================
    # SLIDE 12: RESULTS 1 - CLEAN BASELINE TABLE
    # ==========================================================================
    s12 = SlideBuilder()
    s12.add_header_footer("Results 1: Clean Baseline Detection Performance", 12)
    clean_headers = ["Model", "Threshold", "Accuracy (%)", "Recall (%)", "Precision (%)", "F1-Score", "AUC-ROC"]
    clean_rows = [
        ["One-Class SVM", "-0.0265", "88.91%", "95.89%", "88.05%", "0.9180", "0.8636"],
        ["Fuzzy Logic", "0.3679", "85.78%", "94.04%", "85.45%", "0.8954", "0.8905"],
        ["HBOS", "9.2875", "84.58%", "92.51%", "85.00%", "0.8860", "0.9166"],
        ["Autoencoder", "1.4378", "81.71%", "97.08%", "79.31%", "0.8730", "0.6916"],
        ["Isolation Forest", "-0.0521", "80.06%", "92.74%", "79.76%", "0.8576", "0.8186"],
        ["LOF", "0.9999", "71.84%", "99.16%", "69.93%", "0.8202", "0.7563"],
        ["Deep SVDD", "0.0004", "69.50%", "95.72%", "69.10%", "0.8026", "0.6880"],
    ]
    s12.add_table(0.6, 1.25, 12.1, 3.8, clean_headers, clean_rows, font_size=14, col_widths=[2.4, 1.5, 1.65, 1.65, 1.7, 1.6, 1.6])
    s12.add_beamer_block(
        0.6, 5.3, 12.1, 1.45,
        "Key Clean Baseline Findings (Untouched Test Set: 21,624 Samples)",
        [("Best F1 & Accuracy: ", "One-Class SVM leads with 88.91% Accuracy and 0.9180 F1; HBOS achieves highest AUC-ROC (0.9166), and LOF reaches 99.16% Recall.")],
        body_size=15
    )
    slides.append(s12)

    # ==========================================================================
    # SLIDE 13: RESULTS 2 - CLEAN COMPARISON GRAPH
    # ==========================================================================
    s13 = SlideBuilder()
    s13.add_header_footer("Results 2: Clean ROC Curves & Recall vs. F1-Score", 13)
    s13.add_picture(os.path.join("results", "plots", "03_clean_baseline_comparison.png"), 0.55, 1.25, 12.2, media_registry)
    s13.add_textbox(
        0.6, 6.05, 12.1, 0.8,
        [make_paragraph([make_run(
            "Left: Custom pure-NumPy models HBOS (AUC = 0.917) and Fuzzy Logic (AUC = 0.891) lead ROC separation, followed by One-Class SVM (0.864). "
            "Right: All 7 models achieve > 92% clean malware recall without seeing any malware during training.",
            size_pt=14, color=BLACK
        )], space_after_pt=0)]
    )
    slides.append(s13)

    # ==========================================================================
    # SLIDE 14: RESULTS 3 - EXACT 7x4 CROSS-MODEL EVALUATION MATRIX TABLE
    # ==========================================================================
    s14 = SlideBuilder()
    s14.add_header_footer("Results 3: Cross-Model Evaluation Matrix (7 Models x 4 Attacks)", 14)
    matrix_headers = [
        "Model",
        "FGSM\nRecall / ASR",
        "PGD\nRecall / ASR",
        "MalGAN\nRecall / ASR",
        "C&W\nRecall / ASR",
        "Mean ASR (%)"
    ]
    matrix_rows = [
        ["One-Class SVM", "96.44% / 0.00%", "96.44% / 0.00%", "96.44% / 0.00%", "96.44% / 0.00%", "0.00%"],
        ["Autoencoder", "97.64% / 0.04%", "97.64% / 0.04%", "97.64% / 0.04%", "97.60% / 0.08%", "0.05%"],
        ["LOF", "99.60% / 0.08%", "99.60% / 0.08%", "99.44% / 0.24%", "99.68% / 0.08%", "0.12%"],
        ["HBOS", "100.00% / 0.00%", "99.92% / 0.09%", "96.76% / 1.04%", "97.28% / 1.65%", "0.69%"],
        ["Isolation Forest", "93.76% / 0.64%", "93.76% / 0.60%", "93.20% / 0.90%", "93.24% / 0.64%", "0.70%"],
        ["Fuzzy Logic", "94.08% / 0.97%", "94.00% / 1.06%", "94.48% / 0.47%", "93.92% / 0.89%", "0.85%"],
        ["Deep SVDD", "92.96% / 4.40%", "93.08% / 4.65%", "92.52% / 4.61%", "92.36% / 4.99%", "4.66%"],
    ]
    s14.add_table(
        0.55, 1.35, 12.2, 4.95, matrix_headers, matrix_rows,
        font_size=13, col_widths=[2.3, 2.05, 2.05, 2.05, 2.05, 1.7], center_from_col=1
    )
    slides.append(s14)

    # ==========================================================================
    # SLIDE 15: RESULTS 4 - 7x4 ADVERSARIAL HEATMAP
    # ==========================================================================
    s15 = SlideBuilder()
    s15.add_header_footer("Results 4: 7 x 4 Adversarial Attack Success Rate (ASR) Heatmap", 15)
    s15.add_picture(os.path.join("results", "plots", "04_final_robustness_heatmap.png"), 0.55, 1.35, 7.45, media_registry)
    s15.add_beamer_block(
        8.2, 1.35, 4.55, 5.35,
        "28-Run Matrix Insights",
        [
            ("Most Robust (0.00% ASR): ", "One-Class SVM blocked 100% of FGSM, PGD, MalGAN & C&W transfers (96.44% Adv Recall)."),
            ("Near-Zero Evasion: ", "Autoencoder (0.05% mean ASR) and LOF (0.12% mean ASR) showed strong resistance under PE constraints."),
            ("Most Vulnerable (4.66% ASR): ", "Deep SVDD suffered highest evasion across all attacks (peaking at 4.99% under C&W)."),
            ("Strongest Attack: ", "Carlini & Wagner (C&W) achieved highest ASR on Deep SVDD (4.99%) & HBOS (1.65%)."),
        ],
        body_size=13.5
    )
    slides.append(s15)

    # ==========================================================================
    # SLIDE 16: RESULTS 5 - ROBUSTNESS RANKING GRAPH & TABLE
    # ==========================================================================
    s16 = SlideBuilder()
    s16.add_header_footer("Results 5: Overall Model Robustness Ranking", 16)
    s16.add_picture(os.path.join("results", "plots", "04_robustness_ranking.png"), 0.55, 1.40, 7.35, media_registry)
    rank_headers = ["Rank", "Model", "Mean ASR", "Adv Recall"]
    rank_rows = [
        ["1", "One-Class SVM", "0.00%", "96.44%"],
        ["2", "Autoencoder", "0.05%", "97.63%"],
        ["3", "LOF", "0.12%", "99.58%"],
        ["4", "HBOS", "0.69%", "98.49%"],
        ["5", "Isolation Forest", "0.70%", "93.49%"],
        ["6", "Fuzzy Logic", "0.85%", "94.12%"],
        ["7", "Deep SVDD", "4.66%", "92.73%"],
    ]
    s16.add_table(8.1, 1.45, 4.65, 4.5, rank_headers, rank_rows, font_size=13, col_widths=[0.65, 1.85, 1.05, 1.1])
    slides.append(s16)

    # ==========================================================================
    # SLIDE 17: CONCLUSION & FUTURE WORK
    # ==========================================================================
    s17 = SlideBuilder()
    s17.add_header_footer("Conclusion and Future Work", 17)
    s17.add_beamer_block(
        0.6, 1.35, 5.9, 5.2,
        "Conclusion",
        [
            ("1. Strong Unsupervised Detection: ", "Benign-only models detected >92% to 99.16% of unseen malware on clean PE data (One-Class SVM F1 = 0.918, HBOS AUC = 0.917)."),
            ("2. PE Constraints Limit Evasion: ", "When attacks preserve valid Windows PE structure and entropy invariants, black-box transfer ASR stays low (0.00% - 4.99%)."),
            ("3. Robustness Winner: ", "One-Class SVM achieved 0.00% ASR across all 4 attacks, while Deep SVDD was most sensitive (4.66% mean ASR)."),
        ],
        header_bg=NAVY, body_bg=LIGHT_BLUE_BG, body_size=14
    )
    s17.add_beamer_block(
        6.8, 1.35, 5.9, 5.2,
        "Future Work",
        [
            ("1. Problem-Space Binary Rewriting: ", "Map perturbed feature vectors back to live executable binaries (via LIEF/pefile) to verify runtime execution."),
            ("2. Adversarial Hardening: ", "Retrain neural detectors (Deep SVDD, Autoencoder) with bounded adversarial samples to close the 4.66% gap."),
            ("3. Multi-Modal Features & Datasets: ", "Combine static PE headers with dynamic API call sequences and benchmark on BODMAS / EMBER datasets."),
        ],
        header_bg=GREEN_TEXT, body_bg=LIGHT_GREEN_BG, body_size=14
    )
    slides.append(s17)

    # ==========================================================================
    # SLIDE 18: THANK YOU SLIDE
    # ==========================================================================
    s18 = SlideBuilder()
    s18.add_textbox(
        1.0, 2.35, 11.333, 2.6,
        [
            make_paragraph([make_run("Thank You", size_pt=46, color=CRIMSON)], align="ctr", space_after_pt=14),
            make_paragraph([make_run("Questions?", size_pt=24, color=BLACK)], align="ctr", space_after_pt=26),
            make_paragraph([make_run("Pal Patel (23BIT066)  ·  Prasham Patel (23BIT082)", size_pt=18, color=BLACK)], align="ctr", space_after_pt=0),
        ]
    )
    slides.append(s18)

    return slides, media_registry


def write_pptx(output_path="Malware_Detection_Presentation.pptx"):
    slides, media_registry = build_slides()
    n = len(slides)

    slide_overrides = "\n".join(
        f'  <Override PartName="/ppt/slides/slide{i}.xml" '
        f'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, n + 1)
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="xml" ContentType="application/xml"/>\n'
        '  <Default Extension="png" ContentType="image/png"/>\n'
        '  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>\n'
        '  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>\n'
        '  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>\n'
        '  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>\n'
        f'{slide_overrides}\n'
        '</Types>'
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>\n'
        '</Relationships>'
    )

    pres_rels_items = [
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
    ] + [
        f'  <Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        for i in range(1, n + 1)
    ]
    pres_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(pres_rels_items) + "\n</Relationships>"
    )

    sld_ids_xml = "\n".join(
        f'    <p:sldId id="{255 + i}" r:id="rId{i + 1}"/>'
        for i in range(1, n + 1)
    )
    presentation_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">\n'
        '  <p:sldMasterIdLst>\n'
        '    <p:sldMasterId id="2147483648" r:id="rId1"/>\n'
        '  </p:sldMasterIdLst>\n'
        '  <p:sldIdLst>\n'
        f'{sld_ids_xml}\n'
        '  </p:sldIdLst>\n'
        f'  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>\n'
        '  <p:notesSz cx="6858000" cy="9144000"/>\n'
        '</p:presentation>'
    )

    slide_master_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">\n'
        '  <p:cSld>\n'
        '    <p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>\n'
        '    <p:spTree>\n'
        '      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>\n'
        '      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>\n'
        '    </p:spTree>\n'
        '  </p:cSld>\n'
        '  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>\n'
        '  <p:sldLayoutIdLst>\n'
        '    <p:sldLayoutId id="2147483649" r:id="rId1"/>\n'
        '  </p:sldLayoutIdLst>\n'
        '</p:sldMaster>'
    )

    slide_master_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>\n'
        '  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>\n'
        '</Relationships>'
    )

    slide_layout_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">\n'
        '  <p:cSld name="Blank">\n'
        '    <p:spTree>\n'
        '      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>\n'
        '      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>\n'
        '    </p:spTree>\n'
        '  </p:cSld>\n'
        '  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>\n'
        '</p:sldLayout>'
    )

    slide_layout_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>\n'
        '</Relationships>'
    )

    theme_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="BeamerTheme">\n'
        '  <a:themeElements>\n'
        '    <a:clrScheme name="Beamer">\n'
        '      <a:dk1><a:srgbClr val="1E1E1E"/></a:dk1>\n'
        '      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>\n'
        '      <a:dk2><a:srgbClr val="0F1973"/></a:dk2>\n'
        '      <a:lt2><a:srgbClr val="EEF0FA"/></a:lt2>\n'
        '      <a:accent1><a:srgbClr val="0F1973"/></a:accent1>\n'
        '      <a:accent2><a:srgbClr val="B31B1B"/></a:accent2>\n'
        '      <a:accent3><a:srgbClr val="14732D"/></a:accent3>\n'
        '      <a:accent4><a:srgbClr val="BE640A"/></a:accent4>\n'
        '      <a:accent5><a:srgbClr val="4B6584"/></a:accent5>\n'
        '      <a:accent6><a:srgbClr val="778CA3"/></a:accent6>\n'
        '      <a:hlink><a:srgbClr val="0F1973"/></a:hlink>\n'
        '      <a:folHlink><a:srgbClr val="5A5A5A"/></a:folHlink>\n'
        '    </a:clrScheme>\n'
        '    <a:fontScheme name="Calibri">\n'
        '      <a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>\n'
        '      <a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>\n'
        '    </a:fontScheme>\n'
        '    <a:fmtScheme name="Beamer">\n'
        '      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>\n'
        '      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>\n'
        '      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>\n'
        '      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>\n'
        '    </a:fmtScheme>\n'
        '  </a:themeElements>\n'
        '</a:theme>'
    )

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels_xml)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels_xml)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)

        for idx, s in enumerate(slides, 1):
            zf.writestr(f"ppt/slides/slide{idx}.xml", s.to_xml())
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", s.rels_xml())

        for media_name, src_path in media_registry:
            zf.write(src_path, f"ppt/media/{media_name}")

    print(f"Successfully generated {output_path} ({n} slides, {len(media_registry)} embedded plots)!")


if __name__ == "__main__":
    write_pptx()
