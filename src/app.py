# src/app.py
import os, json, base64
import streamlit as st
import pandas as pd

from scoring import (
    load_weights, score_inputs, explain_scores,
    score_quiz_from_answers, blend_scores,
    score_iq_like, future_blurb
)
from visuals import radar_chart, bar_chart, make_wordcloud

# =========================
# CACHED LOADERS
# =========================
@st.cache_data
def load_quiz_spec():
    with open('src/quiz_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

@st.cache_data
def load_iq_spec():
    with open('src/iq_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

weights_df_default = load_weights('src/weights.csv')   # scoring.load_weights has @st.cache_data
QUIZ = load_quiz_spec()
IQ_SPEC = load_iq_spec()

# =========================
# HEADER (centered logo)
# =========================
def centered_logo(path="src/logo.png", width_px=320):
    if not os.path.exists(path):
        st.error(f"Logo not found at {path}")
        return
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    st.markdown(
        f"""
        <div style="display:flex; justify-content:center; align-items:center; width:100%;">
            <img src="data:image/png;base64,{b64}" style="width:{width_px}px;"/>
        </div>
        <hr style="margin:12px 0 24px; border:0; border-top:1px solid #4DA6FF33;">
        """,
        unsafe_allow_html=True
    )

centered_logo("src/logo.png", width_px=320)
st.caption("This app is for entertainment only — not a clinical assessment.")
st.markdown("")

# =========================
# ADVANCED: EDITABLE WEIGHTS
# =========================
st.subheader("Advanced: Adjust Genre → Trait Weights")
with st.expander("Show / Edit Weights"):
    # Start from cached default weights
    if "edited_weights" not in st.session_state:
        st.session_state.edited_weights = weights_df_default.copy()

    edited_df = st.data_editor(
        st.session_state.edited_weights,
        num_rows="dynamic",
        use_container_width=True
    )
    st.session_state.edited_weights = edited_df

# Helper: candidate tags by category
def candidate_tags_by_category(df: pd.DataFrame):
    music_tags = sorted(df.loc[df['category']=='music', 'tag'].astype(str).str.lower().unique())
    movie_tags = sorted(df.loc[df['category']=='movie', 'tag'].astype(str).str.lower().unique())
    return music_tags, movie_tags

music_candidates, movie_candidates = candidate_tags_by_category(st.session_state.edited_weights)

# =========================
# FUZZY MAPPING (free text)
# =========================
def fuzzy_map_text_to_tags(text: str, candidates: list, limit=3, threshold=86):
    """Return a set of best-matching tags using RapidFuzz; fallback to simple rules if not installed."""
    tags = set()
    if not text:
        return tags
    s = text.lower().strip()

    try:
        from rapidfuzz import process, fuzz
        matches = process.extract(s, candidates, scorer=fuzz.WRatio, limit=limit)
        for cand, score, _ in matches:
            if score >= threshold:
                tags.add(cand)
    except Exception:
        # Fallback: tiny keyword heuristics
        if any(k in s for k in ["weeknd","dua","swift","taylor","sheeran","olivia","madonna","rihanna"]):
            tags.add("pop")
        if any(k in s for k in ["metallica","slipknot","megadeth","iron maiden","muse"]):
            tags.add("metal")
        if any(k in s for k in ["mozart","beethoven","bach","chopin"]):
            tags.add("classical")
        if any(k in s for k in ["radiohead","arctic","tame impala","the cure","phoenix"]):
            tags.update(["indie","rock"])
        if any(k in s for k in ["drake","kendrick","eminem"]):
            tags.add("hiphop")
    return tags

# =========================
# SESSION SAVE / LOAD
# =========================
st.subheader("Session")
col_a, col_b = st.columns(2)

with col_a:
    # Build a lightweight session snapshot
    def current_session_snapshot():
        snap = {
            "quiz": {q["id"]: st.session_state.get(f"quiz_{q['id']}") for q in QUIZ},
            "iq":   {q["id"]: st.session_state.get(f"iq_{q['id']}")   for q in IQ_SPEC},
            "music_sel": st.session_state.get("music_sel", []),
            "movie_sel": st.session_state.get("movie_sel", []),
            "song_input": st.session_state.get("song_input", ""),
            "sad_movie":  st.session_state.get("sad_movie", ""),
            "funny_show": st.session_state.get("funny_show", "")
        }
        return snap

    session_json = json.dumps(current_session_snapshot(), indent=2)
    st.download_button(
        "⬇️ Download Session (JSON)",
        data=session_json,
        file_name="personatune_session.json",
        mime="application/json"
    )

with col_b:
    uploaded = st.file_uploader("Upload Session (JSON) to restore", type=["json"])
    if uploaded is not None:
        try:
            data = json.load(uploaded)
            # Restore radios (by label), multi selects, texts
            for q in QUIZ:
                key = f"quiz_{q['id']}"
                st.session_state[key] = data.get("quiz", {}).get(q["id"])
            for q in IQ_SPEC:
                key = f"iq_{q['id']}"
                st.session_state[key] = data.get("iq", {}).get(q["id"])
            st.session_state["music_sel"] = data.get("music_sel", [])
            st.session_state["movie_sel"] = data.get("movie_sel", [])
            st.session_state["song_input"] = data.get("song_input", "")
            st.session_state["sad_movie"]  = data.get("sad_movie", "")
            st.session_state["funny_show"] = data.get("funny_show", "")
            st.success("Session loaded. Scroll to the form — your answers are restored.")
        except Exception as e:
            st.error(f"Failed to load session: {e}")

st.markdown("---")

# =========================
# SINGLE-FLOW FORM (with keys)
# =========================
answers = {}
iq_answers = {}

with st.form("persona_form", clear_on_submit=False):
    st.subheader("Personality Quiz (11 questions)")
    answered = 0
    for q in QUIZ:
        opts = [o['label'] for o in q['options']]
        choice = st.radio(q['text'], options=opts, index=None, key=f"quiz_{q['id']}")
        if choice is not None:
            answered += 1

    st.progress(int(100 * answered / max(1, len(QUIZ))), text=f"Quiz progress: {answered}/{len(QUIZ)} answered")

    st.subheader("Your Favorite Music Genres")
    st.multiselect("Pick your favorite music genres",
        music_candidates,
        key="music_sel"
    )

    st.subheader("Your Favorite Movie Genres")
    st.multiselect("Pick your favorite movie genres",
        movie_candidates,
        key="movie_sel"
    )

    st.subheader("Extra Personal Questions")
    st.text_input("🎵 Last song you listened to on Spotify?", key="song_input")
    st.text_input("🎬 Last movie that made you cry?", key="sad_movie")
    st.text_input("📺 Last TV series that made you laugh?", key="funny_show")

    st.subheader("Mini Attention/Logic Quiz (5 quick questions)")
    for q in IQ_SPEC:
        opts = q['options']
        st.radio(q['text'], options=opts, index=None, key=f"iq_{q['id']}")

    submitted = st.form_submit_button("Analyze")

# Collect answers after submit
def collect_answers_from_state():
    ans = {}
    for q in QUIZ:
        key = f"quiz_{q['id']}"
        label = st.session_state.get(key)
        if label is None:
            continue
        opts = [o['label'] for o in q['options']]
        try:
            ans[q['id']] = opts.index(label)
        except ValueError:
            pass
    return ans

def collect_iq_from_state():
    ans = {}
    for q in IQ_SPEC:
        key = f"iq_{q['id']}"
        label = st.session_state.get(key)
        if label is None:
            continue
        opts = q['options']
        try:
            ans[q['id']] = opts.index(label)
        except ValueError:
            pass
    return ans

# =========================
# ANALYSIS
# =========================
if submitted:
    # Validation: require at least 7 quiz answers
    quiz_min = 7
    answers = collect_answers_from_state()
    iq_answers = collect_iq_from_state()
    if len(answers) < quiz_min:
        st.warning(f"Please answer at least {quiz_min} of {len(QUIZ)} quiz questions.")
        st.stop()

    # Quiz scores
    quiz_scores = score_quiz_from_answers(answers, QUIZ) if answers else None

    # Genres (selected)
    music_sel = [t.lower() for t in st.session_state.get("music_sel", [])]
    movie_sel = [t.lower() for t in st.session_state.get("movie_sel", [])]
    music_tags = set(music_sel)
    movie_tags = set(movie_sel)

    # Free-text → fuzzy tags
    song_input = st.session_state.get("song_input", "")
    sad_movie  = st.session_state.get("sad_movie", "")
    funny_show = st.session_state.get("funny_show", "")

    music_tags |= fuzzy_map_text_to_tags(song_input, music_candidates, limit=3, threshold=86)
    if sad_movie:
        movie_tags |= fuzzy_map_text_to_tags(sad_movie, movie_candidates, limit=3, threshold=86) | {"drama", "romance"}
    if funny_show:
        movie_tags |= fuzzy_map_text_to_tags(funny_show, movie_candidates, limit=3, threshold=86) | {"comedy"}

    inputs = {'music': sorted(list(music_tags)), 'movie': sorted(list(movie_tags))}

    # Score with EDITED weights
    genre_scores = score_inputs(inputs, st.session_state.edited_weights) if (inputs['music'] or inputs['movie']) else None

    # mini attention score
    iq_score = score_iq_like(iq_answers, IQ_SPEC) if iq_answers else 50.0

    # Combine
    if quiz_scores is not None and genre_scores is not None:
        final_scores = blend_scores(quiz_scores, genre_scores, quiz_weight=0.6)
    elif quiz_scores is not None:
        final_scores = quiz_scores
    elif genre_scores is not None:
        final_scores = genre_scores
    else:
        st.warning("Please provide inputs before analyzing.")
        st.stop()

    st.success("Analysis complete.")

    # Charts
    import plotly.graph_objects as go
    c1, c2 = st.columns(2)
    fig_radar = radar_chart(final_scores)
    fig_bar   = bar_chart(final_scores)
    with c1: st.plotly_chart(fig_radar, use_container_width=True)
    with c2: st.plotly_chart(fig_bar, use_container_width=True)

    # Trait explanations
    st.subheader("Summary")
    for k, v in explain_scores(final_scores).items():
        st.write(f"**{k.title()}** — {v}")

    st.info(f"Mini attention/logic score: **{iq_score} / 100** (for fun only)")

    st.subheader("15 Years Later — Fun Forecast")
    st.write(future_blurb(final_scores.to_dict(), iq_score))

    # Word cloud
    if inputs['music'] or inputs['movie']:
        st.subheader("Word Cloud")
        st.image(make_wordcloud(inputs['music'] + inputs['movie']), use_container_width=True)

    # =========================
    # TRAIT CONTRIBUTION BREAKDOWN (Explainability)
    # =========================
    st.subheader("Why did I get this result? (Contribution Breakdown)")
    # Build a combined tag list with weights shown
    def weights_for_tag(tag: str, category: str, df: pd.DataFrame):
        row = df[(df['category']==category) & (df['tag'].str.lower()==tag.lower())]
        if row.empty:
            return None
        r = row.iloc[0]
        return {
            'openness': r['openness'],
            'conscientiousness': r['conscientiousness'],
            'extraversion': r['extraversion'],
            'agreeableness': r['agreeableness'],
            'neuroticism': r['neuroticism'],
        }

    contrib_rows = []
    for t in inputs['music']:
        w = weights_for_tag(t, 'music', st.session_state.edited_weights)
        if w:
            contrib_rows.append({'category':'music','tag':t, **w})
    for t in inputs['movie']:
        w = weights_for_tag(t, 'movie', st.session_state.edited_weights)
        if w:
            contrib_rows.append({'category':'movie','tag':t, **w})

    if contrib_rows:
        contrib_df = pd.DataFrame(contrib_rows)
        # simple "impact" as sum of abs weights
        traits = ['openness','conscientiousness','extraversion','agreeableness','neuroticism']
        contrib_df['impact'] = contrib_df[traits].abs().sum(axis=1)
        contrib_df = contrib_df.sort_values('impact', ascending=False)
        st.dataframe(contrib_df, use_container_width=True)
    else:
        st.caption("No genre tags detected to display contributions.")

    # =========================
    # EXPORT (JSON + PNG charts)
    # =========================
    st.subheader("Export")
    profile = {
        "big_five_scores": final_scores.to_dict(),
        "iq_score": iq_score,
        "inputs": inputs
    }
    st.download_button(
        label="⬇️ Download Profile (JSON)",
        data=json.dumps(profile, indent=2),
        file_name="personatune_profile.json",
        mime="application/json"
    )

    try:
        # requires: pip install kaleido
        radar_png = fig_radar.to_image(format="png", scale=2)
        bar_png   = fig_bar.to_image(format="png", scale=2)
        st.download_button("⬇️ Download Radar Chart (PNG)", radar_png, "radar.png", "image/png")
        st.download_button("⬇️ Download Bar Chart (PNG)",   bar_png,   "bar.png",   "image/png")
    except Exception:
        st.caption("ℹ️ To enable chart downloads, install `kaleido` with `pip install kaleido`.")

    # Optional: append anonymized result locally
    if st.checkbox("Save anonymized result locally (for demo)", value=False):
        import csv, time
        row = {
            "timestamp": int(time.time()),
            **final_scores.to_dict(),
            "iq_score": iq_score,
            "music_tags": ";".join(inputs['music']),
            "movie_tags": ";".join(inputs['movie'])
        }
        header = list(row.keys())
        file_exists = os.path.exists("results.csv")
        with open("results.csv", "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=header)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
        st.success("Saved to results.csv")
