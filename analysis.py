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
