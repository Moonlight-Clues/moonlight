# AUDIT_N10: earlier EU approvals

Report only. Nothing in the app was changed. Written on 3 Dec 2026.

For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor.

This file lists entries in `moonlight/approval_years.json` whose recorded year is later than a centralised EU authorisation of the same medicine. The year means the first approval of the active ingredient, in any salt or ester form, in the US or the EU (`moonlight/SOURCES.md`). It is not the year a medicine was approved for one disease, and it is not a judgement of how well a medicine works.

## What was compared

All **2,028** entries in `moonlight/approval_years.json` on main (1,850 US, 178 EU).

The EU side is EMA's downloadable medicines list, `medicines-output-medicines-report_en.xlsx`, generated **03/12/2026 06:00** (https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx). The date used is the column "Marketing authorisation date". The page used is the medicine's URL in that file, which is its EPAR page.

Rows that count, as `SOURCES.md` says:

- Human medicines only.
- One substance only. A row whose name contains `;` or ` / ` is a combination and was left out (256 human rows).
- Status Authorised, Withdrawn, Lapsed, Expired, Revoked or Suspended. Refused, Application withdrawn, Opinion, and Withdrawn from rolling review do not count.
- The row has a marketing authorisation date.

That leaves **1,740** EU rows. The earliest date in them is 1995. A recorded year of 1995 or earlier cannot be beaten by a later centralised year, and no centralised date in this file is before 1995. Those entries were still compared. **1,191** entries have a recorded year of 1996 or later, which is the only range where an earlier centralised year is possible.

"Earlier" means an earlier **year**. The same year does not count.

Every date in the tables below was read on the EPAR page on 3 Dec 2026, on the line "Marketing authorisation issued". Each one matches the workbook.

## The rules used for "the same medicine"

From `moonlight/SOURCES.md`, and from `DECISIONS.md` on 3 Dec 2026:

- **Decision 2.** A salt of the same active ingredient is the same medicine (zinc chloride and zinc sulfate).
- **Decision 3.** An ester is the same medicine. Another kind of prodrug is not. Ester words that an older strip list left off, including furoate, undecanoate and lauroxil, are included here because Decision 3 says esters count.
- **Decision 4.** Mirror-image forms stay separate. Esomeprazole was not matched to omeprazole. Levocetirizine was not matched to cetirizine.
- Pegylated names stay separate. A different Greek-letter INN stays separate (interferon alfa is not interferon beta; epoetin alfa is not epoetin beta; follitropin beta and follitropin delta keep their own cards).
- A deuterated form stays separate (`SOURCES.md`).
- An isotope stays separate. 13C-urea was not matched to urea.

The card's name is the name Open Targets stores for that id. Open Targets is a source of the name. It is not an endorsement of Moonlight. Extra names came from PubChem's substance synonyms for the same ChEMBL id, read the same day. The ChEMBL site returned an error page (HTTP 500), so ChEMBL was not used, and ChEMBL's own first-approval field was not used. Research codes were dropped. A synonym that only named the other mirror-image form was dropped.

## Entries where the EU year is earlier

Eleven entries. Follitropin is marked already handled. Ticket G18 (open pull request 235) is changing that one entry to 1995, EU, GONAL-f. This report does not edit `approval_years.json`.

| Id | Medicine | Recorded | Recorded source | EU product | EU date | EMA page | Why it is the same medicine |
|---|---|---|---|---|---|---|---|
| CHEMBL2219425 | Aripiprazole lauroxil | 2015 US | [NDA 207533](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=207533) | Abilify | 04/06/2004 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/abilify) | Lauroxil is the ester form of aripiprazole (Decision 3). Abilify's active substance is aripiprazole. Authorised. |
| CHEMBL4650246 | Birch triterpenes | 2023 US | [NDA 215064](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=215064) | Episalvan | 14/01/2016 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/episalvan) | Both Episalvan and Filsuvez use the common name birch bark extract. Episalvan's active substance is Betulae cortex. The card's names include Filsuvez and Betulae cortex. Filsuvez, the current authorisation, was issued 21/06/2022 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/filsuvez)) and is also earlier than 2023. Episalvan was withdrawn on 07/06/2022. A withdrawn authorisation counts. |
| CHEMBL3989944 | Diroximel fumarate | 2019 US | [NDA 211855](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=211855) | Tecfidera | 30/01/2014 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/tecfidera) | Diroximel fumarate is an ester that becomes monomethyl fumarate. Dimethyl fumarate (Tecfidera) is the dimethyl ester of the same fumarate (Decision 3). Vumerity, the diroximel product itself, was issued 15/11/2021 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/vumerity)), which is later than this card's 2019. The earlier date is Tecfidera. |
| CHEMBL4297955 | Follitropin | 1997 US | [BLA 020378](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=020378) | GONAL-f | 20/10/1995 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/gonal-f) | **Already handled by ticket G18.** The card's names include follitropin alfa/beta. GONAL-f is follitropin alfa, authorised 20/10/1995. Puregon (follitropin beta) is 02/05/1996 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/puregon)), which is later. The separate cards for follitropin alfa, beta and delta already carry their own products and are not in this table. |
| CHEMBL2105745 | Glycerol phenylbutyrate | 2013 US | [NDA 203284](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203284) | Ammonaps | 07/12/1999 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/ammonaps) | Glycerol phenylbutyrate is the ester of phenylbutyric acid (Decision 3). Ammonaps is sodium phenylbutyrate, one substance. Ravicti, the glycerol phenylbutyrate product itself, was issued 26/11/2015 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/ravicti)), which is later than this card's 2013. |
| CHEMBL589586 | Monomethyl fumarate | 2020 US | [NDA 210296](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=210296) | Tecfidera | 30/01/2014 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/tecfidera) | Monomethyl fumarate and dimethyl fumarate are the methyl esters of the same fumarate (Decision 3). Tecfidera's active substance is dimethyl fumarate. |
| CHEMBL5315087 | Protein C concentrate (human) | 2007 US | [BLA 125234](https://purplebooksearch.fda.gov/advanced-search?query=125234) | Ceprotin | 16/07/2001 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/ceprotin) | Ceprotin's active substance and common name are human protein C. `SOURCES.md` says the word "concentrate" is ignored for this kind of name. Same substance, earlier EU authorisation. |
| CHEMBL4298054 | Stem bromelain | 2022 US | [BLA 761192](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=761192) | NexoBrid | 18/12/2012 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/nexobrid) | The card's names include NexoBrid and the phrase "proteolytic enzymes enriched in bromelain". That phrase is the EPAR's active substance, and the common name is "concentrate of proteolytic enzymes enriched in bromelain". One substance, not a combination of two medicines. Authorised. (The page also says the orphan listing ended in 2022. That is not a withdrawal of the authorisation.) |
| CHEMBL1796998 | Sulfur hexafluoride | 2014 US | [NDA 203684](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=203684) | SonoVue | 26/03/2001 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/sonovue) | The EPAR spells it sulphur hexafluoride. Same substance. SonoVue is a contrast agent for imaging. Authorised. |
| CHEMBL5314544 | Tegomil fumarate | 2025 EU | [Riulvy](https://www.ema.europa.eu/en/medicines/human/EPAR/riulvy) | Tecfidera | 30/01/2014 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/tecfidera) | Tegomil fumarate is an ester that becomes monomethyl fumarate, the same ester family as dimethyl fumarate (Decision 3). Riulvy's own page says the authorisation was issued 28/07/2025, which is this card's recorded year. Tecfidera is earlier. |
| CHEMBL1201182 | Temsirolimus | 2007 US | [NDA 022088](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022088) | Rapamune | 13/03/2001 | [EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/rapamune) | Temsirolimus is the ester of sirolimus (Decision 3). Rapamune's active substance is sirolimus. Torisel, the temsirolimus product itself, was issued 19/11/2007 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/torisel)), the same year as this card, so that date does not count as earlier. |

On the three fumarate rows, 30/01/2014 is the earliest **single-ingredient** centralised date for dimethyl fumarate. Skilarence, also dimethyl fumarate, was issued 23/06/2017 and is later. A combination that contains dimethyl fumarate has been used in one country and is not in this centralised list. Combinations are not counted (`SOURCES.md`). No date was guessed for it.

## Unclear

These three have a centralised date that is earlier than the recorded year, but a national authorisation may be earlier than that centralised date. National authorisations are not in the EMA list. No national date is guessed here, so none of these three is in the table above.

| Id | Medicine | Recorded | Recorded source | What the centralised list shows | Why it is unclear |
|---|---|---|---|---|---|
| CHEMBL2107067 | Testosterone undecanoate | 2014 US | [NDA 022219](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022219) | Intrinsa, testosterone, issued 28/07/2006, withdrawn 25/05/2012 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/intrinsa)). Livensa is the same substance and the same issue date, withdrawn 15/03/2012 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/livensa)). | Undecanoate is an ester of testosterone (Decision 3), so 2006 is earlier than this card's 2014. The same file already records testosterone itself (CHEMBL386630) as 1953, US, which is earlier than 2006. Testosterone was also authorised by national agencies before the centralised list begins. This list cannot show that earlier national date, so the EU year is not settled. |
| CHEMBL1201314 | Valganciclovir | 2001 US | [NDA 021304](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=021304) | Vitrasert Implant, ganciclovir, issued 18/03/1997, withdrawn 02/04/2002 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/vitrasert-implant)). It is the only ganciclovir row in the centralised list. | Valganciclovir is the valine ester of ganciclovir (Decision 3), so 1997 is earlier than 2001. Vitrasert is an eye implant. A national authorisation of ganciclovir may be earlier than this implant. No national date is in the list, so the EU year is not settled. |
| CHEMBL1201784 | Hexaminolevulinate | 2010 US | [NDA 022555](https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=022555) | Gliolan, 5-aminolevulinic acid hydrochloride, issued 07/09/2007 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/gliolan)). There is no hexaminolevulinate row in the centralised list. Ameluz, the same acid, was issued 13/12/2011 and is later. | Hexaminolevulinate is the hexyl ester of aminolevulinic acid (Decision 3). 5-aminolevulinic acid is the ordinary name of that acid. 2007 is earlier than 2010, but a national authorisation of the hexyl ester may be earlier still. No national date is in the list, so the EU year is not settled. |

Methyl aminolevulinate (CHEMBL1096562, 2004 US) was checked against the same Gliolan date. 2007 is not earlier than 2004, so it is not listed.

## Not listed, because the rule says they are different medicines

An earlier EU product exists for a related substance. Decision 3 says other prodrugs are not the same medicine, and a pegylated name is not an ester or a salt. They are not in the table above.

| Id | Medicine | Recorded | Related EU product | EU date | Why it stays separate |
|---|---|---|---|---|---|
| CHEMBL2107825 | Tenofovir alafenamide | 2016 US | Viread, tenofovir disoproxil | 04/02/2002 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/viread)) | Alafenamide is not an ester. Tenofovir disoproxil is an ester, and that card (CHEMBL1538) is already 2001 US, which is earlier than Viread's 2002. |
| CHEMBL1664 | Fosamprenavir | 2003 US | Agenerase, amprenavir | 20/10/2000 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/agenerase)) | Fosamprenavir is a phosphate prodrug, not an ester. Telzir, the fosamprenavir product, was issued 12/07/2004, which is later than this card. |
| CHEMBL1199324 | Fosaprepitant | 2008 US | Emend, aprepitant | 11/11/2003 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/emend)) | Fosaprepitant is a phosphate prodrug, not an ester. Ivemend, the fosaprepitant product, was issued 11/01/2008, the same year as this card. |
| CHEMBL4303060 | Melphalan flufenamide | 2022 EU | Phelinun, melphalan | 16/11/2020 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/phelinun)) | Flufenamide is an amide prodrug, not an ester. |
| CHEMBL5315071 | Turoctocog alfa pegol | 2019 US | NovoEight, turoctocog alfa | 13/11/2013 ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/novoeight)) | The pegylated form is not a salt or an ester. |

Mirror-image pairs were kept apart. In this list, that choice did not hide an earlier EU year: the esomeprazole row in the EMA file is Nexium Control, 26/08/2013, which is later than the card's 2001, and cetirizine has no centralised row.

## Zinc acetate, checked because of ticket G18

Zinc acetate (CHEMBL1200928) is recorded as 1997, US. The only centralised zinc row is Wilzin, common name zinc, issued **12/10/2004** ([EPAR](https://www.ema.europa.eu/en/medicines/human/EPAR/wilzin)). That is later than 1997, and later than zinc sulfate (1987) and zinc chloride (1986) in the same file. There is no earlier EU year to add. Ticket G18 is changing zinc acetate for a different reason (the US chloride salt, Decision 2). This report does not edit that entry.

## What this check did not use

- National EU authorisations. The three unclear rows are the places where that limit changes the answer. For every other row, this file does not claim the centralised date is the first approval in every EU country. It claims the centralised date, where one is listed.
- Any regulator outside the US and the EU.
- ChEMBL's first-approval field.
- The recorded US pages were not opened again. The recorded year, region and source are copied from `moonlight/approval_years.json`.
- Open pull requests were checked first. Pull request 235 (ticket G18) edits `moonlight/approval_years.json` and a test. Pull request 236 edits the page and tests. Pull request 237 adds `AUDIT_N11.md`. None of them adds this file. This report does not edit a file those requests change.
