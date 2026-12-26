# PocketTrack

PocketTrack is a small expense tracker. Add a purchase such as `₹300 for drinks`, and the app suggests a spending category. You can change the category, review your weekly spending, set a budget, and export expenses as a CSV file.

I submitted PocketTrack as my final project for the IBM SkillsBuild × BharatCares 3-Week Winter Training Program 2026.

## Run the app

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Run:

   ```bash
   python app.py
   ```

4. Open [http://127.0.0.1:8765](http://127.0.0.1:8765) in your browser if it does not open automatically.
5. To stop the app, return to the terminal and press `Ctrl+C`.

PocketTrack uses only Python's standard library, so no package installation is needed. The entries you add are saved in this browser on this device. **Try demo** shows sample expenses separately from your own entries; demo entries reset when the page reloads.

## How the category suggestion works

The app uses a simple machine-learning model called **Multinomial Naive Bayes**. It learns which words appear in each category from the training rows in `expenses.csv`, then uses the words in a new description to suggest a category. You can select a category yourself if the suggestion is wrong. The model returns **Other** when it has no useful known words to classify.

The CSV contains expense descriptions, category labels, and a `train` or `test` split. Test rows are kept separate from training so the model can be evaluated on examples it did not learn from.

To run that evaluation, use:

```bash
python app.py --evaluate
```

The command prints how many test examples were classified correctly and the accuracy. Results depend on the examples in the dataset; a suggestion may be wrong, so check it before saving.

## Main features

- Add expenses using an amount and a short description.
- Get an automatic category suggestion or choose one manually.
- View weekly totals, budget progress, daily allowance, and spending by category.
- Edit or delete an expense and filter expenses by category.
- Export expense records to CSV.

## Project files

- `app.py` — web app, expense form, dashboard, and classifier.
- `expenses.csv` — labeled examples used to train and evaluate the classifier.
- `requirements.txt` — notes that Python 3.10+ is required and there are no extra packages.
- `Project_Report.pdf` — project report and screenshots.

## Privacy note

The app runs on your computer at `127.0.0.1`. Your personal expense entries are stored in your browser on that device. Do not use **Clear site data** in the browser unless you are okay with removing those saved entries.

