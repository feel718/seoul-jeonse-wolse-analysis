import re, json, pandas as pd
from weasyprint import HTML
s = open('page/index_v2.html').read()
body = s[s.index('<div class="pf" data-read'):s.index('<script>')]
st = pd.read_csv('portfolio_data/stats.csv').iloc[0]
pct = lambda v: f"{v*100:.1f}%"; f1 = lambda v: f"{v:.1f}"; f2 = lambda v: f"{v:.2f}"; i_ = lambda v: f"{int(v):,}"
pf = lambda v: "<0.001" if v < 0.001 else f"{v:.3f}"
F = {"pct": pct, "f1": f1, "f2": f2, "int": i_, "pfmt": pf}
S = [('share23','share_2023','pct'),('share26','share_2026','pct'),('total','total_contracts','int'),('total2','total_contracts','int'),
 ('s-l1015','its_level_1015','f1'),('s-s1015','its_slope_1015','f2'),('k-share26','share_2026','pct'),('k-share23','share_2023','pct'),
 ('k-conv-after','conv_after','pct'),('k-conv-before','conv_before','pct'),('k-r','r_gu_excl','f2'),('h-trend','trend_pp_per_year','f1'),
 ('h-r','r_gu_excl','f2'),('h-rp','r_gu_excl_p','pfmt'),('h-cb','conv_before','pct'),('h-ca','conv_after','pct'),('h-s1015','its_slope_1015','f2'),
 ('h-s1015p','its_slope_1015_p','pfmt'),('t-l1015','its_level_1015','f1'),('t-s1015','its_slope_1015','f2'),('t-pre','pre_slope_pp_month','f2'),
 ('ro-n','rental_only_complexes','int'),('ex23','share_excl_2023','pct'),('ex26','share_excl_2026','pct'),('ro23','rental_only_share_2023','pct'),('ro26','rental_only_share_2026','pct')]
vals = {n: F[f](float(st[c])) for n, c, f in S}
vals['k-trend'] = '+' + f1(float(st['trend_pp_per_year']))
def fill(m):
    tag, name, end = m.group(1), m.group(2), m.group(3)
    return f'<{tag}{m.group(0)[len(tag)+1:m.start(3)-m.start(0)]}{vals[name]}</{end}>'
body = re.sub(r'<(span|div)([^>]*?)data-draw="([^"]+)"([^>]*)>—</(span|div)>',
              lambda m: f'<{m.group(1)}{m.group(2)}{m.group(4)}>{vals[m.group(3)]}</{m.group(5)}>' if m.group(3) in vals else m.group(0), body)
FIG = {'its': 'fig5_its.png', 'gu': 'fig2b_gu_scatter_excl.png', 'renewal': 'fig4_renewal_conv.png', 'size': 'fig6_size.png', 'robust': 'fig1b_robust.png'}
for k, f in FIG.items():
    body = re.sub(rf'<div class="pf-chart" data-draw="{k}"[^>]*></div>', f'<img class="pf-img" src="/home/user/work/figures/{f}">', body)
body = re.sub(r'<div class="pf-legend".*?</div>\n', '', body)
body = body.replace('<details>', '<div class="pf-appendix">').replace('</details>', '</div>').replace('<summary>분석에 쓴 방법 풀이</summary>', '<h3>분석에 쓴 방법 풀이</h3>')
body = re.sub(r'<p class="pf-cap pf-muted">코드:.*?</p>', '<p class="pf-cap pf-muted">코드와 데이터: <code>collect_api.py</code>(수집), <code>jeonse_wolse_analysis.ipynb</code>(분석 노트북), <code>README.md</code>(요약). 데이터 출처: 공공데이터포털 국토교통부 아파트 전월세 실거래가 자료.</p>', body, flags=re.S)
assert 'data-draw' not in body.replace('data-draw=""',''), re.findall(r'data-draw="[^"]+"', body)[:5]
css = '''
@page { size: A4; margin: 16mm 15mm 16mm 15mm; @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #888; } }
body { font-family: "NanumBarunGothic", sans-serif; color: #191919; font-size: 9.6pt; line-height: 1.6; }
.pf-kicker { font-size: 8.5pt; color: #666; letter-spacing: .03em; }
.pf-title { font-size: 22pt; line-height: 1.25; margin: 4px 0 8px; font-weight: 700; }
.pf-lede { font-size: 11pt; margin: 0 0 8px; }
.pf-meta { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 8.5pt; color: #666; }
.pf-meta b { color: #191919; }
h2 { font-size: 13.5pt; margin: 18px 0 6px; border-bottom: 1.5px solid #257de0; padding-bottom: 3px; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 0 0 4px; break-after: avoid; }
.pf-card { border: 1px solid #ddd; border-radius: 6px; padding: 10px 12px; background: #fafafa; break-inside: avoid; }
.pf-summary { margin-top: 12px; border-left: 4px solid #257de0; }
.pf-summary h2 { border: none; margin-top: 0; }
.pf-summary ol { margin: 4px 0 0; padding-left: 1.3em; }
.pf-kpis { display: flex; gap: 8px; margin-top: 10px; }
.pf-kpis .pf-card { flex: 1; padding: 8px 10px; }
.pf-kpi-label { font-size: 7.8pt; color: #666; }
.pf-kpi-value { font-size: 17pt; font-weight: 700; margin: 2px 0; }
.pf-kpi-sub { font-size: 7.5pt; color: #666; }
section { margin-top: 6px; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; }
th, td { text-align: left; padding: 5px 7px; border-bottom: 1px solid #e3e3e3; vertical-align: top; }
th { color: #666; font-weight: 700; font-size: 8pt; background: #f3f6fa; }
tr { break-inside: avoid; }
td.pf-k { white-space: nowrap; font-weight: 700; }
.pf-badge { display: inline-block; padding: 1px 6px; border-radius: 99px; font-size: 7.8pt; white-space: nowrap; border: 1px solid currentColor; }
.pf-ok { color: #0a7d24; } .pf-warn { color: #b26b00; } .pf-bad { color: #c62828; }
.pf-muted { color: #555; }
.pf-section-lede { color: #555; margin-top: 0; }
.pf-chart-card { margin-top: 10px; }
.pf-chart-note { font-size: 8pt; color: #666; margin: 0 0 4px; }
.pf-img { width: 100%; display: block; }
.pf-two { display: flex; gap: 8px; }
.pf-two > .pf-card { flex: 1; }
.pf-two .pf-chart-card { margin-top: 10px; }
.pf-cap { font-size: 8.4pt; margin: 6px 0 0; line-height: 1.55; }
.pf-steps { display: flex; flex-wrap: wrap; gap: 8px; }
.pf-steps > .pf-card { flex: 1 1 45%; }
.pf-steps p { margin: 0; font-size: 8.8pt; }
ul, ol { margin: 4px 0; padding-left: 1.3em; }
li { margin-bottom: 2px; }
.pf-appendix { margin-top: 10px; border-top: 1px dashed #ccc; padding-top: 8px; }
dl { margin: 4px 0 0; } dt { font-weight: 700; margin-top: 5px; } dd { margin: 1px 0 0 0; color: #555; }
code { font-family: "NanumGothicCoding", monospace; font-size: 8.5pt; }
#results h2 { break-before: auto; }
.pf-img { max-height: 92mm; object-fit: contain; }
.pf-two { display: block; }
.pf-two > .pf-card { margin-top: 10px; }

'''
html = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>서울 아파트 전세 소멸 분석 포트폴리오</title><style>{css}</style></head><body>{body}</body></html>'
open('pdf/portfolio.html', 'w').write(html)
HTML(string=html, base_url='/').write_pdf('pdf/portfolio.pdf')
print('ok')
