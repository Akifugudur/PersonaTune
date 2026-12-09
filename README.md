# PersonaTune

A small Streamlit app that guesses your Big Five personality profile from a short quiz and your taste in music and films. It is a fun side project, not a psychological test.

## How it works

1. **Quiz** – 11 multiple-choice questions. Each answer nudges one or more of the five traits (openness, conscientiousness, extraversion, agreeableness, neuroticism). The sums are mapped to a 0–100 scale around a neutral 50.
2. **Taste** – you pick favourite music and film genres. You can also name the last song you played, a film that made you cry and a series that made you laugh. Free text is matched to known genres with fuzzy string matching (RapidFuzz).
3. **Genre weights** – `src/weights.csv` gives each genre (6 music, 7 film) a weight per trait. The weights can be edited in the app, and the result updates with them.
4. **Blend** – quiz scores count 60 %, genre scores 40 %.

The result page shows a radar and a bar chart, a short summary, a word cloud of your genres and a table of which genres pushed which traits. A five-question logic quiz adds a light-hearted "15 years later" text.

Answers can be saved to and restored from a JSON file. Profiles and charts can be downloaded as JSON and PNG.

## Run it

Requires Python 3.10+.

```bash
pip install -r requirements.txt
streamlit run src/app.py
```

Run the command from the repository root, since the app loads its data from `src/`.

## Project structure

```
src/
├── app.py            Streamlit UI, input handling, export
├── scoring.py        quiz, genre and logic-quiz scoring
├── visuals.py        Plotly charts and word cloud
├── quiz_data.json    personality questions and their trait effects
├── iq_data.json      logic questions
└── weights.csv       genre → trait weights
```

## Tech stack

Python, Streamlit, pandas, NumPy, Plotly, RapidFuzz, WordCloud.
