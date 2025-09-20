import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud

OCEAN = ['openness','conscientiousness','extraversion','agreeableness','neuroticism']

def radar_chart(scores):
    categories = OCEAN + [OCEAN[0]]
    values = [scores[c] for c in OCEAN] + [scores[OCEAN[0]]]
    fig = go.Figure(data=go.Scatterpolar(r=values, theta=categories, fill='toself', name='Personality'))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100])), showlegend=False,
                      title='Big Five Radar')
    return fig

def bar_chart(scores):
    data = {'trait': OCEAN, 'score': [scores[c] for c in OCEAN]}
    fig = px.bar(data, x='trait', y='score', title='Trait Scores (0–100)')
    return fig

def make_wordcloud(words):
    txt = ' '.join(words) if words else 'music film art cinema pop rock jazz classical drama scifi'
    wc = WordCloud(width=800, height=300).generate(txt)
    return wc.to_image()
