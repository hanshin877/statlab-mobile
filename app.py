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
    if (tables[-1][1]['p']<.05).any():
        explain('가정 검토에서 p가 0.05 미만인 항목이 있습니다. 해당 검정과 그래프를 확인하고 일반 모형의 결과를 신중하게 해석하세요.')


st.set_page_config(page_title='StatLab · 통계 실습실',page_icon='📊')
st.markdown("""<style>
.block-container{max-width:1030px;padding-top:3.8rem}
.banner{background:linear-gradient(115deg,#103149,#0b5e60);color:white;border-radius:20px;padding:24px 28px;display:flex;align-items:center;justify-content:space-between}
.banner b{font-size:clamp(23px,4vw,34px);letter-spacing:-1px}
.banner small{display:block;color:#89edce;letter-spacing:3px;font-weight:bold;margin-bottom:5px}
.banner svg{flex:none;width:28%;min-width:84px;max-width:170px}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.cards div{background:#edf6f4;padding:14px;border-radius:13px;color:#30605b;font-size:14px}
.cards b{display:block;font-size:clamp(16px,3vw,26px);color:#103748;overflow-wrap:anywhere}
</style><div class="banner"><div><small>STATLAB　 2.0</small><b>통계 실습실</b><br>분석과 보고서</div>
<svg viewBox="0 0 160 76"><path stroke="#ffffff35" d="M0 16H160M0 38H160M0 60H160"/>
<path stroke="#6fe2c0" stroke-width="3" fill="none" d="M5 68L155 6"/>
<path stroke="#fff" stroke-width="8" stroke-linecap="round" d="M16 52h0M41 61h0M58 35h0M83 43h0M98 20h0M126 29h0M143 9h0"/></svg></div>""",unsafe_allow_html=True)


def cards(*pairs):
    notes.append('    /    '.join(f'{k} {v}' for k,v in pairs))
    st.markdown('<section class="cards">'+''.join(f'<div>{k}<b>{v}</b></div>' for k,v in pairs)+'</section>',unsafe_allow_html=True)


def table(name,data):
    tables.append((name,data.copy()))
    t = data.copy()
    for col in t.select_dtypes('float'):
        t[col] = t[col].map(lambda x: '—' if pd.isna(x) else
                            ('<0.000001' if col.endswith('p') and x<1e-6 else
                             (f'{x:.6f}' if col.endswith('p') else f'{x:.4f}')))
    st.dataframe(t,hide_index=True,width='stretch',height='content' if len(t)<10 else 355)


def pick(label,options,default,i=0):
    return st.selectbox(label,options,index=options.index(default) if default in options else min(i,len(options)-1),key=str(k)+label)


def chart(label,c):
    figures.append((label,c))
    st.altair_chart(c.properties(height=255).configure_axis(gridColor='#e4edee'),width='stretch')


def verdict(p):
    return '통계적으로 유의합니다.' if p<.05 else '통계적으로 유의하다고 보기 어렵습니다.'


with st.expander('처음이라면  ·  분석 추천과 사용 안내'):
    st.write('① 질문 선택 → ② 추천 적용 → ③ 변수 확인 → ④ 화면 아래에서 결과 저장')
    goals = ['점수 분포나 범주별 비율을 알고 싶어요','공부 시간 하나로 점수를 예측하고 싶어요',
             '공부 시간과 사전 점수를 함께 고려하고 싶어요','수업 방법별로 평균이 다른지 궁금해요',
             '수업 방법과 학년에 따라 평균 차이가 달라지나요?', 'X와 Y의 관계를 M이 매개하나요?',
             'W에 따라 X와 Y의 관계가 달라지나요?']
    methods = ['기초통계','단순회귀','다중회귀','일원분산분석','이원분산분석','매개효과','조절효과']
    need=['숫자 또는 범주 열 1개','숫자 Y와 X 하나','숫자 Y와 X 두 개 이상','숫자 Y와 집단 열 하나',
          '숫자 Y와 집단 열 두 개','숫자 X, 매개변수 M, 결과 Y','숫자 X, 조절변수 W, 결과 Y']
    choice=goals.index(st.radio('무엇을 알고 싶으세요?',goals))
    st.info(f'추천  ·  {methods[choice]}  /  {need[choice]}')
    if st.button('추천 분석 적용',type='primary'):
        st.session_state['method']=methods[choice]
    st.caption('예제는 자동으로 선택됩니다. 새 파일을 올리면 연구에 맞게 열을 다시 선택하세요. 같은 사람의 전후 측정값 비교에는 이 앱의 독립집단 분산분석을 사용하지 마세요.')
    st.markdown('[스마트폰에서 열기]('+reports.URL+')')
    st.image(reports.qr(),width=145)
    team=Path(__file__).with_name('team.txt')
    st.text('개발팀  ·  '+(team.read_text(encoding='utf8').strip() if team.exists() else 'StatLab 통계 실습 프로젝트'))
    st.caption('AI의 도움을 받아 개발했습니다. 결과 해석은 계산값과 유의수준을 이용한 규칙 기반 설명입니다.')
sample = Path(__file__).with_name('sample.xlsx')
with st.expander('데이터 선택  ·  엑셀 / CSV 업로드 및 미리보기',expanded=False):
    st.caption('온라인 파일은 분석 서버로 전송됩니다. 개인정보를 제거한 연습 자료만 올리세요. 파일이 없으면 기준 데이터를 사용합니다.')
    file = st.file_uploader('데이터 파일',type=['xlsx','xls','csv'])
    try:
        if file and file.name.lower().endswith('.csv'):
            try:
                df = pd.read_csv(file)
            except UnicodeDecodeError:
                file.seek(0)
                df = pd.read_csv(file,encoding='cp949')
        else:
            df = pd.read_excel(file or sample)
        df.columns = df.columns.astype(str).str.strip()
        if len(df)>50000 or len(df.columns)>100:
            st.error('한 번에 5만 행, 100열 이하로 나누어 주세요.')
            st.stop()
        if df.empty or not df.columns.is_unique or any(not c for c in df.columns):
            raise ValueError()
        df = df.replace([np.inf,-np.inf],np.nan)
    except Exception:
        st.error('파일을 읽지 못했습니다. 첫 행에 서로 다른 열 이름을 넣고 Excel 또는 쉼표 구분 CSV로 다시 저장하세요.')
        st.stop()
    st.dataframe(df.head(20),hide_index=True)
    st.download_button('기준 엑셀 내려받기',sample.read_bytes(),'sample.xlsx')

st.caption(f"●　{file.name if file else '기준 데이터'}　 /　{len(df):,}행　 {len(df.columns)}열　 ·　 결측 {df.isna().sum().sum()}개")
names = ['기초통계','단순회귀','다중회귀','일원분산분석','이원분산분석','매개효과','조절효과']
k = names.index(st.selectbox('분석 방법',names,key='method'))
num = df.select_dtypes('number').columns.tolist()
cols = list(df)
teal = '#008876'


def run():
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
            st.caption(f'유효 {len(s)}개 · 결측 {df[v].isna().sum()}개')
        freq = s.astype(str).value_counts().rename_axis('값').reset_index(name='빈도')
        freq['비율(%)'] = freq['빈도']/len(s)*100
        st.subheader('빈도와 비율')
        if v not in num:
            chart('범주별 빈도',alt.Chart(freq.head(20)).mark_bar(color=teal).encode(x='빈도:Q',y=alt.Y('값:N',sort='-x')))
            st.caption('그래프는 빈도 상위 20개 값까지 표시합니다.')
            explain(f'가장 잦은 값 중 하나는 {freq.iloc[0,0]}이며 유효 자료의 {freq.iloc[0,2]:.1f}%입니다.')
        table('빈도와 비율',freq)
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
        diagnostic(a.diagnostics(model=a.fit(d[xs[1]],d[[xs[0]]]),label='M 모형 잔차'),
                   a.diagnostics(model=a.fit(d[y],d[xs]),label='Y 모형 잔차'))
        return
    if k==6:
        m,slopes = a.moderation(d)
        xs = xs+['X × W']
    else:
        m = a.fit(d[y],d[xs])
    cards(('R²',f'{m.rsquared:.4f}'),('수정 R²',f'{m.rsquared_adj:.4f}'),('모형 F',f'{m.fvalue:.3f}'))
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
    st.subheader('잔차와 예측값')
    r = pd.DataFrame({'예측값':m.fittedvalues,'잔차':m.resid})
    chart('잔차와 예측값',alt.Chart(r).mark_circle(size=75,color=teal).encode(x=alt.X('예측값:Q',scale=alt.Scale(zero=False)),y='잔차:Q',tooltip=['예측값','잔차'])+alt.Chart(pd.DataFrame({'기준':[0]})).mark_rule(color='#e17c47').encode(y='기준:Q'))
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
    run()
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
