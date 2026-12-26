# RebateDesk

A Python customer assistant for B2B volume rebates. Ask how much a customer has earned, inspect the invoice and refund history, simulate another order or download a PDF achievement statement.

[Sample PDF statement](docs/Atlas_statement.pdf) · [Mobile view](docs/mobile.png) · [IBM setup](docs/IBM_SETUP.md) · [Validation notes](docs/VALIDATION.md)

![RebateDesk showing a customer’s path to Gold](docs/dashboard.png)

## Run on Windows

1. Install Python 3.11 or 3.12 if needed. Extract the entire ZIP into a writable folder.
2. Open the extracted folder and double-click **Start_Windows.bat**. The first run creates a local virtual environment and downloads the four direct dependencies and their dependencies. Keep the console open.
3. Open [the dashboard](http://127.0.0.1:8000/) if your browser does not open automatically. Stop with Ctrl+C. No cloud account or database installation is required for the default mode.

For a manual start, open PowerShell in the folder containing this README and run these commands. You do not need to activate the environment or change your execution policy.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launch.py
```

If you only have Python 3.12, substitute `py -3.12` in the first line. If the launcher is unavailable, use `python` after checking `python --version`. On macOS or Linux use `python3 -m venv .venv` followed by `.venv/bin/python -m pip install -r requirements.txt` and `.venv/bin/python launch.py`.

The page is served by FastAPI. Opening the HTML file directly will not start the application. If port 8000 is in use, set `$env:REBATE_PORT = '8001'` in PowerShell before launching and use the new port. The optional Swagger UI at [/docs](http://127.0.0.1:8000/docs) uses CDN assets. All core demo features work locally after dependency installation.

## Two-minute demonstration

1. Select **Atlas Traders**. Open **View purchase ledger**. Four invoices total ₹4,00,000. A refund of ₹20,000 leaves ₹3,80,000 in eligible net purchases. The Silver rate is 3%, so the current estimated rebate is ₹11,400.
2. Ask **How much more to reach the next tier?** The missing amount is ₹1,20,000. Choose **Open simulator**. The new total would be ₹5,00,000. Gold pays 5% on all eligible purchases, so the projected rebate is ₹25,000. The increase is ₹13,600.
3. Enter 119999 in the purchase field. The projected total is ₹4,99,999, one rupee below Gold. The rate remains 3% and the rebate is ₹14,999.97. Enter 120000 to see the threshold effect. The main balance stays unchanged.
4. Ask **What is my settlement status?** The current quarter is open. The previous quarter has a fictional credit note. Ask **Can I download my achievement statement?** and click the PDF button. It records the actual demo ledger, never the simulation.
5. Switch to **Cedar Retail** to demonstrate the top tier, then **Nova Supplies** for a customer below the first threshold. Changing the customer clears previous messages and resets the simulator.

| Demo account | Eligible purchases | Tier | Estimated rebate |
| --- | ---: | --- | ---: |
| Atlas Traders | ₹3,80,000 | Silver | ₹11,400 |
| Cedar Retail | ₹5,90,000 | Gold | ₹29,500 |
| Nova Supplies | ₹85,000 | Base | ₹0 |

## How it works

- **Interface.** HTML, CSS and JavaScript display a responsive chat, ledger, purchase simulator and download link. See the [phone layout](docs/mobile.png).
- **Question handling.** The local model learns from 127 sample questions in `data/intents.csv`. It assigns weights to words and three-character sequences using term frequency and inverse document frequency (TF-IDF). It compares the question with each training example using cosine similarity. A low score or close tie returns help. The seven labels cover balance, next tier, formula, transaction ledger, settlement, statement and simulation. This is a small example-based classifier. It does not generate free-form answers or remember prior turns.
- **Optional IBM mode.** [IBM setup and live check](docs/IBM_SETUP.md) explains how to import the CSV, configure action responses, supply credentials and verify real replies. The connector sends question text to watsonx Assistant v2 and accepts only an expected label. Unknown replies and service errors trigger a visible local fallback. No real IBM service was contacted during development.
- **Business logic.** Python reads a fresh in-memory SQLite snapshot for each request. Net eligible spend equals invoices minus refunds, floored at zero. Bronze starts at ₹1,00,000 (2%), Silver at ₹2,50,000 (3%) and Gold at ₹5,00,000 (5%). The full balance earns the highest qualifying rate. Values use integer paise. The final rebate rounds half up to the nearest paisa. No model decides how much to pay.
- **Statements.** ReportLab creates a one-page PDF from the same customer snapshot as the chat. The report layout is designed for this small fixture of up to five entries per customer.
- **Data and scope.** The fictional ledger covers 1 October through 25 December 2026. Q4 ends on 31 December. Prior settlement details are sample records. The dates and values are fixed for a repeatable demo.

## API examples

Replace `atlas` with `cedar` or `nova`. The API returns monetary fields in paise, while the UI displays rupees. ₹1,20,000 is 12000000 paise.

| Method | Path | Result |
| --- | --- | --- |
| GET | /api/customers | Demo accounts and selected mode |
| GET | /api/customers/atlas | Current balance, entries, tier and next target |
| GET | /api/customers/atlas/projection?extra=12000000 | Non-persistent estimate |
| POST | /api/customers/atlas/chat | JSON question in, response and action out |
| GET | /api/customers/atlas/statement.pdf | Downloadable statement |

With the server running, open another PowerShell window and run the following request.

```powershell
$body = @{question='What if I spend 120000?'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/api/customers/atlas/chat' -ContentType 'application/json' -Body $body
```

## Tests

From the project folder, run `.\.venv\Scripts\python.exe -m unittest discover -v` on Windows or `.venv/bin/python -m unittest discover -v` on Linux/macOS. The 32 tests exercise tier boundaries, refunds, formatting, negative values, projected purchases, API validation, PDF responses, local classification and mocked IBM calls. The optional direct smoke test is separate. Run `python evaluate.py` in the project environment to reproduce the offline classifier evaluation.

## Limitations and next steps

This is a read-only portfolio demo inspired by ERP rebate management. It has no connection to a company database, Odoo instance or payment system. Its account selector deliberately exposes all three fictional customers. Use it locally with fictional data only. A production version would need authentication, server-side account authorization, an audited data adapter, configurable agreements and reporting periods, paginated statements, monitoring and a larger independent evaluation of customer questions. Avoid sharing company source code, confidential records or cloud credentials.

The IBM path needs a configured Assistant service. On Windows, follow the [action setup guide](docs/IBM_SETUP.md) and then run **Connect_IBM.bat**. The regular Windows launcher always uses local mode.
