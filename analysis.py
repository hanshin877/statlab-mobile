import pandas as pd

def descriptive_statistics(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    rows = []
    for col in columns:
        s = pd.to_numeric(df[col], errors='coerce')
        q1, q3 = s.quantile(.25), s.quantile(.75)
        rows.append({'변수': col, '사용 사례 수(n)': int(s.notna().sum()), '결측 수': int(s.isna().sum()), '평균': s.mean(), '표준편차': s.std(), '중앙값': s.median(), '최소값': s.min(), '최대값': s.max(), 'Q1': q1, 'Q3': q3, '사분위범위(IQR)': q3-q1})
    return pd.DataFrame(rows)

import numpy as np
import statsmodels.api as sm
from statsmodels.formula.api import ols
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.outliers_influence import variance_inflation_factor


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fit(y, x):
    x = sm.add_constant(x.astype(float), has_constant='add')
    check(len(y) > x.shape[1], '표본이 부족합니다. 행을 늘리거나 설명변수를 줄여 주세요.')
    check(np.linalg.matrix_rank(x) == x.shape[1], '상수이거나 다른 변수와 완전히 겹치는 변수를 바꿔 주세요.')
    model = sm.OLS(y.astype(float), x).fit()
    check(model.ssr > 1e-24 * model.centered_tss, '잔차가 0이어서 검정할 수 없습니다. 다른 변수를 골라 주세요.')
    return model


def coefficients(m, labels):
    ci = m.conf_int().values
    vif = [np.nan] + [variance_inflation_factor(m.model.exog, j)
                      for j in range(1, len(labels)+1)]
    return pd.DataFrame({'항':['절편']+labels,'B':m.params.values,'SE':m.bse.values,
                         't':m.tvalues.values,'p':m.pvalues.values,'95% 하한':ci[:,0],
                         '95% 상한':ci[:,1],'VIF':vif})


def anova(d, two):
    # Internal names keep arbitrary Excel headers out of formulas.
    z = d.copy()
    z.columns = ['Y','A','B'] if two else ['Y','A']
    keys = list(z.columns[1:])
    for key in keys:
        z[key] = z[key].astype(str)
        check(2 <= z[key].nunique() <= 30, '각 요인은 2~30개 집단이어야 합니다. 집단 이름을 확인하세요.')
    groups = z.groupby(keys).Y.agg(['size','mean','std']).reset_index()
    check(len(groups) == np.prod([z[k].nunique() for k in keys]), '자료가 없는 집단 조합이 있습니다.')
    check(groups['size'].min() >= 2, '각 집단 조합에 두 행 이상 필요합니다.')
    check(groups['std'].max() > 0, '집단 내 변동이 없어 F 검정을 할 수 없습니다.')
    m = ols('Y ~ C(A)' + (' * C(B)' if two else ''), data=z).fit()
    table = sm.stats.anova_lm(m, typ=2)
    ss = table.sum_sq
    table['부분 η²'] = (ss/(ss+ss.iloc[-1])).iloc[:-1]
    if not two:
        table['η²'] = table['부분 η²']
    table.index = (['A','B','A × B'] if two else ['A']) + ['오차']
    return groups, table.rename(columns={'PR(>F)':'p','sum_sq':'제곱합','df':'자유도'})


def tukey(d):
    t = pairwise_tukeyhsd(d.iloc[:,0], d.iloc[:,1].astype(str))
    i,j = np.triu_indices(len(t.groupsunique),1)
    return pd.DataFrame({'집단1':t.groupsunique[i],'집단2':t.groupsunique[j],
        '차이(2−1)':t.meandiffs,'보정 p':t.pvalues,'하한':t.confint[:,0],
        '상한':t.confint[:,1],'유의':t.reject})


def mediation(d):
    y,x,m = d.columns
    a = fit(d[m],d[[x]])
    c = fit(d[y],d[[x]])
    both = fit(d[y],d[[x,m]])
    paths = [(a,1),(both,2),(c,1),(both,1)]
    out = pd.DataFrame([[name,r.params.iloc[i],r.bse.iloc[i],r.pvalues.iloc[i]]
                        for name,(r,i) in zip(['a · X → M','b · M → Y','c · 총효과',"c′ · 직접효과"],paths)],
                       columns=['경로','B','SE','p'])
    return out, out.B[0]*out.B[1]


def moderation(d):
    y,x,w = d.columns
    z = d.iloc[:,1:].astype(float).copy()
    z.columns = ['X','W']
    z['XW'] = z.X*z.W
    model = fit(d[y],z)
    levels = z.W.mean()+np.array([-1,0,1])*z.W.std()
    slope = model.t_test(np.column_stack([np.zeros(3),np.ones(3),np.zeros(3),levels]))
    return model, pd.DataFrame({'수준':['−1 SD','평균','+1 SD'],'W':levels,
                                  '단순기울기':slope.effect,'p':slope.pvalue})

from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan


def bootstrap(d, draws=5000, seed=877):
    """Resample complete rows [Y, X, M]. Solve centered normal equations in batches."""
    n = len(d)
    check(n >= 5, '부트스트랩에는 완전한 행이 최소 5개 필요합니다.')
    check(n <= 20000, '부트스트랩은 2만 행 이하 자료에서 지원합니다.')
    data = d.to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    results = []
    batch = max(1, min(250, 100000 // n))
    for offset in range(0, draws, batch):
        z = data[rng.integers(n, size=(min(batch, draws-offset), n))]
        z -= z.mean(axis=1, keepdims=True)
        cov = z.transpose(0,2,1) @ z
        xx, mm, xm = cov[:,1,1], cov[:,2,2], cov[:,1,2]
        det = xx*mm - xm*xm
        keep = det > 1e-12*xx*mm
        with np.errstate(divide='ignore', invalid='ignore'):
            ab = (xm/xx) * ((xx*cov[:,0,2]-xm*cov[:,0,1])/det)
        results.extend(ab[keep & np.isfinite(ab)])
    check(len(results) >= .95*draws, '추정 가능한 재표집이 95% 미만입니다. 표본 수와 변수의 중복을 확인하세요.')
    return np.asarray(results)


def diagnostics(series=None, model=None, groups=None, label='자료'):
    rows = []
    def add(test, stat, p):
        if not np.isfinite(p):
            rows.append([label,test,np.nan,np.nan,'판정 불가'])
        else:
            rows.append([label,test,stat,p,'가정 위반 의심' if p<.05 else '기각 근거 부족'])
    vals = np.asarray(model.resid if model is not None else series, dtype=float)
    if 3 <= len(vals) <= 5000 and np.ptp(vals)>0:
        add('Shapiro-Wilk', *stats.shapiro(vals))
    else:
        rows.append([label,'Shapiro-Wilk',np.nan,np.nan,'변동 있는 3~5,000건 필요'])
    if model is not None:
        if np.ptp(np.asarray(model.resid)**2)>0:
            lm,p,*_ = het_breuschpagan(model.resid,model.model.exog,robust=True)
            add('Breusch-Pagan (Koenker)',lm,p)
        else:
            add('Breusch-Pagan (Koenker)',np.nan,np.nan)
    if groups is not None:
        spread = [np.abs(s-np.median(s)) for s in groups]
        if any(np.ptp(s)>0 for s in spread):
            add('Levene (중앙값)', *stats.levene(*groups,center='median'))
        else:
            add('Levene (중앙값)',np.nan,np.nan)
    return pd.DataFrame(rows,columns=['대상','검정','통계량','p','판정'])
