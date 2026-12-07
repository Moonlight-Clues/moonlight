# CHEM1: why a protein page changed, and the fix

CI on 55a64a1 failed tests/test_shape3d_3d1.py::test_taking_out_the_three_pieces_gives_back_every_page_as_it_was.
Cause: protein_page.py and guide_page.py reuse medicine_page.MED_CSS, and CHEM1 had appended the block's style to MED_CSS. No protein page shows medicine cards with codes; the block itself was never drawn there. Only the unused style travelled.

Exact diff, /protein/nr3c1, OT2 base 2295e91 vs CHEM1 head 55a64a1 (split at '}' for reading):

```diff
1432a1433,1441
> .chem{margin:14px 0 0;padding:10px 14px 12px;border:1px solid var(--line);border-radius:var(--radius);background:var(--paper)
> .chem-title{margin:0;font-size:14px;font-weight:700;color:var(--navy)
> .chem dl{margin:6px 0 0
> .chem dt{margin:8px 0 0;font-size:12.5px;font-weight:650;color:var(--muted)
> .chem dd{margin:2px 0 0
> .chem code{display:block;font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--navy);overflow-wrap:anywhere;word-break:break-all;user-select:all
> .chem-credit{margin:10px 0 0;font-size:12px;line-height:1.4;color:var(--muted)
> @media print{.chem{break-inside:avoid;page-break-inside:avoid
> 
```

Fix: the style is added in medicine_page._head (medicine pages only), not to MED_CSS. After the fix /protein/nr3c1 is byte-identical to 2295e91 (cmp, 154,222 bytes both).
