Ticket 3.45: approval years checked against the regulators. Run in order:
  WORK=<scratch with chembl37_extract.sqlite> python3 -I scripts/study_3_45/collect.py
  python3 -I scripts/study_3_45/purple_book_attempt.py           (one plain request; records what came back)
  python -I scripts/study_3_45/check.py <unzipped Drugs@FDA folder> <EMA medicines xlsx>   (needs openpyxl)
  python3 -I scripts/study_3_45/report.py                         (year_check.csv, YEAR_CHECK.md, YEAR_CHECK_TO_SIGN.md)
Drugs@FDA zip: https://www.fda.gov/media/89850/download (files dated 2026-11-26)
EMA medicines file: https://www.ema.europa.eu/en/documents/report/medicines-output-medicines-report_en.xlsx (generated 30/11/2026)
