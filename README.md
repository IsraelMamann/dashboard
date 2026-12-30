# The Big Plan enrollment dashboard

A private, email-verified enrollment workspace hosted on GitHub Pages, with Supabase shared-report storage and database-enforced roles. A fictional demo is available at `/demo/` once the authenticated release is published. Public frontend files do not include real employee records.

## Sources

- `app/core.html`: sanitized dashboard source, including branded assets and calculation/UI logic. It contains fictional comparison data and an empty embedded real-report array.
- `app/cloud.js` and `cloud.css`: real Supabase verified-email sign-in (code or secure link), session handling, shared report/assignment operations, member management, and server-checked exports.
- `app/config.js`: public project connection settings. This file may contain only a publishable/anon key, never a secret/service-role key.
- `backend/schema.sql`: tables, database field allowlist, authenticated membership, report operations, permissions, and row-level security.
- `backend/SETUP.md`: external project, database and email-delivery steps. Live mail delivery and owner sign-in must be validated separately from local tests.

## Build and test

Use Python 3, openpyxl, Node, Playwright and Chromium for local verification. `npm ci --prefix backend` installs the pinned PostgreSQL test engine.

```
python deployment/prepare_preview.py
python deployment/prepare_workspace.py
npm test --prefix backend
python app/test_workspace.py
python app/test_group_export.py
python deployment/test_public_preview.py
```

The browser contract test uses a mocked authentication/API service; database tests exercise real PostgreSQL functions and permissions locally. Neither proves that live SMTP email delivery is configured. Follow `backend/SETUP.md` for production activation and live verification.

When an original private prototype is present locally, the preview builder strips its real sample records and synchronizes the sanitized core. On a clean clone it builds from `app/core.html`. Real local CSVs, prototype HTML with employee data, screenshots, archives and generated release folders are ignored by Git.

## Deploy

Fetch the current publishing branch, build/test, run `python deployment/prepare_github_pages.py --workspace`, then push the exact generated commit to `gh-pages` without force. See `deployment/README.md`. The temporary Git index includes only the approved release files; it does not stage local private data or switch the working branch.

New-group totals are current-year only: identifying a 2026 new-business cohort requires earlier enrollment or activation history. No absent history is represented as zero growth.

For 2026-to-2027 reporting, accounts with the same name stem and explicit year-rollover suffixes are treated as a single continuing group when a delete-marked baseline email matches an unmarked current email. The newer account name is displayed, and qualifying records under that account count as returned. Across other employers, a delete-marked baseline email also qualifies its unmarked current match as returned. Individual prior-employee follow-up still uses employee email matches.

An operator-confirmed rollover can bypass the email-overlap requirement. The continuing account stays out of churn reporting while the new account is absent from the 2027 report or has no qualifying enrollment. In that case it is shown as awaiting enrollment data, with no enrolled employees inferred.

A confirmed account rename also supports distinct old and new name stems. These names roll up under the current preferred label, and employees continue to use individual matching for return classification unless the account has a separate confirmed rollover policy.

On **Groups**, admins and account managers can click **Export Excel** in either view. The workbook includes **Parent Accounts** and **Child Accounts** for the selected tab, filters and search. Each child shows its parent, with standalone employers listed under their own name. Counts and growth use the same rules as the grids. Totals are snapshots of the dashboard selection and stay fixed if you filter the workbook in Excel.

The browser builds the workbook locally from group totals without employee contact details. It loads the bundled ExcelJS 4.4.0 browser distribution from `app/assets` only on export. The bundle includes its MIT license. The authenticated workspace checks the current role with `dashboard_revision` before downloading.

The Groups page shows a parent only in Started when any matching location has qualifying enrollment. Open the parent or switch to Individual employer groups to see pending locations. A waiver alone does not start enrollment.

For a confirmed rename from one baseline account to multiple locations, the dashboard compares the pooled baseline once against the combined current enrollment. Only explicitly configured account prefixes followed by a dash and a location match this rule. Open the account for 2027 location totals and select a location for its enrolled employees. Employees without a current location stay in the account-wide follow-up list. Shared assignments use a real report account key, and contact exports retain the original source account. These rules apply when reading saved reports and future imports without changing the uploaded records.

The Overview header shows company-wide 2027 annual premium alongside total enrolled employees. It sums the monthly CSV `premium` amount once per qualifying application in the current snapshot and multiplies by 12. This annualized figure assumes unchanged enrollment and rates for a full year. Filters and historical snapshots do not affect it. Zero-dollar premiums count, incomplete totals are labeled partial, and the dashboard shows a dash when the report or all qualifying premium values are missing.
