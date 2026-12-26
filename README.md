# PocketTrack

**A weekly expense tracker for students that suggests a category as you type.**

*How much can I spend each day for the rest of the week?* Enter `₹80 for lunch`, confirm the suggested **Food** category and save. The dashboard updates your remaining budget, daily allowance and spending breakdown.

I submitted PocketTrack as my final project for the **IBM SkillsBuild × BharatCares 3-Week Winter Training Program 2026**.

[Project report (PDF)](Project_Report.pdf) · [Source code](app.py) · [Training and test data](expenses.csv)

![PocketTrack dashboard with a ₹2,500 weekly budget, ₹1,504 spent and a Food suggestion for lunch](docs/dashboard.png)

## Try it locally

You need **Python 3.10+** and a browser. The app uses only the Python standard library.

```bash
git clone https://github.com/Kushal-Gajjar/PocketTrack.git
cd PocketTrack
python app.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/) if the browser doesn’t open automatically. Select **Try demo** to explore nine sample expenses separately from your own records.

**Try the lunch example.** Enter `₹80 for lunch` and select **Add expense**. Food spending rises from ₹520 to ₹600, leaving **₹916** of the ₹2,500 weekly budget. Change the category to see how the breakdown changes while the total stays the same.

Reloading resets the demo. Press `Ctrl+C` in the terminal to stop the server.

## How it works

- **Expense entry.** JavaScript separates the amount from the description. A local Python server receives the description at `/predict` and returns a suggested category. You can override it before or after saving.
- **Classification.** PocketTrack implements Multinomial Naive Bayes in Python. The classifier normalizes common spelling variants, removes filler words and scores categories using log probabilities and add-one smoothing. If it recognizes no words, it returns **Other**.
- **Budgeting.** For the current week, the dashboard divides the remaining budget by the days left, including today. You can review past weeks, filter by category and export records to CSV.

## Model evaluation

The [project report](Project_Report.pdf) records **50 correct predictions out of 64 (78.1%)** on the bundled test split.

| Dataset | Training | Test |
| --- | ---: | ---: |
| Per category | 100 | 8 |
| All 8 categories | 800 | 64 |

The 864 examples are synthetic. The test rows were excluded from training but reused during development, so the score is a development benchmark. Accuracy on real student purchases is unknown.

To reproduce the evaluation and see the misclassified descriptions, run this command from the project folder.

```bash
python app.py --evaluate
```

## Data and privacy

The server listens on `127.0.0.1`. Personal expenses and budget settings stay in the current browser’s local storage. Clearing site data removes them. Export a CSV first if you want to keep a copy of your expenses.

The bundled `expenses.csv` contains labeled examples for the classifier. Your personal entries stay separate from that dataset.
