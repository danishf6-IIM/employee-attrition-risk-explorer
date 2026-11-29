# Employee Attrition Risk Explorer - Google Apps Script

This package is a self-contained Apps Script web app. The browser performs the Random Forest prediction; Apps Script does not execute Python or send profile data to an external service.

## Build The Model Asset

From `employee_attrition_prediction/`:

```bash
.venv/bin/python train.py
.venv/bin/python export_apps_script_model.py
```

This creates `employee-attrition-random-forest.json` and `Model.html` in this directory. `Model.html` embeds the browser-safe model in the Apps Script project; no Google Drive upload or Drive authorization is required.

## Deploy

1. Create a standalone Apps Script project at https://script.google.com.
2. Add `Code.gs`, `Index.html`, and `appsscript.json` from this directory.
3. Deploy as a web app. Set **Execute as** to **Me**.
4. Choose the intended access level, such as **Anyone with Google account** or **Anyone in your organization**.
5. The browser loads the embedded model and scores profiles locally.

## Security And Responsible Use

- The model is a course demonstration trained on IBM's synthetic sample dataset.
- Risk bands are Critical (75%+), High (50-74.9%), Medium (25-49.9%), and Low (below 25%).
- The UI sends input nowhere except the browser; scoring happens locally after the browser loads the embedded model.
- Do not use it for hiring, firing, compensation, promotion, or any automated employment decision.
- Restrict the web app audience and do not collect or store identifiable employee data.
