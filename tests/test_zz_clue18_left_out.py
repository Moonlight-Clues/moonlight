"""Ticket CLUE18 (MAIN 17, 25 Dec 2026). Wrong-way clues left out on 66 pages.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
The 189 pairs CLUE16 and CLUE17 read as the wrong way, plus delgocitinib
CHEMBL4297507 on melanoma susceptibility 2 MONDO_0007964, which CLUE15
left shown.

Left shown: every other New clue on these pages. No cannot-tell row and
no held lead is added.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
MELANOMA = "MONDO_0007964"
DELGOCITINIB = "CHEMBL4297507"
SRC_DELGOCITINIB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a59bf36e-6f04-4b47-b385-8040c95f040c"
# Ticket order: the 189 CSV pairs, then delgocitinib on melanoma susceptibility 2.
# (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL1201567", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Filgrastim
    ("CHEMBL1201568", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Pegfilgrastim
    ("CHEMBL1201832", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Romiplostim
    ("CHEMBL2103883", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Avatrombopag
    ("CHEMBL2107831", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Lusutrombopag
    ("CHEMBL2107881", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Regramostim
    ("CHEMBL2109128", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lenograstim
    ("CHEMBL3833384", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Eflapegrastim
    ("CHEMBL4297950", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Efbemalenograstim Alfa
    ("CHEMBL4594230", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lipegfilgrastim
    ("CHEMBL461101", "EFO_1000178", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Eltrombopag
    ("CHEMBL1201821", "MONDO_0000521", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0000521", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0000640", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0000640", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0002038", "https://pubmed.ncbi.nlm.nih.gov/18757741/"),  # Omaveloxolone
    ("CHEMBL1201821", "MONDO_0002447", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0002447", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201556", "MONDO_0002501", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0002514", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0002514", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0002760", "https://pubmed.ncbi.nlm.nih.gov/24476821/"),  # Omaveloxolone
    ("CHEMBL2107333", "MONDO_0003050", "https://pubmed.ncbi.nlm.nih.gov/35096557/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0003050", "https://pubmed.ncbi.nlm.nih.gov/35096557/"),  # Diroximel Fumarate
    ("CHEMBL589586", "MONDO_0003050", "https://pubmed.ncbi.nlm.nih.gov/35096557/"),  # Monomethyl Fumarate
    ("CHEMBL1201821", "MONDO_0003193", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0003193", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201556", "MONDO_0004114", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0004989", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0004989", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0004991", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0004991", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0004993", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0004993", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201556", "MONDO_0005012", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0005028", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005028", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201832", "MONDO_0005029", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Romiplostim
    ("CHEMBL2103883", "MONDO_0005029", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Avatrombopag
    ("CHEMBL2107831", "MONDO_0005029", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Lusutrombopag
    ("CHEMBL461101", "MONDO_0005029", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Eltrombopag
    ("CHEMBL2107333", "MONDO_0005061", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0005061", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Diroximel Fumarate
    ("CHEMBL589586", "MONDO_0005061", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Monomethyl Fumarate
    ("CHEMBL1200412", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Nandrolone Phenpropionate
    ("CHEMBL1200436", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Oxandrolone
    ("CHEMBL1200585", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Oxymetholone
    ("CHEMBL1200623", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Ethylestrenol
    ("CHEMBL1395", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Methyltestosterone
    ("CHEMBL1445", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Fluoxymesterone
    ("CHEMBL1479", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Danazol
    ("CHEMBL2079587", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Stanozolol
    ("CHEMBL386630", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Testosterone
    ("CHEMBL757", "MONDO_0005082", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7d655d6d-01da-488c-bd4e-c7fbe0ace38c"),  # Nandrolone
    ("CHEMBL2107333", "MONDO_0005097", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0005097", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Diroximel Fumarate
    ("CHEMBL4303525", "MONDO_0005097", "https://pubmed.ncbi.nlm.nih.gov/22510280/"),  # Omaveloxolone
    ("CHEMBL589586", "MONDO_0005097", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Monomethyl Fumarate
    ("CHEMBL1421", "MONDO_0005129", "https://pubmed.ncbi.nlm.nih.gov/19306328/"),  # Dasatinib
    ("CHEMBL1946170", "MONDO_0005129", "https://pubmed.ncbi.nlm.nih.gov/19306328/"),  # Regorafenib
    ("CHEMBL24828", "MONDO_0005129", "https://pubmed.ncbi.nlm.nih.gov/19306328/"),  # Vandetanib
    ("CHEMBL1201821", "MONDO_0005131", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005131", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005138", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005138", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005153", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005153", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005159", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005159", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL2107333", "MONDO_0005233", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0005233", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Diroximel Fumarate
    ("CHEMBL589586", "MONDO_0005233", "https://pubmed.ncbi.nlm.nih.gov/29657128/"),  # Monomethyl Fumarate
    ("CHEMBL1201821", "MONDO_0005341", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005341", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005461", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005461", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005496", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005496", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0005590", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0005590", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0005595", "https://pubmed.ncbi.nlm.nih.gov/27442865/"),  # Omaveloxolone
    ("CHEMBL2107333", "MONDO_0005599", "https://pubmed.ncbi.nlm.nih.gov/26928227/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0005599", "https://pubmed.ncbi.nlm.nih.gov/26928227/"),  # Diroximel Fumarate
    ("CHEMBL589586", "MONDO_0005599", "https://pubmed.ncbi.nlm.nih.gov/26928227/"),  # Monomethyl Fumarate
    ("CHEMBL1201821", "MONDO_0006096", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006096", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0006181", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006181", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0006192", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006192", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0006196", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006196", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0006215", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006215", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201567", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Filgrastim
    ("CHEMBL1201568", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Pegfilgrastim
    ("CHEMBL1201832", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c45f9a58-37c1-4f76-8e36-97d38c577037"),  # Romiplostim
    ("CHEMBL2103883", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c45f9a58-37c1-4f76-8e36-97d38c577037"),  # Avatrombopag
    ("CHEMBL2107831", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c45f9a58-37c1-4f76-8e36-97d38c577037"),  # Lusutrombopag
    ("CHEMBL2107881", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Regramostim
    ("CHEMBL2109128", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lenograstim
    ("CHEMBL3833384", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Eflapegrastim
    ("CHEMBL4297950", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Efbemalenograstim Alfa
    ("CHEMBL4594230", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lipegfilgrastim
    ("CHEMBL461101", "MONDO_0006311", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c45f9a58-37c1-4f76-8e36-97d38c577037"),  # Eltrombopag
    ("CHEMBL1201821", "MONDO_0006335", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0006335", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0007256", "https://pubmed.ncbi.nlm.nih.gov/26672766/"),  # Omaveloxolone
    ("CHEMBL1201821", "MONDO_0008093", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0008093", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL2141296", "MONDO_0009726", "https://pubmed.ncbi.nlm.nih.gov/21953331/"),  # Ixazomib
    ("CHEMBL325041", "MONDO_0009726", "https://pubmed.ncbi.nlm.nih.gov/21953331/"),  # Bortezomib
    ("CHEMBL451887", "MONDO_0009726", "https://pubmed.ncbi.nlm.nih.gov/21953331/"),  # Carfilzomib
    ("CHEMBL4303525", "MONDO_0010150", "https://pubmed.ncbi.nlm.nih.gov/25056374/"),  # Omaveloxolone
    ("CHEMBL1201556", "MONDO_0010434", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1213492", "MONDO_0016033", "https://pubmed.ncbi.nlm.nih.gov/22885700/"),  # Givinostat
    ("CHEMBL343448", "MONDO_0016033", "https://pubmed.ncbi.nlm.nih.gov/22885700/"),  # Romidepsin
    ("CHEMBL408513", "MONDO_0016033", "https://pubmed.ncbi.nlm.nih.gov/22885700/"),  # Belinostat
    ("CHEMBL483254", "MONDO_0016033", "https://pubmed.ncbi.nlm.nih.gov/22885700/"),  # Panobinostat
    ("CHEMBL1201556", "MONDO_0016684", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0016684", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0016684", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201556", "MONDO_0016703", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0016748", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0016748", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1589", "MONDO_0017182", "https://pubmed.ncbi.nlm.nih.gov/9356020/"),  # Acetohexamide
    ("CHEMBL498", "MONDO_0017182", "https://pubmed.ncbi.nlm.nih.gov/9356020/"),  # Chlorpropamide
    ("CHEMBL782", "MONDO_0017182", "https://pubmed.ncbi.nlm.nih.gov/9356020/"),  # Tolbutamide
    ("CHEMBL1201556", "MONDO_0017795", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0017795", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0017795", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201556", "MONDO_0017827", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL4303525", "MONDO_0017884", "https://pubmed.ncbi.nlm.nih.gov/23365135/"),  # Omaveloxolone
    ("CHEMBL1201556", "MONDO_0018531", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0018531", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0018531", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0018531", "https://pubmed.ncbi.nlm.nih.gov/37699724/"),  # Omaveloxolone
    ("CHEMBL1852688", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Infigratinib
    ("CHEMBL1946170", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Regorafenib
    ("CHEMBL3545376", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Erdafitinib
    ("CHEMBL3608680", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/19079066/"),  # Fezolinetant
    ("CHEMBL3686884", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # E-7090
    ("CHEMBL3701238", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Futibatinib
    ("CHEMBL4297522", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Pemigatinib
    ("CHEMBL477772", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Pazopanib
    ("CHEMBL4802157", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/19079066/"),  # Elinzanetant
    ("CHEMBL502835", "MONDO_0018555", "https://pubmed.ncbi.nlm.nih.gov/12627230/"),  # Nintedanib
    ("CHEMBL2107333", "MONDO_0018902", "https://pubmed.ncbi.nlm.nih.gov/31189995/"),  # Dimethyl Fumarate
    ("CHEMBL3989944", "MONDO_0018902", "https://pubmed.ncbi.nlm.nih.gov/31189995/"),  # Diroximel Fumarate
    ("CHEMBL589586", "MONDO_0018902", "https://pubmed.ncbi.nlm.nih.gov/31189995/"),  # Monomethyl Fumarate
    ("CHEMBL1182833", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Mivacurium
    ("CHEMBL1201206", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Pipecuronium
    ("CHEMBL1201219", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Vecuronium
    ("CHEMBL1201244", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Rocuronium
    ("CHEMBL1201248", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Cisatracurium
    ("CHEMBL1237123", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Doxacurium
    ("CHEMBL1259", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Metocurine
    ("CHEMBL1360", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Atracurium
    ("CHEMBL185073", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Pancuronium
    ("CHEMBL339427", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Tubocurarine
    ("CHEMBL360055", "MONDO_0018940", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f78a07e2-0d3b-4460-b29e-8c10c90afbda"),  # Gallamine
    ("CHEMBL1201821", "MONDO_0019086", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0019086", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4303525", "MONDO_0019086", "https://pubmed.ncbi.nlm.nih.gov/42727581/"),  # Omaveloxolone
    ("CHEMBL1201567", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Filgrastim
    ("CHEMBL1201568", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Pegfilgrastim
    ("CHEMBL2107881", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Regramostim
    ("CHEMBL2109128", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lenograstim
    ("CHEMBL3833384", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Eflapegrastim
    ("CHEMBL4297950", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Efbemalenograstim Alfa
    ("CHEMBL4594230", "MONDO_0019451", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=c0d1c22b-566b-4776-bdbf-00f96dad0cae"),  # Lipegfilgrastim
    ("CHEMBL284348", "MONDO_0020074", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1957d802-23c1-4435-9424-d3584f482040"),  # Dalfampridine
    ("CHEMBL354077", "MONDO_0020074", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1957d802-23c1-4435-9424-d3584f482040"),  # Amifampridine
    ("CHEMBL821", "MONDO_0020074", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1957d802-23c1-4435-9424-d3584f482040"),  # Guanidine
    ("CHEMBL1201832", "MONDO_0020076", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Romiplostim
    ("CHEMBL2103883", "MONDO_0020076", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Avatrombopag
    ("CHEMBL2107831", "MONDO_0020076", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Lusutrombopag
    ("CHEMBL461101", "MONDO_0020076", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Eltrombopag
    ("CHEMBL1201556", "MONDO_0021163", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=377b3021-13d7-96d5-e063-6394a90a8ca3"),  # Becaplermin
    ("CHEMBL1201821", "MONDO_0023619", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0023619", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201821", "MONDO_0044785", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0044785", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL1201832", "MONDO_0044903", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Romiplostim
    ("CHEMBL2103883", "MONDO_0044903", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Avatrombopag
    ("CHEMBL2107831", "MONDO_0044903", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Lusutrombopag
    ("CHEMBL461101", "MONDO_0044903", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=7714a0ed-34bb-46e6-a0a5-b363908b22c2"),  # Eltrombopag
    ("CHEMBL1201821", "MONDO_0044915", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Palifermin
    ("CHEMBL2108081", "MONDO_0044915", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=426f6e64-2c20-4a61-6d65-7320426f6e64"),  # Trafermin
    ("CHEMBL4297507", "MONDO_0007964", "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a59bf36e-6f04-4b47-b385-8040c95f040c"),  # delgocitinib
]
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL1200412", "MONDO_0010735"),  # Nandrolone Phenpropionate, already left out
    ("CHEMBL1200412", "MONDO_0021023"),  # Nandrolone Phenpropionate, already left out
    ("CHEMBL1200436", "MONDO_0010735"),  # Oxandrolone, already left out
    ("CHEMBL1200436", "MONDO_0021023"),  # Oxandrolone, already left out
    ("CHEMBL1200585", "MONDO_0010735"),  # Oxymetholone, already left out
    ("CHEMBL1200585", "MONDO_0021023"),  # Oxymetholone, already left out
    ("CHEMBL1200623", "MONDO_0010735"),  # Ethylestrenol, already left out
    ("CHEMBL1200623", "MONDO_0021023"),  # Ethylestrenol, already left out
    ("CHEMBL1395", "MONDO_0008315"),  # Methyltestosterone, already left out
    ("CHEMBL1395", "MONDO_0010735"),  # Methyltestosterone, already left out
    ("CHEMBL1395", "MONDO_0021023"),  # Methyltestosterone, already left out
    ("CHEMBL1445", "MONDO_0010735"),  # Fluoxymesterone, already left out
    ("CHEMBL1445", "MONDO_0021023"),  # Fluoxymesterone, already left out
    ("CHEMBL1479", "MONDO_0010735"),  # Danazol, already left out
    ("CHEMBL1479", "MONDO_0021023"),  # Danazol, already left out
    ("CHEMBL1589", "MONDO_0019010"),  # Acetohexamide, already left out
    ("CHEMBL2079587", "MONDO_0010735"),  # Stanozolol, already left out
    ("CHEMBL2079587", "MONDO_0021023"),  # Stanozolol, already left out
    ("CHEMBL354077", "MONDO_0019171"),  # Amifampridine, already left out
    ("CHEMBL386630", "MONDO_0010735"),  # Testosterone, already left out
    ("CHEMBL386630", "MONDO_0021023"),  # Testosterone, already left out
    ("CHEMBL4297507", "MONDO_0019088"),  # delgocitinib, already left out
    ("CHEMBL477772", "MONDO_0800027"),  # Pazopanib, already left out
    ("CHEMBL498", "MONDO_0019010"),  # Chlorpropamide, already left out
    ("CHEMBL757", "MONDO_0010735"),  # Nandrolone, already left out
    ("CHEMBL757", "MONDO_0021023"),  # Nandrolone, already left out
    ("CHEMBL782", "MONDO_0019010"),  # Tolbutamide, already left out
}
PAGES = (
    "EFO_1000178",
    "MONDO_0000521",
    "MONDO_0000640",
    "MONDO_0002038",
    "MONDO_0002447",
    "MONDO_0002501",
    "MONDO_0002514",
    "MONDO_0002760",
    "MONDO_0003050",
    "MONDO_0003193",
    "MONDO_0004114",
    "MONDO_0004989",
    "MONDO_0004991",
    "MONDO_0004993",
    "MONDO_0005012",
    "MONDO_0005028",
    "MONDO_0005029",
    "MONDO_0005061",
    "MONDO_0005082",
    "MONDO_0005097",
    "MONDO_0005129",
    "MONDO_0005131",
    "MONDO_0005138",
    "MONDO_0005153",
    "MONDO_0005159",
    "MONDO_0005233",
    "MONDO_0005341",
    "MONDO_0005461",
    "MONDO_0005496",
    "MONDO_0005590",
    "MONDO_0005595",
    "MONDO_0005599",
    "MONDO_0006096",
    "MONDO_0006181",
    "MONDO_0006192",
    "MONDO_0006196",
    "MONDO_0006215",
    "MONDO_0006311",
    "MONDO_0006335",
    "MONDO_0007256",
    "MONDO_0008093",
    "MONDO_0009726",
    "MONDO_0010150",
    "MONDO_0010434",
    "MONDO_0016033",
    "MONDO_0016684",
    "MONDO_0016703",
    "MONDO_0016748",
    "MONDO_0017182",
    "MONDO_0017795",
    "MONDO_0017827",
    "MONDO_0017884",
    "MONDO_0018531",
    "MONDO_0018555",
    "MONDO_0018902",
    "MONDO_0018940",
    "MONDO_0019086",
    "MONDO_0019451",
    "MONDO_0020074",
    "MONDO_0020076",
    "MONDO_0021163",
    "MONDO_0023619",
    "MONDO_0044785",
    "MONDO_0044903",
    "MONDO_0044915",
    "MONDO_0007964",
)
# Rows already on these pages, before this ticket.
OLDER_ON_PAGES = {
    ("CHEMBL1073", "MONDO_0017182"),
    ("CHEMBL1272", "MONDO_0017182"),
    ("CHEMBL1481", "MONDO_0017182"),
    ("CHEMBL1789941", "MONDO_0007964"),
    ("CHEMBL221959", "MONDO_0007964"),
    ("CHEMBL3137308", "MONDO_0007964"),
    ("CHEMBL3301607", "MONDO_0007964"),
    ("CHEMBL3622821", "MONDO_0007964"),
    ("CHEMBL4085457", "MONDO_0007964"),
    ("CHEMBL427216", "MONDO_0017182"),
    ("CHEMBL4594381", "MONDO_0007964"),
    ("CHEMBL4650331", "MONDO_0010150"),
    ("CHEMBL471498", "MONDO_0017182"),
    ("CHEMBL472", "MONDO_0017182"),
    ("CHEMBL783", "MONDO_0017182"),
    ("CHEMBL817", "MONDO_0017182"),
}
KEYS = {"medicine_id", "disease_id", "date", "source"}
PREVIOUS_LAST = ("CHEMBL4594381", MELANOMA)  # deuruxolitinib, CLUE15


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 190 and len({p[:2] for p in PAIRS}) == 190
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == KEYS and r["date"] == "2026-12-25" for r in got)
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in rows()[-190:]] == PAIRS
    assert (rows()[-191]["medicine_id"], rows()[-191]["disease_id"]) == PREVIOUS_LAST
    assert len(rows()) == 539  # the newest ticket holds the total
    assert PAIRS[-1] == (DELGOCITINIB, MELANOMA, SRC_DELGOCITINIB)


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()
    by_disease = {}
    for medicine, disease, _ in PAIRS:
        by_disease.setdefault(disease, []).append(medicine)
    for disease, medicines in by_disease.items():
        assert set(medicines) <= engine.pushes_wrong_way(disease)


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []


def test_each_named_page_holds_only_this_ticket_s_new_pairs():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if d in PAGES and (m, d) not in named and (m, d) not in OLDER_ON_PAGES]
    assert extra == []


def test_delgocitinib_is_left_out_on_melanoma_susceptibility_2():
    pairs = engine.left_out_by_hand()
    assert (DELGOCITINIB, MELANOMA) in pairs
    assert DELGOCITINIB in engine.pushes_wrong_way(MELANOMA)
    assert (DELGOCITINIB, "MONDO_0019088") in pairs  # CLUE15
