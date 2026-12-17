# Tracking Schema (Local CSV & Optional Google Sheets)

## 1. Local Tracker (Default — Zero External Plugins Required)

Initialize `<output_dir>/TRACKING.csv` from `templates/tracking.template.csv`. Every selected platform gets updated live with `Status`, `Live_URL`, `Public_Handle`, and `Notes`. Deselected platforms stay marked `Selected=No, Status=Skipped`.

## 2. Optional Google Sheet Tab Schema (`<domain>` tab)

If the user prefers tracking in Google Sheets (via Google Sheets MCP or `gsheets` CLI), create a dedicated project tab (e.g., `yourdomain.com`) with 9 clean columns (`A1:I1`, Row 1 frozen & bold):

| Col | Header | Example |
| :-: | :--- | :--- |
| A | `#` | `21` |
| B | `Platform` | `Beehiiv` |
| C | `Tier` | `Tier A` |
| D | `Wave / Difficulty` | `Wave 3 (SMS)` |
| E | `Automation Mode` | `Semi-auto (PerimeterX manual + 5sim SMS Canada)` |
| F | `Status (<domain>)` | `LIVE + Dofollow post` |
| G | `Live URL / Artifact` | `https://brand.beehiiv.com/p/benchmark-2026` |
| H | `Public Handle / Login` | `brand.beehiiv.com` |
| I | `Notes & Verification Details` | `Completed in real Chrome + 5sim Canada; 3 clean Dofollow links without UTM.` |

> **Security rule:** NEVER put passwords, API keys, PATs, or S3 secrets in the Google Sheet. Put only public handles/emails in Column H and store all secrets in local gitignored `SOCIAL_CREDENTIALS.md`.

---

## 3. Critical Windows Pitfalls with `gsheets mutate write`

Three real bugs discovered in production on Windows PowerShell 5.1 — **always follow these rules**:

1. **NEVER include literal `%` signs in `gsheets mutate write` cell values on Windows!**
   - `gsheets.cmd` passes arguments through `cmd.exe`, which treats `%...%` as environment-variable expansion and silently eats everything between `%` and `:` (mangling `100% AUTO ... https://...` into `100//...` and shifting columns!).
   - **Fix:** Write `Full auto in Chrome` or `Zero-CAPTCHA auto` instead of `100% AUTO`.
2. **NEVER include literal `|` pipes inside a cell value!**
   - `gsheets mutate write` treats `|` as a **ROW delimiter** (`Col1,Col2|Row2Col1,Row2Col2`). A pipe inside a cell overflows into the next row and causes `Error 400: Requested writing within range ... tried writing to row [N+1]`.
   - **Fix:** Separate multiple URLs in one cell with ` + ` or ` ; ` instead of ` | `.
3. **NEVER include unescaped `,` commas inside a cell value!**
   - `gsheets mutate write` treats `,` as a **COLUMN delimiter**.
   - **Fix:** Use semicolons `;` inside notes/descriptions instead of commas, OR escape commas as `\,`.
4. **Always readback-verify written rows** immediately after writing:
   ```powershell
   gsheets readonly read <SHEET_ID> "'yourdomain.com'!A5:I5"
   ```
5. **Permission check (`Error 403`):**
   - Read-only links allow reading but fail on write (`Error 403`). Verify **Editor** access on Row 1 before running batch updates.
