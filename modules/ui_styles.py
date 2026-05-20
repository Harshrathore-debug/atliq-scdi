import streamlit as st

def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
* { font-family: 'Inter', sans-serif !important; }

/* Full dark background */
.stApp { background: #0A0F1E !important; }
.main .block-container { padding-top: 1.5rem !important; max-width: 1400px !important; }

/* All text dark mode */
.stApp, .stApp p, .stApp span, .stApp label, .stApp div { color: #E2E8F0 !important; }
h1, h2, h3, h4 { color: #F1F5F9 !important; }

/* Sidebar */
[data-testid="stSidebar"] { background: #060B16 !important; border-right: 1px solid rgba(13,148,136,0.3) !important; }
[data-testid="stSidebar"] * { color: #CBD5E1 !important; }
[data-testid="stSidebarNav"] a { border-radius: 10px !important; margin: 2px 8px !important; transition: all 0.2s !important; }
[data-testid="stSidebarNav"] a:hover { background: rgba(13,148,136,0.2) !important; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: rgba(13,148,136,0.25) !important; border-left: 3px solid #0D9488 !important; }

/* Metric cards */
[data-testid="metric-container"] { background: #131929 !important; border-radius: 16px !important; border: 1px solid #1E293B !important; box-shadow: 0 4px 20px rgba(0,0,0,0.4) !important; padding: 1.2rem !important; transition: transform 0.2s, box-shadow 0.2s !important; }
[data-testid="metric-container"]:hover { transform: translateY(-4px) !important; box-shadow: 0 8px 30px rgba(0,0,0,0.5) !important; border-color: #0D9488 !important; }
[data-testid="stMetricLabel"] { font-size: 0.72rem !important; font-weight: 700 !important; color: #64748B !important; text-transform: uppercase !important; letter-spacing: .06em !important; }
[data-testid="stMetricValue"] { font-size: 1.9rem !important; font-weight: 800 !important; color: #F1F5F9 !important; }
[data-testid="stMetricDelta"] { font-size: 0.8rem !important; font-weight: 600 !important; }

/* Buttons */
.stButton > button { background: linear-gradient(135deg, #0D9488, #0891B2) !important; color: #FFFFFF !important; border: none !important; border-radius: 12px !important; font-weight: 700 !important; box-shadow: 0 4px 14px rgba(13,148,136,0.35) !important; transition: all 0.2s !important; }
.stButton > button:hover { transform: translateY(-2px) !important; box-shadow: 0 8px 24px rgba(13,148,136,0.5) !important; }

/* Tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] { background: #131929 !important; border-radius: 14px !important; padding: 4px !important; border: 1px solid #1E293B !important; }
[data-testid="stTabs"] [data-baseweb="tab"] { border-radius: 10px !important; font-weight: 600 !important; color: #64748B !important; }
[data-testid="stTabs"] [aria-selected="true"] { background: linear-gradient(135deg, #0D9488, #0891B2) !important; color: #FFFFFF !important; box-shadow: 0 3px 10px rgba(13,148,136,0.3) !important; }

/* Inputs / Selects */
[data-testid="stSelectbox"] > div > div { border-radius: 10px !important; border: 1px solid #1E293B !important; background: #131929 !important; color: #E2E8F0 !important; }
[data-testid="stMultiSelect"] > div > div { border-radius: 10px !important; border: 1px solid #1E293B !important; background: #131929 !important; }
[data-testid="stSelectbox"] * { color: #E2E8F0 !important; }

/* Tables */
[data-testid="stDataFrame"] { border-radius: 14px !important; overflow: hidden !important; border: 1px solid #1E293B !important; }
[data-testid="stDataFrame"] * { color: #E2E8F0 !important; background: #131929 !important; }

/* Expanders */
[data-testid="stExpander"] { border-radius: 14px !important; border: 1px solid #1E293B !important; background: #131929 !important; }
[data-testid="stExpander"] summary { color: #E2E8F0 !important; }
[data-testid="stExpander"] summary:hover { color: #5EEAD4 !important; }

/* Alerts - dark themed with readable text */
div[data-testid="stAlert"] { border-radius: 12px !important; border-left-width: 4px !important; }
div[data-testid="stAlert"][data-baseweb="notification"] { background: #1E293B !important; }
div[data-testid="stAlert"] p { color: #E2E8F0 !important; }
div[data-testid="stAlert"] strong { color: #F1F5F9 !important; }
.stError  { background: rgba(239,68,68,0.12) !important; border-color: #EF4444 !important; }
.stWarning{ background: rgba(245,158,11,0.12) !important; border-color: #F59E0B !important; }
.stInfo   { background: rgba(59,130,246,0.12) !important; border-color: #3B82F6 !important; }
.stSuccess{ background: rgba(16,185,129,0.12) !important; border-color: #10B981 !important; }

/* Plotly charts dark */
.js-plotly-plot .plotly { background: #131929 !important; }

/* Download button */
.stDownloadButton > button { border-radius: 10px !important; border: 2px solid #0D9488 !important; color: #0D9488 !important; background: transparent !important; font-weight: 700 !important; }
.stDownloadButton > button:hover { background: #0D9488 !important; color: #fff !important; }

/* Radio */
[data-testid="stRadio"] label { color: #CBD5E1 !important; }

/* Divider */
hr { border-color: #1E293B !important; margin: 1.5rem 0 !important; }
[data-testid="stCaptionContainer"] p { color: #475569 !important; font-size: 0.75rem !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-thumb { background: #1E293B; border-radius: 3px; }
::-webkit-scrollbar-track { background: #0A0F1E; }
</style>
""", unsafe_allow_html=True)


def page_header(icon, title, subtitle, tag="", c1="#0D1B40", c2="#0A2744", accent="#5EEAD4"):
    tag_html = ""
    if tag:
        tag_html = f'<div style="display:inline-block;background:rgba(13,148,136,0.2);border:1px solid rgba(13,148,136,0.4);border-radius:100px;padding:3px 12px;font-size:0.67rem;font-weight:700;color:{accent};letter-spacing:1.5px;text-transform:uppercase;margin-bottom:0.8rem;">{tag}</div>'
    st.markdown(f"""
<div style="background:linear-gradient(135deg,{c1},{c2});border-radius:20px;padding:2rem 2.5rem;margin-bottom:1.5rem;position:relative;overflow:hidden;border:1px solid #1E293B;">
<div style="position:absolute;top:-40px;right:-30px;width:200px;height:200px;background:radial-gradient(circle,rgba(13,148,136,0.2),transparent 65%);border-radius:50%;pointer-events:none;"></div>
<div style="position:absolute;inset:0;opacity:0.03;pointer-events:none;background-image:radial-gradient(circle,#fff 1px,transparent 1px);background-size:22px 22px;"></div>
<div style="position:relative;z-index:2;">
{tag_html}
<h1 style="color:#FFFFFF;font-size:1.9rem;font-weight:900;margin:0 0 0.3rem;letter-spacing:-0.5px;">{icon} {title}</h1>
<p style="color:rgba(255,255,255,0.4);margin:0;font-size:0.85rem;">{subtitle}</p>
</div></div>""", unsafe_allow_html=True)


def made_by_footer():
    st.markdown("""
<div style="margin-top:2rem;padding:1.3rem 1.8rem;background:#131929;border:1px solid #1E293B;border-radius:16px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:1rem;">
<div>
<div style="font-size:0.62rem;font-weight:700;color:#475569;letter-spacing:2px;text-transform:uppercase;margin-bottom:0.2rem;">Built by</div>
<div style="font-size:1.1rem;font-weight:900;color:#F1F5F9;">Harsh Rathore</div>
<div style="font-size:0.73rem;color:#64748B;">B.Tech · BITS Pilani</div>
</div>
<div style="display:flex;gap:6px;flex-wrap:wrap;">
<span style="background:rgba(13,148,136,0.15);border:1px solid rgba(13,148,136,0.3);color:#5EEAD4;padding:3px 10px;border-radius:100px;font-size:0.7rem;font-weight:700;">Python</span>
<span style="background:rgba(13,148,136,0.15);border:1px solid rgba(13,148,136,0.3);color:#5EEAD4;padding:3px 10px;border-radius:100px;font-size:0.7rem;font-weight:700;">Streamlit</span>
<span style="background:rgba(13,148,136,0.15);border:1px solid rgba(13,148,136,0.3);color:#5EEAD4;padding:3px 10px;border-radius:100px;font-size:0.7rem;font-weight:700;">Prophet</span>
<span style="background:rgba(13,148,136,0.15);border:1px solid rgba(13,148,136,0.3);color:#5EEAD4;padding:3px 10px;border-radius:100px;font-size:0.7rem;font-weight:700;">Plotly</span>
<span style="background:rgba(13,148,136,0.15);border:1px solid rgba(13,148,136,0.3);color:#5EEAD4;padding:3px 10px;border-radius:100px;font-size:0.7rem;font-weight:700;">AtliQ Mart Dataset</span>
</div>
</div>""", unsafe_allow_html=True)
