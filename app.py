from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import analysis as a
import reports
import hashlib

notes, tables, figures = [], [], []
def explain(message):
    notes.append(message)
    st.text(message)

def diagnostic(*frames):
    with st.expander('가정 검토 · 검정 결과와 읽는 법'):
        table('가정 검토',pd.concat(frames,ignore_index=True))
        st.caption('Shapiro-Wilk는 정규성, Levene과 Breusch-Pagan은 등분산성을 확인합니다. p가 0.05 미만이면 가정 위반을 의심합니다. 표본이 작으면 검정력이 낮습니다. 잔차 그래프와 연구 설계도 살펴보세요.')
        st.caption('표본의 독립성은 자료 수집 방법으로 판단합니다. 잔차 검정은 진단 참고용입니다.')
    checks = tables[-1][1]
    for target, test, _, prob, _ in checks.loc[checks.p < .05].itertuples(index=False,name=None):
        assumption = '정규성' if test == 'Shapiro-Wilk' else '등분산성'
        explain(f'{target} · {assumption} 가정 위반이 의심됩니다. {test} 검정에서 {ptext(prob)}입니다. 분포와 이상값을 확인하세요.')


from html import escape
from io import BytesIO

st.set_page_config(page_title='StatLab 3.0 · 통계 실습실',page_icon='📊',layout='wide')
names=['기초통계','단순회귀','다중회귀','일원분산분석','이원분산분석','매개효과','조절효과','피어슨 상관분석','스피어만 상관분석','독립표본 t검정','대응표본 t검정','신뢰도 분석']
groups=['','회귀','회귀','분산분석','분산분석','','','상관','상관','평균 비교','평균 비교','']
methods=[f'{g}  ·  {n}' if g else n for g,n in zip(groups,names)]
questions=['분포와 빈도를 알고 싶어요','X 하나로 Y를 예측하고 싶어요','여러 변수를 함께 고려해 예측하고 싶어요','여러 집단의 평균을 비교하고 싶어요','두 요인의 상호작용을 살펴보고 싶어요','X와 Y의 관계를 M이 매개하나요?','W에 따라 X의 기울기가 달라지나요?','숫자 변수 사이의 직선 관계를 보고 싶어요','순위가 함께 변하는지 확인하고 싶어요','서로 다른 두 집단의 평균을 비교하고 싶어요','같은 사람의 사전·사후 값을 비교하고 싶어요','설문 문항의 내적 일관성을 알고 싶어요']
ss=st.session_state
ss.setdefault('screen','홈')
ss.setdefault('chosen',0)
def go(target,idx=None):
    ss.screen=target
    if idx is not None:
        ss.chosen=idx
        ss.method=methods[idx]
def switch():
    ss.chosen=methods.index(ss.method)
def choose():
    go('분석',questions.index(ss.goal))
def reset_data():
    ss.pop('upload',None)
    ss.pop('dataframe',None)
    ss.pop('dataset',None)
    ss.pop('last',None)
    ss.pop('report_source',None)
    ss.pop('bundle',None)
    ss.pop('data_error',None)
def upload_data():
    f=ss.get('upload')
    reset_data()
    if f is None: return
    try:
        buf=BytesIO(f.getvalue())
        if f.name.lower().endswith('.csv'):
            try: data=pd.read_csv(buf)
            except UnicodeDecodeError:
                buf.seek(0)
                data=pd.read_csv(buf,encoding='cp949')
        else:
            data=pd.read_excel(buf)
        data.columns=data.columns.astype(str).str.strip()
        if len(data)>50000 or len(data.columns)>100:
            ss.data_error='한 번에 5만 행, 100열 이하로 나누어 주세요.'
            return
        if data.empty or not data.columns.is_unique or any(not x for x in data.columns):
            raise ValueError()
        ss.dataframe=data.replace([np.inf,-np.inf],np.nan)
        ss.dataset=f.name
    except Exception:
        ss.data_error='파일을 열 수 없습니다. 열 이름과 파일 형식을 확인하세요. 현재 기준 데이터를 사용합니다.'


sample=Path(__file__).with_name('sample.xlsx')
if 'dataframe' not in ss: ss.dataframe=pd.read_excel(sample)
df=ss.dataframe
cols=list(df)
num=df.select_dtypes('number').columns.tolist()
dataset=ss.get('dataset','기준 데이터')
teal='#008876'
page=ss.screen
st.markdown("""<style>
.stApp{background:#f4f7fb;color:#122e48}
[data-testid=stHeader]{background:transparent;height:2.5rem}
.block-container{max-width:1020px!important;padding:3rem 1.15rem 8rem}
[data-testid=stMainBlockContainer] [data-testid=stVerticalBlock]{gap:.82rem}
h2,h3{letter-spacing:-.7px!important}
.brand{display:flex;align-items:center;gap:10px;font:800 23px Arial;color:#102f4a}
.brand svg{width:34px;height:34px}.brand small{font-size:12px;background:#daf4ed;color:#006b60;padding:4px 7px;border-radius:7px}
.brand span{margin-left:auto;font-size:14px;color:#486078;letter-spacing:-.4px}
.hero{margin-bottom:13px;overflow:hidden;position:relative;border-radius:22px;background:linear-gradient(115deg,#102d4c,#184c6a 72%,#11695f);padding:29px 32px;color:#fff}
.hero svg{position:absolute;right:1%;height:96%;width:44%;top:4%}
.hero label{color:#7bebca;letter-spacing:2px;font-weight:bold;font-size:12px}
.hero strong{display:block;color:white;font-size:clamp(23px,3vw,33px);letter-spacing:-1.5px;line-height:1.45;margin:6px 0}
.hero div{font-size:14px;color:#d8f1f7}
.section{font-size:20px;letter-spacing:-.7px;font-weight:750;margin-top:5px}
.section small{color:#597082;font-size:13px;float:right;line-height:31px;font-weight:500}
.st-key-dock{position:fixed!important;bottom:12px;left:50%;transform:translateX(-50%);z-index:991;background:white;border:1px solid #dae4ec;box-shadow:0 5px 26px #0a294e22;border-radius:20px;width:min(620px,95vw)!important;padding:6px 8px calc(6px + env(safe-area-inset-bottom))!important}
:is(.st-key-dock,.st-key-grid,.st-key-actions) [data-testid=stHorizontalBlock]{display:grid!important;gap:12px!important;grid-template-columns:repeat(4,minmax(0,1fr))}
.st-key-actions [data-testid=stHorizontalBlock]{grid-template-columns:1fr 1fr!important}
.st-key-dock [data-testid=stHorizontalBlock]{grid-template-columns:repeat(5,minmax(0,1fr))!important;gap:3px!important}
:is(.st-key-dock,.st-key-grid,.st-key-actions) [data-testid=stColumn]{width:100%!important;min-width:0!important}
.st-key-dock button{display:flex;flex-direction:column;gap:3px;min-height:54px!important;padding:4px!important;border:0;border-radius:13px;box-shadow:none!important;color:#526479;background:white}
.st-key-dock button p{font-size:12px!important;font-weight:650}
.st-key-dock button[kind=primary]{background:#e3f7f1;color:#006e61}
.st-key-actions button{min-height:49px!important;border-radius:13px;border-color:#d9e3ed}
.st-key-actions button p{font-weight:650;font-size:15px}
.st-key-grid button{flex-direction:column;justify-content:center;align-items:flex-start;gap:10px;border:1px solid #dbe5ef;background:white;border-radius:17px;min-height:146px;padding:17px 19px;box-shadow:0 3px 7px #19344b05;transition:transform .15s}
.st-key-grid button:hover{transform:translateY(-2px);border-color:#13a990;box-shadow:0 5px 18px #12426110}
.st-key-grid button p{text-align:left;font-size:13px;color:#556b82;line-height:1.65;letter-spacing:-.35px}
.st-key-grid button strong{font-size:18px;color:#122d46}
.st-key-grid button [data-testid=stIconMaterial]{font-size:23px;background:#dcf6ee;color:#007869;border-radius:12px;padding:9px}
.st-key-grid [data-testid=stColumn]:is(:nth-child(2),:nth-child(3),:nth-child(6)) button [data-testid=stIconMaterial]{background:#e6efff;color:#2966bd}
.st-key-grid [data-testid=stColumn]:is(:nth-child(4),:nth-child(7),:nth-child(8)) button [data-testid=stIconMaterial]{background:#f0ebff;color:#7047bb}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.cards div{background:white;border:1px solid #dae5ee;padding:14px;border-radius:13px;color:#44647a;font-size:14px}
.cards b{display:block;font-size:clamp(16px,3vw,26px);color:#006e61;overflow-wrap:anywhere}
[data-testid=stExpander], [data-testid=stForm]{background:white;border-radius:14px}
[data-testid=stMain]{scroll-padding-bottom:calc(112px + env(safe-area-inset-bottom))}
.block-container{padding-bottom:calc(128px + env(safe-area-inset-bottom))!important}
.takeaway{background:#e3f6f1;color:#11483f;border-left:4px solid #008876;border-radius:10px;padding:13px 16px;line-height:1.6;overflow-wrap:anywhere;word-break:keep-all}
.takeaway b{display:block;color:#006659;font-size:13px;margin-bottom:3px}
@media(min-width:950px){
.st-key-grid button p:after{display:block;margin-top:6px;color:#007368;font-weight:550}
.st-key-tool0 button p:after{content:"어디에 값이 몰려 있나요?"}
.st-key-tool1 button p:after{content:"무엇이 점수를 예측하나요?"}
.st-key-tool3 button p:after{content:"집단별 평균이 다른가요?"}
.st-key-tool7 button p:after{content:"두 값이 함께 변하나요?"}
.st-key-tool9 button p:after{content:"전후 차이가 있나요?"}
.st-key-tool11 button p:after{content:"문항들이 일관적인가요?"}
.st-key-tool5 button p:after{content:"어떤 경로로 연결되나요?"}
.st-key-tool6 button p:after{content:"조건별로 기울기가 다른가요?"}
}
@media(max-width:735px){
.block-container{padding:3rem 14px 8rem}
.hero{padding:16px 16px}.hero svg{width:32%;opacity:.9}.hero label{font-size:10px}.hero div{font-size:12px;max-width:75%}.hero strong{font-size:21px}
.st-key-grid [data-testid=stHorizontalBlock]{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px!important}
.st-key-grid button{min-height:104px;padding:9px 10px;gap:6px}.st-key-grid button p{font-size:12px}.st-key-grid button strong{font-size:16px}
.st-key-grid button [data-testid=stIconMaterial]{font-size:21px;padding:7px}
.st-key-actions button p{font-size:13px}.st-key-actions button{padding:5px}
.cards div{padding:10px;font-size:12px}.brand span{font-size:12px}
}
</style>
<div class="brand"><svg viewBox="0 0 36 36"><rect width="36" height="36" fill="#0b746d" rx="11"/><path stroke="#fff" stroke-width="4" stroke-linecap="round" d="M9 26V20M17 26V14M25 26V9"/></svg>StatLab<small>3.0</small><span>통계 실습실</span></div>""",unsafe_allow_html=True)
with st.container(key='dock'):
    for cell,(dest,icon) in zip(st.columns(5),[('홈','home'),('데이터','table_view'),('분석','analytics'),('보고서','description'),('도움말','help')]):
        cell.button(dest,icon=f':material/{icon}:',type='primary' if dest==page else 'secondary',key='nav'+dest,on_click=go,args=(dest,),width='stretch')

def info():
    st.text(f'{dataset}   ·   {len(df):,}행   {len(cols)}열   ·   결측 {df.isna().sum().sum()}개')

if page=='홈':
    st.markdown("""<div class="hero"><label>STATISTICAL LAB</label><strong>어떤 분석을 해볼까요?</strong><div>예제 데이터로 바로 시작할 수 있어요.</div>
<svg viewBox="0 0 360 145"><g stroke="#ffffff29"><path d="M22 20H341M22 53H341M22 86H341M22 119H341M65 8V130M132 8V130M199 8V130M266 8V130"/></g>
<g fill="#8addff" opacity=".45"><rect x="44" y="96" width="21" height="23" rx="4"/><rect x="88" y="72" width="21" height="47" rx="4"/><rect x="132" y="84" width="21" height="35" rx="4"/><rect x="176" y="51" width="21" height="68" rx="4"/><rect x="220" y="60" width="21" height="59" rx="4"/><rect x="264" y="36" width="21" height="83" rx="4"/></g>
<path fill="none" stroke="#74f1cc" stroke-width="3" d="M22 99L54 79L98 53L142 66L186 33L230 42L274 20L313 13"/>
<path stroke="#fff" stroke-width="8" stroke-linecap="round" d="M54 79h0M98 53h0M142 66h0M186 33h0M230 42h0M274 20h0"/></svg></div>""",unsafe_allow_html=True)
    with st.container(key='actions'):
        l,r=st.columns(2)
        l.button('데이터 불러오기',icon=':material/upload_file:',on_click=go,args=('데이터',),width='stretch')
        r.button('분석 추천받기',icon=':material/explore:',key='추천',type='primary',on_click=go,args=('추천',),width='stretch')
    st.markdown('<div class="section">분석 도구<small>8개 분야 · 12가지 분석</small></div>',unsafe_allow_html=True)
    actions=[('기초통계','분포와 빈도','bar_chart',0),('회귀분석','단순 · 다중회귀','trending_up',1),('분산분석','일원 · 이원분산','equalizer',3),('상관분석','피어슨 · 스피어만','scatter_plot',7),('t검정','독립표본 · 대응표본','compare_arrows',9),('신뢰도 분석','문항의 내적 일관성','fact_check',11),('매개효과','간접효과 · 부트스트랩','account_tree',5),('조절효과','상호작용 · 단순기울기','tune',6)]
    with st.container(key='grid'):
        for cell,(name,description,icon,idx) in zip(st.columns(8),actions):
            cell.button(f'**{name}**  \n{description}',key='tool'+str(idx),icon=f':material/{icon}:',on_click=go,args=('분석',idx),width='stretch')
    info()
    st.stop()
if page=='데이터':
    st.subheader('데이터 관리')
    st.caption('파일이 분석 서버로 전송됩니다. 이름·학번 등 개인정보를 제거한 연습용 자료만 사용하세요.')
    st.file_uploader('엑셀 첫 시트 또는 CSV · 15MB 이하',type=['xlsx','xls','csv'],key='upload',on_change=upload_data)
    if ss.get('data_error'): st.error(ss.data_error)
    info()
    st.subheader('변수 확인')
    st.caption('숫자형은 평균과 회귀에 사용할 수 있어요. 숫자로 입력한 반 번호 등은 집단을 구분하는 용도로 선택하세요.')
    st.dataframe(pd.DataFrame({'열 이름':cols,'유형':['숫자' if c in num else '날짜' if pd.api.types.is_datetime64_any_dtype(df[c]) else '범주·문자' for c in cols],'결측':df.isna().sum().values}),hide_index=True,width='stretch',height=min(250,38+35*len(cols)))
    st.subheader('자료 미리보기')
    st.caption('열이 많으면 표를 좌우로 밀어 보세요 →')
    st.dataframe(df.head(20),hide_index=True,width='stretch')
    st.caption('처음 20행을 표시합니다. 첫 행은 열 이름, 각 행은 한 사람 또는 관측 한 건입니다.')
    st.button('이 자료로 분석하기',type='primary',on_click=go,args=('분석',),width='stretch')
    st.button('기준 데이터로 초기화',on_click=reset_data,width='stretch')
    st.download_button('기준 엑셀 내려받기',sample.read_bytes(),'sample.xlsx',width='stretch')
    st.stop()
if page=='추천':
    st.subheader('연구 질문을 선택하세요')
    st.radio('분석 목적',questions,key='goal',label_visibility='collapsed')
    st.info('추천 분석  ·  '+names[questions.index(ss.goal)])
    st.button('추천 분석 적용',type='primary',on_click=choose,width='stretch')
    st.stop()
if page=='도움말':
    st.subheader('사용 안내')
    st.write('홈에서 분석 카드를 선택하거나 **분석 추천받기**를 누르세요. 분석 화면 맨 위에서 세부 방법을 바꿀 수 있습니다.')
    st.write('**데이터**에서 익명 자료를 올린 뒤 변수를 확인하세요. **보고서**에서 최근 분석을 저장합니다. 새로고침하면 세션이 초기화될 수 있습니다.')
    st.write('**독립표본**은 다른 두 집단, **대응표본**은 같은 대상의 전후 자료입니다. 상관관계는 인과관계를 증명하지 않습니다.')
    st.caption('AI의 도움으로 개발했습니다. 해석 문장은 계산 결과에 따라 작성된 예시입니다. 연구 설계와 변수의 의미를 확인해 수정하세요.')
    st.image(reports.qr(),width=145)
    st.markdown('[스마트폰에서 열기]('+reports.URL+')')
    team=Path(__file__).with_name('team.txt')
    st.text('개발팀  ·  '+(team.read_text(encoding='utf8').strip() if team.exists() else 'StatLab 통계 실습 프로젝트'))
    st.stop()
if page=='보고서' and 'last' in ss:
    dataset,df=ss.report_source
if page=='분석':
    if 'method' not in ss: ss.method=methods[ss.chosen]
    k=methods.index(st.selectbox('분석 방법',methods,key='method',on_change=switch))
    if k==11 and 'dataset' not in ss:
        rng=np.random.default_rng(314)
        values=3+rng.normal(0,1,(36,1))+rng.normal(0,.85,(36,5))
        df=pd.DataFrame(np.clip(np.rint(values),1,5),columns=[f'문항{j}' for j in range(1,6)])
        num=cols=list(df)
        dataset='모의 설문 · 5점 척도'
        st.caption('기준 파일에는 설문 문항이 없어 신뢰도 분석에만 모의 응답을 사용합니다. 데이터를 올리면 직접 문항을 고를 수 있습니다.')
        st.download_button('모의 설문 CSV 받기',df.to_csv(index=False).encode('utf-8-sig'),'survey.csv','text/csv')
    info()
    for indexes in ((1,2),(3,4),(7,8),(9,10)):
        if k in indexes:
            other=next(i for i in indexes if i!=k)
            st.button(names[other]+'로 전환',icon=':material/swap_horiz:',on_click=go,args=('분석',other))
    ss.pop('last',None)


def start_result():
    global summary_box
    summary_box = st.empty()

def cards(*pairs):
    start_result()
    notes.append('    /    '.join(f'{k} {v}' for k,v in pairs))
    st.markdown('<section class="cards">'+''.join(f'<div>{k}<b>{v}</b></div>' for k,v in pairs)+'</section>',unsafe_allow_html=True)


def table(name,data):
    tables.append((name,data.copy()))
    t = data.copy()
    for col in t.select_dtypes('float'):
        t[col] = t[col].map(lambda x: '—' if pd.isna(x) else
                            ('<0.000001' if col in ('p','Holm 보정 p') and x<1e-6 else
                             (f'{x:.6f}' if col in ('p','Holm 보정 p') else f'{x:.4f}')))
    def display(frame):
        st.dataframe(frame,hide_index=True,width='stretch',height='content' if len(frame)<10 else 355)
    if name=='회귀계수':
        st.subheader('회귀계수')
        display(t[['항','B','p']])
        with st.expander('전체 계수표 보기 · 표준오차, 95% 신뢰구간, VIF'):
            st.caption('표를 좌우로 밀어 모든 열을 확인하세요 →')
            display(t)
    else:
        if len(t.columns)>3:
            st.caption('표를 좌우로 밀어 모든 열을 확인하세요 →')
        display(t)


def pick(label,options,default,i=0):
    return st.selectbox(label,options,index=options.index(default) if default in options else min(i,len(options)-1),key=str(k)+label)


def chart(label,c):
    figures.append((label,c))
    st.altair_chart(c.properties(padding={"left":6,"right":14,"top":6,"bottom":6},height=max(255,22*len(c.data)) if label=='수정 문항-총점 상관' else 255).configure_axis(gridColor='#e4edee',titleLimit=165,labelLimit=95),width='stretch')


def verdict(p):
    return '통계적으로 유의합니다.' if p<.05 else '통계적으로 유의하다고 보기 어렵습니다.'


def ptext(p):
    return 'p < .001' if p<.001 else f'p = {p:.4f}'


def interpret(easy,academic):
    summary_box.markdown('<div class="takeaway"><b>핵심 결과</b>'+escape(easy)+'</div>',unsafe_allow_html=True)
    st.subheader('결과 해석')
    first,second=st.tabs(['쉬운 해석','논문용 예시'])
    first.text(easy)
    second.text(academic)
    second.caption('연구 설계와 가정 검토 결과를 반영하여 수정하세요.')
    notes.extend(['쉬운 해석 · '+easy,'논문용 예시 · '+academic])


def scatter(d):
    x,y=d.columns[:2]
    sample_d=d.iloc[:,:2].sample(3000,random_state=877) if len(d)>3000 else d.iloc[:,:2].copy()
    sample_d.columns=['x','y']
    slope,intercept=np.polyfit(d[x],d[y],1)
    ends=np.array([d[x].min(),d[x].max()])
    line=pd.DataFrame({'x':ends,'y':slope*ends+intercept})
    def axes(c):
        return c.encode(x=alt.X('x:Q',title=x,scale=alt.Scale(zero=False)),y=alt.Y('y:Q',title=y,scale=alt.Scale(zero=False)))
    chart('산점도와 회귀직선',axes(alt.Chart(sample_d).mark_circle(size=55,opacity=.6,color=teal))+axes(alt.Chart(line).mark_line(color='#ef8740',strokeWidth=3)))
    st.caption('주황색은 전체 관측값으로 적합한 최소제곱 직선입니다. 점은 최대 3,000개까지 표시합니다.')


def additional_analysis():
    a.check(len(num)>=1,'숫자형 열이 필요합니다.')
    if k in [7,8,11]:
        alpha=k==11
        limit=20 if alpha else 10
        defaults=['score','pre_score','study_time'] if not alpha else [f'문항{j}' for j in range(1,6)]
        if alpha:
            st.info('같은 개념을 측정한 문항만 선택하세요. 역문항은 미리 방향을 맞춰 주세요. 문항의 점수 범위가 같은지 확인하세요.')
        selected=st.multiselect('문항 선택' if alpha else '숫자 열 선택 · 첫 두 열이 중심 비교입니다',num,default=defaults if set(defaults)<=set(num) else ([] if alpha else num[:3]),max_selections=limit,key='vars'+str(k))
        a.check(len(selected)>=2,'두 열 이상 선택하세요.')
        d=df[selected].dropna().astype(float)
        notes.append('선택 열 · '+', '.join(selected))
        explain(f'완전한 행 {len(d)}개 사용 · 결측 {len(df)-len(d)}행 제외')
        if alpha:
            coef,items=a.reliability(d)
            if 'dataset' not in ss: notes.insert(0,'계산 연습용 모의 설문 · 36명, 5점 척도, 난수 시드 314. 실제 설문 응답이 아닙니다.')
            cards(('유효 응답',len(d)),('문항 수',len(selected)),('α',f'{coef:.4f}'))
            st.subheader('수정 문항-총점 상관')
            chart('수정 문항-총점 상관',alt.Chart(items).mark_bar(color=teal).encode(x=alt.X('수정 문항-총점 상관:Q',title=None,axis=alt.Axis(tickCount=5,labelFlush=True),scale=alt.Scale(domain=[-1,1])),y=alt.Y('문항:N',title=None,axis=alt.Axis(labelLimit=95)),tooltip=['문항','수정 문항-총점 상관']))
            table('문항별 분석',items)
            interpret(f'{len(selected)}개 문항의 내적 일관성은 α = {coef:.3f}입니다. '+('음수이므로 역문항과 코딩을 확인하세요.' if coef<0 else '높은 값만으로 같은 개념을 측정한다고 결론 내릴 수 없습니다.'),
                      f'완전 응답 {len(d)}건을 대상으로 {len(selected)}개 문항의 내적 일관성을 분석한 결과, 비표준화 Cronbach α는 {coef:.4f}였다.')
            if len(selected)==2: st.caption('문항이 두 개면 하나를 제거한 뒤 α를 계산할 수 없습니다.')
            return
        pairs,matrix=a.correlations(d,k==8)
        x,y=selected[:2]
        r,p=pairs.iloc[0,3],pairs.iloc[0,4]
        sym='r' if k==7 else 'ρ'
        cards(('유효 표본',len(d)),(sym,f'{r:.4f}'),('양측 p',f'{p:.4f}' if p>=.0001 else '<.0001'))
        grid=pd.DataFrame([(u,v,matrix.loc[u,v]) for u in selected for v in selected],columns=['열','행','상관계수'])
        base=alt.Chart(grid).encode(x=alt.X('열:N',title=None,sort=selected),y=alt.Y('행:N',title=None,sort=selected))
        heat=base.mark_rect().encode(color=alt.Color('상관계수:Q',scale=alt.Scale(domain=[-1,0,1],range=['#994629','#f2f5f9','#006e65']),legend=None),tooltip=['열','행','상관계수'])
        if len(selected)<=5:
            heat+=base.mark_text().encode(text=alt.Text('상관계수:Q',format='.2f'),color=alt.condition('abs(datum["상관계수"]) > 0.58',alt.value('white'),alt.value('#123348')))
        chart('상관관계 히트맵',heat)
        st.caption('청록은 양의 관계, 갈색은 음의 관계입니다. 대각선은 각 변수 자신과의 상관입니다.')
        if k==7: scatter(d)
        table('변수 쌍별 상관',pairs)
        rowname='행 변수'
        while rowname in selected: rowname+='*'
        table('상관행렬',matrix.rename_axis(rowname).reset_index())
        rel='같은 방향' if r>0 else '반대 방향'
        adj=pairs.iloc[0,5]
        easy=f'두 변수({x}, {y})의 '+('값' if k==7 else '순위')+' 사이에서 '
        easy+=('양의' if r>0 else '음의')+' 상관이 관찰됩니다.' if abs(r)>.0001 else '상관계수가 거의 0입니다.'
        interpret(easy+' 변수 쌍별 검정을 보정한 결과, 이 관계는 '+verdict(adj)+' 인과관계는 판단할 수 없습니다.',
                  f'{names[k]} 결과 두 변수({x}, {y})의 상관계수는 {r:.4f}로 나타났다(N = {len(d)}, 양측 {ptext(p)}, Holm 보정 {ptext(adj)}).')
        if k==8: st.caption('스피어만 p값은 근사값입니다. 작은 표본에서는 주의하세요.')
        return
    paired=k==10
    if paired:
        a.check(len(num)>=2,'같은 사람의 두 측정 열이 필요합니다.')
        x=pick('사후 측정',num,'post_score')
        y=pick('사전 측정',[v for v in num if v!=x],'pre_score')
        d=df[[x,y]].dropna().astype(float)
        first,second=d[x],d[y]
        labels=[x,y]
        notes.append(f'측정 쌍 {len(d)}개 · 결측 {len(df)-len(d)}행 제외')
        st.caption(notes[-1]+' · 한 행에 같은 사람의 사전과 사후 자료가 있어야 합니다.')
    else:
        x=pick('측정값',num,'anova_score')
        a.check(len(cols)>1,'집단을 구분하는 열이 필요합니다.')
        y=pick('집단 구분',[v for v in cols if v!=x],'method')
        d=df[[x,y]].dropna().copy()
        d[y]=d[y].astype(str)
        opts=d[y].unique().tolist()
        a.check(2<=len(opts)<=100,'두 집단 이상, 100개 이하 수준을 가진 집단 열을 고르세요.')
        left=pick('첫 번째 집단',opts,opts[0])
        right=pick('두 번째 집단',[v for v in opts if v!=left],opts[1] if opts[1]!=left else opts[0])
        labels=[left,right]
        first,second=[d.loc[d[y]==u,x].astype(float) for u in labels]
        notes.append(f'측정값 {x} · 집단 {y} · 결측 {len(df)-len(d)}행과 다른 집단 {len(d)-len(first)-len(second)}행 제외')
        st.text(notes[-1])
    result=a.contrast(first,second,paired)
    diff,se,t,deg,p,lo,hi=result.iloc[0]
    cards(('평균 차이',f'{diff:+.3f}'),('t',f'{t:.3f}'),('양측 p',f'{p:.4f}' if p>=.0001 else '<.0001'))
    desc=pd.DataFrame([[n,len(v),v.mean(),v.std()] for n,v in zip(labels,[first,second])],columns=['구분','n','평균','표준편차'])
    chart('평균 비교',alt.Chart(desc).mark_bar(color=teal,size=52).encode(x=alt.X('구분:N',sort=labels),y='평균:Q',tooltip=['구분','평균','n']))
    table('기술통계',desc)
    table('평균 차이 검정',result)
    notes.append(f'차이의 방향 · {labels[0]} - {labels[1]}')
    method='대응표본 t검정' if paired else 'Welch 독립표본 t검정'
    interpret(f'{labels[0]} 평균에서 {labels[1]} 평균을 빼면 {diff:+.3f}입니다. 차이는 '+verdict(p),
              f'{method} 결과 {labels[0]}과 {labels[1]}의 평균 차이는 {diff:.3f}였다(t({deg:.2f}) = {t:.3f}, {ptext(p)}, 95% CI [{lo:.3f}, {hi:.3f}]).')
    if paired:
        diagnostic(a.diagnostics(series=first-second,label='사후 - 사전'))
    else:
        diagnostic(a.diagnostics(series=first,label=labels[0]),a.diagnostics(series=second,label=labels[1]))


def run():
    if k>=7: return additional_analysis()
    if not k:
        v = pick('살펴볼 변수',cols,'score')
        s = df[v].dropna()
        notes.append(f'변수 {v}  ·  유효 {len(s)}건  ·  결측 {len(df)-len(s)}건')
        a.check(len(s),'값이 비어 있습니다. 다른 열을 선택해 주세요.')
        if v in num:
            cards(('유효 표본',len(s)),('평균',f'{s.mean():.3f}'),('표준편차',f'{s.std():.3f}' if len(s)>1 else '—'))
            st.subheader('값의 분포')
            chart('값의 분포',alt.Chart(pd.DataFrame({'값':s})).mark_bar(color=teal,cornerRadiusTopLeft=4,cornerRadiusTopRight=4).encode(x=alt.X('값:Q',bin=alt.Bin(maxbins=16),title=v),y=alt.Y('count()',title='빈도'),tooltip=['count()']))
            more = st.multiselect('함께 요약할 숫자 열',[c for c in num if c!=v])
            summary = a.descriptive_statistics(df,[v]+more)
            summary['범위'] = summary['최대값']-summary['최소값']
            table('기초통계',summary.set_index('변수').T.rename_axis('통계량').reset_index())
            explain(f'{v}의 중앙값은 {s.median():.3f}이고 가운데 50%의 값은 {s.quantile(.25):.3f}에서 {s.quantile(.75):.3f} 사이에 있습니다.')
            diagnostic(a.diagnostics(series=s,label=v))
        else:
            start_result()
            st.caption(f'유효 {len(s)}개 · 결측 {df[v].isna().sum()}개')
        freq = s.astype(str).value_counts().rename_axis('값').reset_index(name='빈도')
        freq['비율(%)'] = freq['빈도']/len(s)*100
        st.subheader('빈도와 비율')
        if v not in num:
            chart('범주별 빈도',alt.Chart(freq.head(20)).mark_bar(color=teal).encode(x='빈도:Q',y=alt.Y('값:N',sort='-x')))
            st.caption('그래프는 빈도 상위 20개 값까지 표시합니다.')
            explain(f'가장 잦은 값 중 하나는 {freq.iloc[0,0]}이며 유효 자료의 {freq.iloc[0,2]:.1f}%입니다.')
        table('빈도와 비율',freq)
        if v in num:
            sdtext=f', SD = {s.std():.3f}' if len(s)>1 else ''
            interpret(f'{v}의 평균은 {s.mean():.3f}이고 가장 작은 값과 큰 값의 차이는 {s.max()-s.min():.3f}입니다.',
                      f'{v}의 기술통계는 N = {len(s)}, M = {s.mean():.3f}{sdtext}, 중앙값 = {s.median():.3f}이었다.')
        else:
            interpret(f'가장 자주 나타난 값 중 하나는 {freq.iloc[0,0]}입니다. 유효 응답의 {freq.iloc[0,2]:.1f}%입니다.',f'{v}의 유효 응답 {len(s)}건에서 총 {len(freq)}개 범주가 관찰되었다.')
        return
    a.check(num,'숫자형 열이 없습니다. 단위나 문자를 제거하세요.')
    y = pick('결과변수 Y',num,['','score','score','anova_score','anova_score','med_y','mod_y'][k])
    pool = [c for c in num if c!=y]
    if k in [3,4]:
        factors = [c for c in cols if c!=y]
        a.check(len(factors)>=k-2,'집단을 구분할 열이 부족합니다.')
        xs = [pick('집단 요인 A',factors,'method')]
        if k==4:
            xs.append(pick('집단 요인 B',[c for c in factors if c not in xs],'grade'))
    elif k==2:
        defaults = [c for c in ['study_time','pre_score'] if c in pool]
        xs = st.multiselect('설명변수 X · 2개 이상',pool,default=defaults if len(defaults)==2 else pool[:2])
        a.check(len(xs)>=2,'숫자형 설명변수를 2개 이상 선택하세요.')
    else:
        a.check(len(pool)>=(1 if k==1 else 2),'서로 다른 숫자형 열이 더 필요합니다.')
        xs = [pick('설명변수 X',pool,{1:'study_time',5:'med_x',6:'mod_x'}[k])]
        if k>4:
            xs.append(pick('매개변수 M' if k==5 else '조절변수 W',[c for c in pool if c not in xs],'med_m' if k==5 else 'mod_w'))
    a.check(len(xs)<=20,'모형의 설명변수는 20개 이하로 선택하세요.')
    d = df[[y]+xs].dropna().copy()
    roles={1:['X'],2:[f'X{i+1}' for i in range(len(xs))],3:['A'],4:['A','B'],5:['X','M'],6:['X','W']}
    notes.append('Y = '+y+'     '+'    '.join(f'{role} = {col}' for role,col in zip(roles[k],xs)))
    notes.append(f'전체 {len(df)}행 중 {len(d)}행 분석  ·  결측 {len(df)-len(d)}행 제외  ·  유의수준 5%')
    if k not in [3,4]: d=d.astype(float)
    st.caption(f'분석 {len(d)}행  ·  선택한 열에 결측이 있는 {len(df)-len(d)}행 제외  ·  유의수준 5%')
    a.check(d[y].nunique()>1,'결과변수에 서로 다른 값이 두 개 이상 필요합니다.')
    if k in [3,4]:
        g,t = a.anova(d,k==4)
        start_result()
        st.subheader('집단별 평균')
        chart('평균 비교' if k==3 else '상호작용',alt.Chart(g).mark_line(point=True).encode(x='A:N',y=alt.Y('mean:Q',title=y,scale=alt.Scale(zero=False)),color='B:N',tooltip=['A','B','mean']) if k==4 else alt.Chart(g).mark_bar(color=teal).encode(x='A:N',y=alt.Y('mean:Q',title=y),tooltip=['A','mean']))
        table('집단별 평균',g.rename(columns={'size':'n','mean':'평균','std':'표준편차'}))
        st.subheader('분산분석표 · Type II')
        table('분산분석표',t.rename_axis('요인').reset_index())
        if k==3:
            explain('집단 간 평균 차이는 '+verdict(t.p.iloc[0]))
            st.subheader('Tukey HSD 사후비교')
            pairs=a.tukey(d)
            table('Tukey HSD',pairs)
            explain(f'집단 요인이 설명하는 변동의 비율은 {t["η²"].iloc[0]:.1%}입니다. Tukey 보정 후 {len(pairs)}쌍 중 {pairs["유의"].sum()}쌍의 차이가 유의합니다.')
            for _,row in pairs[pairs['유의']].head(3).iterrows():
                explain(f'{row.iloc[1]} 집단 평균에서 {row.iloc[0]} 집단 평균을 뺀 값은 {row.iloc[2]:+.3f}입니다.')
        else:
            explain('두 요인의 상호작용은 '+verdict(t.p.iloc[2]))
            if t.p.iloc[2]<.05:
                st.warning('A에 따른 평균 차이가 B 수준마다 다릅니다. 주효과만으로 결론을 내리지 말고 각 선을 비교하세요.')
                notes.append('상호작용이 유의하므로 수준별 차이를 먼저 살펴보세요.')
            else:
                for j in (0,1): explain(f'{xs[j]}의 주효과는 '+verdict(t.p.iloc[j]))
        row=t.iloc[0 if k==3 else 2]
        effect=xs[0] if k==3 else ' × '.join(xs)
        interpret(('집단 평균의 차이는 ' if k==3 else '두 요인의 상호작용은 ')+verdict(row.p),
                  f'{y}에 대한 {names[k]}에서 {effect} 효과의 검정 결과는 F({row["자유도"]:.0f}, {t["자유도"].iloc[-1]:.0f}) = {row.F:.3f}, {ptext(row.p)}, 부분 η² = {row["부분 η²"]:.3f}였다.')
        groups=[v.to_numpy() for _,v in d.groupby(xs)[y]]
        residual=np.concatenate([v-v.mean() for v in groups])
        diagnostic(a.diagnostics(series=residual,groups=groups,label='집단 내 잔차 / 원자료 집단'))
        return
    if k==5:
        paths,ab = a.mediation(d)
        cards(('경로 a',f'{paths.B[0]:.4f}'),('경로 b',f'{paths.B[1]:.4f}'),('간접효과 ab',f'{ab:.4f}'))
        table('경로계수',paths)
        explain(f'X가 1 증가할 때 M을 거치는 Y의 추정 변화량은 {ab:.4f}입니다.')
        st.subheader('간접효과의 95% 신뢰구간')
        with st.spinner('완전한 행을 복원추출하여 5,000회 계산 중입니다.'):
            boot=a.bootstrap(d)
        lo,hi=np.percentile(boot,[2.5,97.5])
        table('간접효과',pd.DataFrame([{'ab':ab,'95% 하한':lo,'95% 상한':hi,'유효 반복':len(boot),'시도':5000}]))
        result='0을 포함하므로 간접효과가 뚜렷하다고 보기 어렵습니다.' if lo<=0<=hi else '0을 포함하지 않아 간접효과를 뒷받침합니다.'
        explain(f'백분위 신뢰구간 [{lo:.4f}, {hi:.4f}]은 '+result)
        explain(f'5,000회 중 추정 가능한 {len(boot):,}회를 사용했습니다. 난수 시드는 877입니다. 매개 경로의 인과성은 별도 연구 설계로 확인하세요.')
        count,edges=np.histogram(boot,bins=38)
        bars=pd.DataFrame({'시작':edges[:-1],'끝':edges[1:],'빈도':count})
        axis=alt.Axis(tickCount=6,format='.2f',labelOverlap=True)
        hist=alt.Chart(bars).mark_bar(color=teal).encode(x=alt.X('시작:Q',title='간접효과 ab',axis=axis,scale=alt.Scale(zero=False)),x2='끝:Q',y='빈도:Q',tooltip=['시작','끝','빈도'])
        bounds=alt.Chart(pd.DataFrame({'경계':[lo,hi]})).mark_rule(color='#d56734',strokeWidth=2).encode(x=alt.X('경계:Q',title='간접효과 ab',axis=axis))
        chart('간접효과 재표집 분포',hist+bounds)
        st.caption('주황색 선은 95% 신뢰구간의 양 끝입니다.')
        interpret('X에서 M을 거쳐 Y와 연결되는 경로를 추정했습니다. 구간이 '+result,
                  f'{xs[0]}에서 {xs[1]}을 거쳐 {y}로 이어지는 간접효과는 ab = {ab:.4f}였다(유효 재표집 {len(boot):,}회, 백분위 95% CI [{lo:.4f}, {hi:.4f}]).')
        diagnostic(a.diagnostics(model=a.fit(d[xs[1]],d[[xs[0]]]),label='M 모형 잔차'),
                   a.diagnostics(model=a.fit(d[y],d[xs]),label='Y 모형 잔차'))
        return
    if k==6:
        m,slopes = a.moderation(d)
        xs = xs+['X × W']
    else:
        m = a.fit(d[y],d[xs])
    cards(('R²',f'{m.rsquared:.4f}'),('수정 R²',f'{m.rsquared_adj:.4f}'),('모형 F',f'{m.fvalue:.3f}'))
    st.progress(float(np.clip(m.rsquared,0,1)),text=f'설명력 {m.rsquared:.2%}  ·  분석 표본 {len(d)}건')
    if k==1: scatter(d[[xs[0],y]])
    st.code(f'{y} = {m.params.iloc[0]:.4f}'+''.join(f' {b:+.4f} × ({v})' for v,b in zip(xs,m.params.iloc[1:])),language=None,wrap_lines=True)
    table('회귀계수',a.coefficients(m,xs))
    explain(f'전체 모형의 F 검정은 '+verdict(m.f_pvalue)+f'  (p = {m.f_pvalue:.4g})')
    if k==6:
        explain('X와 W의 상호작용은 '+verdict(m.pvalues.iloc[-1]))
        st.subheader('W 수준별 X의 단순기울기')
        table('단순기울기',slopes)
        explain(f'W가 1 증가할 때 X의 기울기 변화량은 {m.params.iloc[-1]:+.4f}입니다. W가 평균일 때의 기울기는 {slopes.iloc[1,2]:.4f}입니다.')
        grid=pd.DataFrame([{'X값':val,'예측':m.params.iloc[0]+m.params.iloc[2]*row.W+row.단순기울기*val,'수준':row.수준}
                     for row in slopes.itertuples() for val in (d.iloc[:,1].min(), d.iloc[:,1].max())])
        chart('조절 수준별 예측',alt.Chart(grid).mark_line(point=True).encode(x=alt.X('X값:Q',title=xs[0],scale=alt.Scale(zero=False)),y=alt.Y('예측:Q',title=y,scale=alt.Scale(zero=False)),color='수준:N'))
        st.caption('W가 1 증가하면 X의 기울기가 %.4f만큼 변합니다. 관찰 범위 밖의 예측에 주의하세요.'%m.params.iloc[-1])
    else:
        explain(f'모형은 Y 변동의 {m.rsquared:.1%}를 설명합니다.')
        for v,b,p in zip(xs,m.params.iloc[1:],m.pvalues.iloc[1:]):
            explain(('다른 설명변수가 같을 때 ' if k==2 else '')+f'{v}가 1 증가할 때 {y}의 추정 변화량은 {b:+.4f}입니다. 기울기는 '+verdict(p))
        if k==2:
            st.caption('다른 변수를 고정한 기울기입니다. VIF가 높으면 설명변수 간 중복을 확인하세요.')
    if k==6:
        interpret('조절변수의 값에 따라 X의 기울기가 달라지는지 살펴봅니다. 상호작용은 '+verdict(m.pvalues.iloc[-1]),
                  f'{y}에 대한 {xs[0]}과 {xs[1]}의 상호작용항은 B = {m.params.iloc[-1]:.4f}, t({m.df_resid:.0f}) = {m.tvalues.iloc[-1]:.3f}, {ptext(m.pvalues.iloc[-1])}였다.')
    else:
        subject = f'{xs[0]}의 기울기는 ' if k==1 else '전체 모형은 '
        interpret(f'이 모형은 {y} 변동의 {m.rsquared:.1%}를 설명합니다. '+subject+verdict(m.f_pvalue),
                  f'{", ".join(xs)}을 설명변수로 사용한 {y}의 {names[k]} 모형에서 F({m.df_model:.0f}, {m.df_resid:.0f}) = {m.fvalue:.3f}, {ptext(m.f_pvalue)}, R² = {m.rsquared:.4f}, 수정 R² = {m.rsquared_adj:.4f}였다.')
    st.subheader('잔차와 예측값')
    st.caption('세로축은 실제값에서 예측값을 뺀 잔차입니다. 주황색 선은 잔차 0을 나타냅니다.')
    r = pd.DataFrame({'예측값':m.fittedvalues,'잔차':m.resid})
    chart('잔차와 예측값',alt.Chart(r).mark_circle(size=75,color=teal).encode(x=alt.X('예측값:Q',axis=alt.Axis(tickCount=5,labelFlush=True),scale=alt.Scale(zero=False)),y=alt.Y('잔차:Q',title=None),tooltip=['예측값','잔차'])+alt.Chart(pd.DataFrame({'기준':[0]})).mark_rule(color='#e17c47').encode(y=alt.Y('기준:Q',title=None)))
    diagnostic(a.diagnostics(model=m,label='회귀 잔차'))
    st.caption('0선 주변에 곡선이나 깔때기 모양의 패턴이 있는지 확인하세요.')


def downloads():
    st.divider()
    st.subheader('분석 결과 저장')
    st.caption('현재 분석의 결과표와 해석을 저장합니다. PDF는 표별 80행·10열, 전체 표는 Excel에서 확인하세요.')
    signature=hashlib.sha256((str(k)+repr(notes)+repr([(n,list(t.columns)) for n,t in tables])).encode())
    signature.update(pd.util.hash_pandas_object(df,index=True).values.tobytes())
    token=signature.hexdigest()
    if st.session_state.get('token')!=token:
        st.session_state.pop('bundle',None)
    if st.button('보고서와 그래프 만들기',type='primary',width='stretch'):
        with st.spinner('엑셀, PDF와 그림을 준비하고 있습니다.'):
            title=names[k]
            pics=[(label,reports.chart_png(c)) for label,c in figures]
            data=[('Excel · 전체 결과표','xlsx',reports.excel(title,notes,tables),'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                  ('PDF · 분석 보고서','pdf',reports.pdf(title,notes,tables,pics),'application/pdf')]
            data.extend(('PNG · '+label,'png',png,'image/png') for label,png in pics)
            st.session_state.update(token=token,bundle=data)
    for i,(name,ext,data,mime) in enumerate(st.session_state.get('bundle',[])):
        st.download_button(name,data,f'StatLab_{names[k]}_{i+1}.{ext}',mime=mime,on_click='ignore',width='stretch')


try:
    if page=='보고서':
        if 'last' not in ss:
            st.info('아직 분석 결과가 없습니다. 변수를 선택하고 결과를 확인하면 여기서 저장할 수 있습니다.')
            st.button('분석 시작',on_click=go,args=('분석',),type='primary')
            st.stop()
        k,notes,tables,figures=ss.last
        st.subheader('최근 분석 · '+names[k])
        info()
        st.text(notes[0])
        for item in notes:
            if item.startswith(('쉬운 해석','논문용 예시')): st.text(item)
    else:
        run()
        ss.last=(k,notes,tables,figures)
        ss.report_source=(dataset,df)
    try:
        downloads()
    except Exception:
        st.error('파일 생성에 실패했습니다. 열 이름 길이와 표 크기를 확인하세요. 위 분석 결과는 그대로 이용할 수 있습니다.')
except ValueError as e:
    st.warning(str(e) if any('가'<=c<='힣' for c in str(e)) else '변수의 숫자 형식과 표본 수를 확인하세요.')
except Exception:
    st.error('계산할 수 없습니다. 열 이름, 결측, 집단별 표본 수와 변수 간 중복을 확인해 주세요.')
st.divider()
st.caption('교육용 분석 · 관찰 자료의 관계만으로 원인과 결과를 단정할 수 없습니다. 넓은 표는 좌우로 밀어 보세요.')
