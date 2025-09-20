import pandas as pd
import numpy as np
import json

OCEAN = ['openness','conscientiousness','extraversion','agreeableness','neuroticism']

def load_weights(path: str) -> pd.DataFrame:
    return pd.read_csv(path)

def score_inputs(items: dict, weights: pd.DataFrame) -> pd.Series:
    '''
    items: {'music': ['jazz','pop'], 'movie': ['drama']}
    returns normalized OCEAN scores (0-100)
    '''
    rows = []
    for category, tags in items.items():
        for t in tags:
            m = weights[(weights['category']==category) &
                        (weights['tag'].str.lower()==t.lower())]
            if not m.empty:
                rows.append(m[OCEAN].iloc[0].values)
    if not rows:
        return pd.Series({k:50.0 for k in OCEAN})  # neutral baseline
    mat = np.vstack(rows)
    raw = mat.mean(axis=0)
    # normalize 0–100
    norm = 100*(raw - raw.min())/(raw.max()-raw.min() + 1e-9)
    return pd.Series({k:v for k,v in zip(OCEAN, norm)})

def explain_scores(scores: pd.Series) -> dict:
    desc = {}
    if scores['openness']>70:
        desc['openness'] = 'High openness: curious, creative, enjoys new experiences.'
    elif scores['openness']<30:
        desc['openness'] = 'Lower openness: prefers the familiar and practical.'
    else:
        desc['openness'] = 'Moderate openness: balances novelty with practicality.'
    # kısa tutuyoruz; diğer trait'leri rapor aşamasında genişletiriz
    return desc

def score_quiz_from_answers(answers: dict, quiz_spec: list) -> pd.Series:
    """
    answers: {'q1': 0, 'q2': 2, ...} (option index)
    quiz_spec: loaded JSON (list of questions with options/deltas)
    Returns OCEAN scores in 0–100.
    """
    OCEAN = ['openness','conscientiousness','extraversion','agreeableness','neuroticism']
    agg = {k: 0.0 for k in OCEAN}
    max_per_q = 0.4  # our design range
    q_count = 0

    for q in quiz_spec:
        qid = q["id"]
        if qid in answers:
            idx = answers[qid]
            if 0 <= idx < len(q["options"]):
                deltas = q["options"][idx]["deltas"]
                for k, v in deltas.items():
                    if k in agg:
                        agg[k] += float(v)
                q_count += 1

    # map sum of deltas to 0–100 (baseline 50, span defined by max range)
    # worst = -q_count*max_per_q, best = +q_count*max_per_q
    scores = {}
    for k in OCEAN:
        v = agg[k]
        denom = (q_count * max_per_q) if q_count > 0 else 1.0
        # map [-denom, +denom] -> [0,100]
        scores[k] = 50 + (v / (denom + 1e-9)) * 50
        scores[k] = float(np.clip(scores[k], 0, 100))
    return pd.Series(scores)

def blend_scores(quiz_scores: pd.Series, genre_scores: pd.Series | None, quiz_weight: float = 0.6) -> pd.Series:
    """
    Weighted blend of quiz and genre scores. quiz_weight in [0,1].
    If genre_scores is None, returns quiz_scores.
    """
    if genre_scores is None:
        return quiz_scores
    w = float(np.clip(quiz_weight, 0.0, 1.0))
    out = {}
    for k in quiz_scores.index:
        out[k] = w * quiz_scores[k] + (1 - w) * genre_scores[k]
    return pd.Series(out)
    # --- Mini attention/logic quiz scoring (0-100) ---
def score_iq_like(answers: dict, spec: list) -> float:
    """
    answers: {'iq1': 0, 'iq2': 2, ...}  (option index)
    spec: loaded iq_data.json (list)
    returns 0-100
    """
    if not spec:
        return 50.0
    correct = 0
    total = 0
    for q in spec:
        qid = q["id"]
        if qid in answers and isinstance(answers[qid], int):
            total += 1
            if answers[qid] == int(q["answer_index"]):
                correct += 1
    if total == 0:
        return 50.0
    return round(100.0 * correct / total, 1)

# --- Fun “15 years later” blurb ---
def future_blurb(bigfive: dict, iq_score: float) -> str:
    o = bigfive.get('openness', 50)
    c = bigfive.get('conscientiousness', 50)
    e = bigfive.get('extraversion', 50)
    a = bigfive.get('agreeableness', 50)
    n = bigfive.get('neuroticism', 50)

    lines = []
    if o > 70 and c >= 50:
        lines.append("Fifteen years later: a creative mind who also finishes what they start.")
    elif o > 70 and c < 50:
        lines.append("Fifteen years later: ideas overflow, calendars struggle—but inspiration hits hard.")
    elif c > 70:
        lines.append("Fifteen years later: the planning ninja—time and tasks bend to your will.")
    elif e > 70:
        lines.append("Fifteen years later: big crowds, big stages, social projects—spotlight’s on you.")
    else:
        lines.append("Fifteen years later: quiet power, steady flow, reliable impact.")

    if iq_score >= 80:
        lines.append("Your quick logic streak shines—you’ll be the one convincing rooms with two lines of math.")
    elif iq_score <= 40:
        lines.append("You didn’t sweat the trick questions—yet intuition still gets you far 😄")
    else:
        lines.append("Balanced logic: a healthy blend of speed and accuracy.")

    if n < 40 and a >= 60:
        lines.append("Emotionally steady with warm connections—that version of you stands out.")
    elif n > 70:
        lines.append("Intensity remains—but you’ve turned it into a creative engine.")

    return " ".join(lines)

# --- Mini attention/logic quiz scoring (0-100) ---
def score_iq_like(answers: dict, spec: list) -> float:
    """
    answers: {'iq1': 0, 'iq2': 2, ...}  (option index)
    spec: loaded iq_data.json (list)
    returns 0-100
    """
    if not spec:
        return 50.0
    correct = 0
    total = 0
    for q in spec:
        qid = q["id"]
        if qid in answers and isinstance(answers[qid], int):
            total += 1
            if answers[qid] == int(q["answer_index"]):
                correct += 1
    if total == 0:
        return 50.0
    return round(100.0 * correct / total, 1)


# --- Fun “15 years later” blurb ---
def future_blurb(bigfive: dict, iq_score: float) -> str:
    o = bigfive.get('openness', 50)
    c = bigfive.get('conscientiousness', 50)
    e = bigfive.get('extraversion', 50)
    a = bigfive.get('agreeableness', 50)
    n = bigfive.get('neuroticism', 50)

    lines = []
    if o > 70 and c >= 50:
        lines.append("Fifteen years later: a creative mind who also finishes what they start.")
    elif o > 70 and c < 50:
        lines.append("Fifteen years later: ideas overflow, calendars struggle—but inspiration hits hard.")
    elif c > 70:
        lines.append("Fifteen years later: the planning ninja—time and tasks bend to your will.")
    elif e > 70:
        lines.append("Fifteen years later: big crowds, big stages, social projects—spotlight’s on you.")
    else:
        lines.append("Fifteen years later: quiet power, steady flow, reliable impact.")

    if iq_score >= 80:
        lines.append("Your quick logic streak shines—you’ll be the one convincing rooms with two lines of math.")
    elif iq_score <= 40:
        lines.append("You didn’t sweat the trick questions—yet intuition still gets you far 😄")
    else:
        lines.append("Balanced logic: a healthy blend of speed and accuracy.")

    if n < 40 and a >= 60:
        lines.append("Emotionally steady with warm connections—that version of you stands out.")
    elif n > 70:
        lines.append("Intensity remains—but you’ve turned it into a creative engine.")

    return " ".join(lines)
