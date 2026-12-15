"""Offline HTML report for the dynamic tube DMPC adaptation: summary, replay, curves."""
import html
import json

PAPER = {'static': dict(t_finish=42.2, t_solve_max_ms=226.32, t_average_ms=0.97, d_min=0.4985, s_margin=24.62),
         'dynamic': dict(t_finish=49.2, t_solve_max_ms=43.82, t_average_ms='1.46 (Bảng 2) / 2.95 (văn bản)',
                         d_min=0.4062, s_margin=1.54)}


def _fmt(v, digits=3):
    if v is None:
        return '—'
    if isinstance(v, float):
        return f'{v:.{digits}f}'
    return html.escape(str(v))


def _curve(values, times, threshold=None, label='', ymin=None):
    pts = [(t, v) for t, v in zip(times, values) if v is not None]
    if not pts:
        return ''
    W, H, pad = 640, 200, 36
    t0, t1 = pts[0][0], pts[-1][0] or 1
    lo = min(v for _, v in pts) if ymin is None else ymin
    hi = max(v for _, v in pts)
    if threshold is not None:
        lo, hi = min(lo, threshold), max(hi, threshold)
    hi = hi if hi > lo else lo + 1
    sx = lambda t: pad + (t - t0) / max(t1 - t0, 1e-9) * (W - 2 * pad)
    sy = lambda v: H - pad - (v - lo) / (hi - lo) * (H - 2 * pad)
    path = ' '.join(f'{sx(t):.1f},{sy(v):.1f}' for t, v in pts)
    thr = (f'<line x1="{pad}" x2="{W-pad}" y1="{sy(threshold):.1f}" y2="{sy(threshold):.1f}" '
           f'stroke="#c0392b" stroke-dasharray="5 4"/><text x="{W-pad}" y="{sy(threshold)-4:.1f}" '
           f'text-anchor="end" font-size="11" fill="#c0392b">ngưỡng {threshold}</text>') if threshold is not None else ''
    return (f'<figure><figcaption>{html.escape(label)}</figcaption><svg viewBox="0 0 {W} {H}" width="100%">'
            f'<rect x="{pad}" y="{pad}" width="{W-2*pad}" height="{H-2*pad}" fill="none" stroke="#ccc"/>'
            f'<polyline points="{path}" fill="none" stroke="#2c6fbb" stroke-width="1.5"/>{thr}'
            f'<text x="{pad}" y="{H-8}" font-size="11">{t0:.1f} s</text>'
            f'<text x="{W-pad}" y="{H-8}" font-size="11" text-anchor="end">{t1:.1f} s</text>'
            f'<text x="4" y="{pad+4}" font-size="11">{hi:.2f}</text><text x="4" y="{H-pad}" font-size="11">{lo:.2f}</text>'
            f'</svg></figure>')


def render(result, config, scenario_name, title):
    s = result['summary']
    steps = result['steps']
    times = [r['t'] for r in steps]
    paper = PAPER.get(scenario_name, {})
    rows = [
        ('Hoàn thành', f"{s['reached']}/{s['agents']}", '—'),
        ('t_finish (s)', _fmt(s['t_finish'], 1), _fmt(paper.get('t_finish'))),
        ('Thời gian giải QP max (ms)', _fmt(1e3 * s['solve_time']['max'] if s['solve_time']['max'] else None, 2), _fmt(paper.get('t_solve_max_ms'))),
        ('Thời gian giải QP TB (ms)', _fmt(1e3 * s['solve_time']['mean'] if s['solve_time']['mean'] else None, 2), _fmt(paper.get('t_average_ms'))),
        ('Lập + giải QP TB (ms)', _fmt(1e3 * s['plan_time']['mean'] if s['plan_time']['mean'] else None, 2), '—'),
        ('d_min tại các bước (m)', _fmt(s['d_min_knots'], 4), _fmt(paper.get('d_min'), 4)),
        ('d_min liên tục trong bước (m)', _fmt(s['d_min_continuous'], 4), '—'),
        ('s_margin tại các bước (%)', _fmt(s['s_margin_knots'], 2), _fmt(paper.get('s_margin'), 2)),
        ('Khoảng hở tâm UAV tới thành tube nhỏ nhất (m)', _fmt(s['min_wall_clearance'], 4), '> 0 (Hình 7, 10)'),
        ('Số kế hoạch có điểm dự báo ra ngoài tube', _fmt(s['plans_leaving_tube']), '—'),
        ('Khoảng cách tâm UAV tới bề mặt vật cản nhỏ nhất (m)', _fmt(s['min_agent_obstacle_surface'], 4), 'bài không báo'),
        ('Khoảng hở tube hiệu dụng – vật cản nhỏ nhất (m)', _fmt(s['min_tube_obstacle_clearance'], 4), 'bài không báo'),
        ('Tốc độ / gia tốc lớn nhất', f"{_fmt(s['max_speed'])} m/s / {_fmt(s['max_input'])} m/s²", '≤ 1 / ≤ 3'),
        ('Trạng thái QP', html.escape(json.dumps(s['qp_status'], ensure_ascii=False)), '—'),
        ('Lần dùng phương án phanh khi QP thất bại', _fmt(s['fallbacks']), '—'),
    ]
    table = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in rows)
    walls = [min(r['wall']) for r in steps]
    failures = [sum(st != 'optimal' for st in r['statuses']) for r in steps]
    curves = (_curve([r['d_min'] for r in steps], times, config['dmpc']['r_min_prime'], 'Khoảng cách nhỏ nhất giữa các UAV (m)')
              + _curve(walls, times, 0.0, 'Khoảng hở nhỏ nhất từ tâm UAV tới thành tube hiệu dụng (m)')
              + _curve([sum(r['active']) for r in steps], times, None, 'Tổng số hàng xóm được kích hoạt BVC', 0)
              + _curve(failures, times, None, 'Số QP thất bại trong bước', 0))
    data = json.dumps(dict(frames=result['frames'], geometry=result['geometry'],
                           r=config['dmpc']['r_min_prime'] / 2), separators=(',', ':'))
    return f'''<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1100px;margin:auto;padding:16px;color:#222}}
table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:4px 8px;font-size:14px}}
canvas{{border:1px solid #ccc;width:100%}}figure{{margin:8px 0}}figcaption{{font-size:13px;color:#555}}
.note{{font-size:13px;color:#555}}</style></head><body>
<h1>{html.escape(title)}</h1>
<p class="note">Adaptation 2D tự hiện thực theo Dai, Liao, Chen (Drones 2026, 10(3), 177). Tham số bài không công bố là lựa chọn
ghi trong resolved_config.json; không phải tái hiện chính xác. Thời gian đo bằng Python/numpy trên máy này, không so trực tiếp với MATLAB của tác giả.</p>
<h2>Tóm tắt so với Bảng 2</h2><table><tr><th>Chỉ số</th><th>Lần chạy này</th><th>Bài báo</th></tr>{table}</table>
<h2>Replay</h2>
<div><button id="play">Chạy</button> <input id="slider" type="range" min="0" value="0" style="width:60%"> <span id="clock"></span></div>
<canvas id="view" width="1100" height="520"></canvas>
<p class="note">Đường đậm: đường tâm hiện tại; nét đứt xám: đường tâm danh định; đỏ: thành tube hiệu dụng (tâm UAV phải nằm trong);
vòng xanh: bán kính r'_min/2 quanh UAV; đỏ đặc: vật cản; xanh lá: bao lồi cục bộ của hai UAV được chọn; x: đích.</p>
<h2>Diễn biến</h2>{curves}
<script>
const D={data};const F=D.frames,G=D.geometry;const cv=document.getElementById('view'),cx=cv.getContext('2d');
let cl=G.nominal;const all=[...G.nominal];F.forEach(f=>{{if(f.centreline)all.push(...f.centreline);f.obstacles.forEach(o=>all.push(o));}});
let x0=Math.min(...all.map(p=>p[0]))-1.5,x1=Math.max(...all.map(p=>p[0]))+1.5,y0=Math.min(...all.map(p=>p[1]))-1.5,y1=Math.max(...all.map(p=>p[1]))+1.5;
const sc=Math.min(cv.width/(x1-x0),cv.height/(y1-y0));const X=x=>(x-x0)*sc,Y=y=>cv.height-(y-y0)*sc;
function walls(c){{const L=[],R=[];for(let i=0;i<c.length;i++){{const a=c[Math.max(0,i-1)],b=c[Math.min(c.length-1,i+1)];let tx=b[0]-a[0],ty=b[1]-a[1];const n=Math.hypot(tx,ty)||1;tx/=n;ty/=n;const r=G.rtube[i];L.push([c[i][0]-ty*r,c[i][1]+tx*r]);R.push([c[i][0]+ty*r,c[i][1]-tx*r]);}}return[L,R];}}
function line(p,style,w,dash){{cx.beginPath();cx.strokeStyle=style;cx.lineWidth=w;cx.setLineDash(dash||[]);p.forEach((q,i)=>i?cx.lineTo(X(q[0]),Y(q[1])):cx.moveTo(X(q[0]),Y(q[1])));cx.stroke();cx.setLineDash([]);}}
const centres=[];let cur=G.nominal;F.forEach(f=>{{if(f.centreline)cur=f.centreline;centres.push(cur);}});
function draw(k){{const f=F[k];cx.clearRect(0,0,cv.width,cv.height);line(G.nominal,'#aaa',1,[4,4]);const c=centres[k];line(c,'#333',1.5);const w=walls(c);line(w[0],'#d33',1.5);line(w[1],'#d33',1.5);
Object.values(f.hulls||{{}}).forEach(h=>{{line([...h,h[0]],'#2a2',1.5);}});
f.obstacles.forEach((o,i)=>{{cx.beginPath();cx.fillStyle='rgba(230,80,80,.75)';cx.arc(X(o[0]),Y(o[1]),G.obstacle_radius[i]*sc,0,7);cx.fill();}});
G.goals.forEach(g=>{{cx.strokeStyle='#888';cx.beginPath();cx.moveTo(X(g[0])-3,Y(g[1])-3);cx.lineTo(X(g[0])+3,Y(g[1])+3);cx.moveTo(X(g[0])-3,Y(g[1])+3);cx.lineTo(X(g[0])+3,Y(g[1])-3);cx.stroke();}});
f.agents.forEach((a,i)=>{{cx.beginPath();cx.strokeStyle='#2c6fbb';cx.arc(X(a[0]),Y(a[1]),D.r*sc,0,7);cx.stroke();cx.beginPath();cx.fillStyle=(f.hulls&&f.hulls[i])?'#d35400':'#2c6fbb';cx.arc(X(a[0]),Y(a[1]),2.5,0,7);cx.fill();}});
document.getElementById('clock').textContent='t = '+f.t.toFixed(1)+' s';}}
const sl=document.getElementById('slider');sl.max=F.length-1;sl.oninput=()=>draw(+sl.value);let timer=null;
document.getElementById('play').onclick=()=>{{if(timer){{clearInterval(timer);timer=null;return;}}if(+sl.value>=F.length-1)sl.value=0;timer=setInterval(()=>{{if(+sl.value>=F.length-1){{clearInterval(timer);timer=null;return;}}sl.value=+sl.value+1;draw(+sl.value);}},60);}};
draw(0);
</script></body></html>'''
