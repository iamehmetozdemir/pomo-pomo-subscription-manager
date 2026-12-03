# Milestone 3 report guide

Use the official **BBF302E_Milestone3_Template.docx**. Replace every gray italic guidance text and example row.
Section 8 and its explanatory text stay unchanged. The team leader uploads the final file to Ninova (deadline **Dec 11, 2026, 23:59**).

| Template section | What goes in | Who prepares it | Source |
|---|---|---|---|
| 1 Team and project | Team name Pomo Pomo, topic | Mehmet | – |
| 2.1 Table overview | 10 tables, status "Implemented", responsible member | each owner | `db/schema/` |
| 2.2 SQL schema | CREATE TABLE of your tables, source file names | each owner | `db/schema/NN_*.sql` |
| 2.3 Structure evidence | `psql` `\d <table>` screenshots, labelled | each owner | psql |
| 2.4 Changes from M2 | Indexes added (`idx_*`), CQ-03/CQ-05 run per selected currency, e-mail CHECK regex; otherwise "No significant changes" | Mehmet collects | this guide |
| 3.1 / 3.2 Keys, constraints | key table and constraint table of your tables | each owner | PACKAGE.md |
| 3.3 Constraint verification | the SQL from your PACKAGE.md + screenshot of the error | each owner | PACKAGE.md |
| 4.1 Data sources | row counts: 15/15/30/45/10/100/25/300/50/80 | each owner | `python db/seed.py` output |
| 4.2 Population code | seed module excerpts | each owner | `db/seed/` |
| 4.3 Consistency evidence | sample rows + consistency queries | each owner | PACKAGE.md |
| 5 Flask structure/config | stack table, tree, `create_app()` | Mehmet | README, `app/__init__.py` |
| 6.1 Connection code | `app/db.py` `get_conn()` | Mehmet | `app/db.py` |
| 6.2 Raw SQL queries | the query rows of your PACKAGE.md + SQL + Flask call | each owner | PACKAGE.md |
| 6.3 Connectivity verification | `/health` JSON, pages showing DB rows, Flask terminal log | Mehmet + each owner | browser |
| 7.1 Routes | the route rows of your PACKAGE.md | each owner | PACKAGE.md |
| 7.2 Route code | one representative route per owner | each owner | `app/routes/` |
| 7.3 Application flow | labelled screenshots (request → route → SQL → page) | each owner | browser |
| 9.1 / 9.2 Contributions | tables/FRs, completed work, remaining work, GitHub usernames | each owner, Mehmet merges | git log |

## Evidence from git (section 9.2)

```bash
git log --author="<github-username>" --oneline
git shortlog -sn --all
```

Screenshots must be readable and labelled (Figure N + which table/page it shows).
