# First niche for a spreadsheet RAG tool (India)

Research date: 2026-12-03. Primary sources only. "Not found" means no primary source was found.

## Summary
1. Recommended first niche: **CA firms and bookkeepers** (niche 1).
2. Why: one firm serves many clients, so per-client access control is a core need, not an extra.
3. Why: their inputs come from GST portal and Tally exports, which have fixed layouts.
4. Risk: the firm count is small (about 96,000) and no primary source shows how much CAs use Excel.
5. Next best: mid-size GST filers (niche 6). Schools: avoid first (minors' data, no Tally evidence).

## Comparison

| Niche | (a) Count | (b) Excel / Tally use | (c) File layout | (d) Data rules | (e) Spend |
|---|---|---|---|---|---|
| 1. CA firms, bookkeepers | ~4 lakh CAs, ~1.5 lakh in practice, ~96,000 firms (30 Jun 2024) [1] | Not found (no ICAI survey). Tally has an "Auditor Edition" licence [8] | Strong: GSTR-1/2B/3B and Tally exports [6][7] | DPDP: firm is Data Fiduciary or Processor for client data [9] | Tally Auditor Edition Rs 6,750 + GST per year [8] |
| 2. Traders, distributors (MSME) | Udyam+UAP trading: 2,58,26,886 (31 Dec 2024) [3]. GST active: 1,67,14,646 (30 Jun 2026), no trader split [2] | Not found. NSO: unincorporated firms "do not usually maintain a formal book of accounts" (2015-16) [4] | Medium: GST files, Tally or ad hoc Excel | DPDP, mostly business data | Tally Silver Rs 22,500 + GST, one time [8] |
| 3. Manufacturing MSME | Udyam+UAP manufacturing: 1,17,53,385 (31 Dec 2024) [3] | Not found | Weak: stock and BOM sheets vary | DPDP, mostly business data | Same Tally price [8]; no other data |
| 4. Schools, colleges | 14,71,473 schools, 24.69 crore students, 1.01 crore teachers (UDISE+ 2024-25) [5]. Colleges: not found | Not found | Weak: no common format found | DPDP s.9: child = under 18; parental consent; no tracking of children; Rs 200 crore max penalty [9]. Exemptions by Rules [9] | Not found |
| 5. Transport, logistics | 95,858 transporters on e-way bill system (7 Jul 2026) [2] | Not found | Medium: e-way bill data is standard; ledgers are not | DPDP, mostly business data | Not found |
| 6. Mid-size GST filers (turnover over Rs 1 crore) | GSTR-3B turnover slab table gives counts per slab (FY 2025-26) [2]; not summed here | Not found | Strong: e-invoice covers 67.8% of GSTR-1 invoices by count (Jul 2025 - Jun 2026) [2] | DPDP, mostly business data | Not found |

## What this means for a spreadsheet RAG tool
- **File layouts.** GST portal gives GSTR-2B as JSON or Excel and GSTR-1 as JSON from an offline tool [6]. Tally exports Excel, XML, JSON, PDF, ASCII and HTML; Excel also by ODBC [7]. Tally's own docs disagree on native JSON export, so test it [7]. Build parsers for these formats first. Fixed layouts make schema detection and text-to-SQL easier.
- **Access control.** A CA firm holds files for many clients. Staff see only some clients. This matches the project rule: tenant and access-group filter inside the search SQL. Schools and single MSMEs have one data owner, so the feature is less valuable there.
- **Privacy.** The DPDP Act applies to personal data in the files (names, GSTINs of proprietors, salary sheets) [9]. Reasonable security safeguards are required; the penalty can reach Rs 250 crore [9]. DPDP Rules were notified 14 Nov 2025 with an 18-month phase-in (PIB, see open questions) [10]. For schools, s.9 adds parental consent and a ban on tracking children [9]. That adds legal work before launch.
- **Spend.** Tally prices show that Rs 6,750 to Rs 22,500 is a normal one-time or yearly accounting-tool cost [8]. This is a price anchor, not proof of willingness to pay.

## Not found / open questions
- ICAI or any primary survey on CA Excel use. ICAI count is from a 2024 president's message, not a statistics table.
- Primary share of MSMEs or CAs using Tally. Tally says "2.7M businesses" worldwide (secondary use only: first-party marketing claim, not India-specific) [8].
- NSO share of firms using computers or accounting software (NSS 73rd round asks the question; table not located) [4].
- Number of GST practitioners; number of colleges; number of CA firms for 2026.
- Udyam dashboard totals (about 10 crore by sector) conflict with the ministry annual report (5.77 crore). The dashboard page was not fetchable. The report figure is used. Udyam counts have no traders-vs-distributors split.
- Primary data on willingness to pay or software spend for any niche except Tally list prices.
- DPDP Rules phase-in dates and the school exemption: PIB page returned 403; this comes from search summaries. Read the Rules text before relying on it.
- GSTN slab table in the PDF was garbled when extracted; read it in the PDF before quoting.

## Sources
1. ICAI, President's Message, 30 Jun 2024: https://www.icai.org/post/president-message-july2024
2. GSTN, 9 Years of GST statistical report (data to 30 Jun 2026): https://tutorial.gst.gov.in/offlineutilities/gst_statistics/9YearsReport.pdf
3. Ministry of MSME, Annual Report 2024-25, para 2.2.2 (data 31 Dec 2024): https://www.msme.gov.in/static/uploads/2025/06/cdd1fa9e3553498f59e6fef26bcc34b4.pdf
4. MoSPI, NSS 73rd round report 582 (survey 2015-16): https://www.mospi.gov.in/sites/default/files/publication_reports/NSS_report%20582_73rd_round_10aug18.pdf
5. UDISE+ 2024-25 booklet: https://dashboard.udiseplus.gov.in/report2026/static/media/UDISE+2024_25_Booklet_existing.118ba29d4773e6372f72.pdf
6. GST portal offline tools and GSTR-2B manual: https://www.gst.gov.in/download/returns ; https://tutorial.gst.gov.in/userguide/returns/Manual_gstr2b.htm (read via search summary)
7. TallyHelp, export and ODBC: https://help.tallysolutions.com/export-data-in-tally/ ; https://help.tallysolutions.com/extracting-master-data-to-microsoft-excel-using-odbc-tally/ (read via search summary)
8. Tally Solutions, TallyPrime cost guide, updated 13 Jul 2026: https://tallysolutions.com/business-guides/tallyprime-total-cost-of-ownership-india/ ; homepage claim: https://tallysolutions.com/
9. DPDP Act 2023 text (s.2(f), 8(5), 9, Schedule): https://www.meity.gov.in/static/uploads/2024/02/Digital-Personal-Data-Protection-Act-2023.pdf
10. PIB, DPDP Rules 2025 notified: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190014&reg=3&lang=2 (not fetched; search summary only)
