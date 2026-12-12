"""Global CSS: a modern SaaS look on top of Streamlit."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{--primary:#4F46E5;--primary-dark:#4338CA;--accent:#14B8A6;--bg:#F6F7FB;--card:#FFFFFF;
--text:#0F172A;--muted:#64748B;--border:#E2E8F0;--ok:#16A34A;--bad:#DC2626;--warn:#D97706;
--shadow:0 1px 2px rgba(15,23,42,.06),0 8px 24px rgba(15,23,42,.06);}
html,body,[class*="css"],.stApp{font-family:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;}
.stApp{background:var(--bg);}
.block-container{padding-top:2rem;padding-bottom:4rem;max-width:1180px;}
#MainMenu,footer{visibility:hidden;} header[data-testid="stHeader"]{background:transparent;}
h1,h2,h3{letter-spacing:-.02em;color:var(--text);}

/* sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#1E1B4B 0%,#312E81 100%);border-right:none;}
[data-testid="stSidebar"] *{color:#E0E7FF;}
.brand{display:flex;align-items:center;gap:.6rem;margin:.2rem 0 1.2rem;}
.brand .logo{width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,#818CF8,#14B8A6);
 display:flex;align-items:center;justify-content:center;font-size:1.3rem;}
.brand .name{font-weight:800;font-size:1.15rem;color:#fff;line-height:1.1;}
.brand .tag{font-size:.7rem;color:#A5B4FC;}
[data-testid="stSidebar"] div[role="radiogroup"]{gap:.15rem;}
[data-testid="stSidebar"] div[role="radiogroup"] label{padding:.55rem .8rem;border-radius:10px;width:100%;
 cursor:pointer;transition:background .15s;}
[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(255,255,255,.08);}
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:rgba(255,255,255,.16);font-weight:600;}
[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child{display:none;}
.status-pill{display:inline-flex;align-items:center;gap:.4rem;padding:.35rem .7rem;border-radius:999px;
 font-size:.75rem;font-weight:600;background:rgba(255,255,255,.12);}
.dot{width:8px;height:8px;border-radius:50%;display:inline-block;}
.dot.on{background:#34D399;} .dot.off{background:#FBBF24;}

/* hero / cards */
.hero{background:linear-gradient(135deg,#4F46E5 0%,#7C3AED 55%,#14B8A6 130%);color:#fff;border-radius:20px;
 padding:2rem 2.2rem;box-shadow:var(--shadow);margin-bottom:1.4rem;}
.hero h1{color:#fff;margin:0 0 .35rem;font-size:2rem;font-weight:800;}
.hero p{margin:0;color:#E0E7FF;font-size:1.02rem;}
.page-head{margin-bottom:1.2rem;} .page-head h1{margin:0;font-size:1.7rem;font-weight:800;}
.page-head p{margin:.2rem 0 0;color:var(--muted);}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.1rem 1.25rem;
 box-shadow:var(--shadow);margin-bottom:.9rem;}
.card h4{margin:0 0 .25rem;font-size:1rem;} .card p{margin:0;color:var(--muted);font-size:.9rem;}
.stat{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.1rem 1.25rem;box-shadow:var(--shadow);}
.stat .v{font-size:2rem;font-weight:800;color:var(--primary);line-height:1.1;}
.stat .l{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;font-weight:600;}
.stat .h{font-size:.8rem;color:var(--muted);margin-top:.2rem;}
.chip{display:inline-block;padding:.2rem .65rem;border-radius:999px;background:#EEF2FF;color:var(--primary-dark);
 font-size:.76rem;font-weight:600;margin:0 .3rem .3rem 0;}
.chip.ok{background:#DCFCE7;color:#166534;} .chip.warn{background:#FEF3C7;color:#92400E;}
.chip.bad{background:#FEE2E2;color:#991B1B;} .chip.teal{background:#CCFBF1;color:#115E59;}
.doc-row{display:flex;align-items:center;gap:.9rem;}
.doc-icon{width:42px;height:42px;border-radius:12px;display:flex;align-items:center;justify-content:center;
 font-size:1.2rem;background:#EEF2FF;}
.doc-name{font-weight:600;color:var(--text);word-break:break-all;} .doc-meta{font-size:.8rem;color:var(--muted);}
.demo-banner{background:#FFFBEB;border:1px solid #FDE68A;color:#92400E;border-radius:12px;padding:.7rem 1rem;
 margin-bottom:1rem;font-size:.9rem;}
.src{border-left:3px solid var(--primary);background:#F8FAFF;border-radius:8px;padding:.55rem .8rem;margin:.4rem 0;
 font-size:.85rem;color:#334155;}
.src b{color:var(--text);} .src .sc{float:right;color:var(--muted);font-size:.75rem;}
.step{display:flex;gap:1rem;} .step .n{flex:0 0 34px;height:34px;border-radius:50%;background:var(--primary);color:#fff;
 display:flex;align-items:center;justify-content:center;font-weight:700;}
.timeline-step{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:.9rem 1.1rem;
 margin-bottom:.7rem;box-shadow:var(--shadow);}

/* quiz */
.qcard{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:1.4rem 1.6rem;box-shadow:var(--shadow);margin-bottom:1rem;}
.qcard .qn{font-size:.78rem;color:var(--primary);font-weight:700;text-transform:uppercase;letter-spacing:.08em;}
.qcard .qt{font-size:1.2rem;font-weight:600;margin-top:.3rem;color:var(--text);}
.ring{width:150px;height:150px;border-radius:50%;display:flex;align-items:center;justify-content:center;margin:auto;}
.ring .inner{width:112px;height:112px;border-radius:50%;background:#fff;display:flex;flex-direction:column;
 align-items:center;justify-content:center;} .ring .pct{font-size:1.9rem;font-weight:800;color:var(--text);}
.ring .sub{font-size:.7rem;color:var(--muted);}
.answer-ok{background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:.5rem .8rem;margin:.3rem 0;}
.answer-bad{background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;padding:.5rem .8rem;margin:.3rem 0;}

/* widgets */
.stButton>button{border-radius:10px;font-weight:600;border:1px solid var(--border);transition:all .15s;}
.stButton>button:hover{border-color:var(--primary);color:var(--primary);}
.stButton>button[kind="primary"]{background:var(--primary);border-color:var(--primary);color:#fff;}
.stButton>button[kind="primary"]:hover{background:var(--primary-dark);color:#fff;}
[data-testid="stChatMessage"]{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1rem 1.2rem;
 box-shadow:0 1px 2px rgba(15,23,42,.04);}
[data-testid="stFileUploader"] section{border-radius:14px;border:2px dashed #C7D2FE;background:#F8FAFF;}
div[data-baseweb="tab-list"]{gap:.4rem;}
@media (max-width:768px){.hero{padding:1.3rem;} .hero h1{font-size:1.4rem;} .block-container{padding-left:1rem;padding-right:1rem;}}
</style>
"""


def inject_css() -> None:
    import streamlit as st

    st.markdown(CSS, unsafe_allow_html=True)
