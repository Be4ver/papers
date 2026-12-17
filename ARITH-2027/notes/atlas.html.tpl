<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; img-src data:">
<title>双乘 GEMM · 910B3 实测对照</title>
<style>
:root{color-scheme:light;--ink:#102f46;--dim:#455d70;--bg:#f6f8fa;--panel:#fff;--edge:#dce5ea;--teal:#006b63;--accent:#0e8174;--orange:#b63c1e;--line:#c5d5df;--blue:#386e97;--focus:#edf8f7}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--ink:#eff5f9;--dim:#acbfce;--bg:#11202b;--panel:#172c3a;--edge:#314957;--teal:#64d5c3;--accent:#6ad5bd;--orange:#f8a483;--line:#355264;--blue:#83bdeb;--focus:#1a393b}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1240px;padding:30px 4vw;margin:auto}
header{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;flex-wrap:wrap;margin-bottom:24px}
h1,h2,p{margin:0}
h1{letter-spacing:-.025em;font-size:clamp(22px,3vw,32px);font-weight:680}
h2{font-size:17px}
.intro{color:var(--teal);font-size:12px;font-weight:700;letter-spacing:.14em}
small,footer,.sub{color:var(--dim);font-size:13px}
a{color:var(--teal);text-underline-offset:4px}
.fields{display:grid;grid-template-columns:1fr 1fr 1.6fr 1fr;gap:14px}
label{min-width:0;color:var(--dim);font-size:13px}
select{display:block;width:100%;margin:5px 0 0;height:45px;border:1px solid var(--line);border-radius:6px;padding:0 9px;background:var(--panel);font:inherit;font-size:14px;color:var(--ink)}
option{background:var(--panel)}
.result{margin:22px 0 17px;display:grid;grid-template-columns:repeat(3,1fr);background:var(--panel);border-radius:10px;border:1px solid var(--edge)}
.result section{padding:16px 20px;min-width:0}
section+section{border-left:1px solid var(--edge)}
.summary{font-size:clamp(18px,2vw,23px);font-weight:620;line-height:1.45;padding:4px 0;word-break:break-word}
.good{color:var(--teal)}
.fail{color:var(--orange)}
.empty{color:var(--dim)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:baseline;justify-content:space-between;margin:23px 0 10px}
.chart{background:var(--panel);border:1px solid var(--edge);border-radius:10px;overflow:hidden}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:right;padding:10px 12px;white-space:nowrap}
th{text-align:right;background:var(--bg);color:var(--dim);font-size:12px;font-weight:600}
td{border-top:1px solid var(--edge)}
th:first-child,td:first-child{text-align:left}
td:first-child{font-weight:560;white-space:normal}
tr.rot td:first-child{color:var(--orange)}
tr.chosen{background:var(--focus)}
td.barcell{width:24%}
.rail{position:relative;height:14px;background:linear-gradient(to bottom,transparent 44%,var(--edge) 44%,var(--edge) 56%,transparent 56%)}
.band,.stem,.dot{display:block;position:absolute;top:50%;transform:translateY(-50%)}
.band{height:4px;background:var(--blue);border-radius:3px}
.dot{width:9px;height:9px;border-radius:50%;margin-left:-4px;background:var(--ink)}
.stem{height:2px;background:var(--line)}
.chosen .band,.chosen .dot{background:var(--accent)}
.rot .band,.rot .dot{background:var(--orange)}
footer{margin-top:16px;overflow-wrap:anywhere}
footer p{margin:5px 0}
.tablebox{overflow-x:auto}
.xs{display:none}
.badge{display:inline-block;border-radius:3px;padding:1px 5px;background:var(--focus);color:var(--teal);margin-left:7px;font-size:11px}
@media(max-width:970px){.fields{grid-template-columns:1fr 1.3fr}.range,.sigma{display:none}td.barcell{width:18%}th,td{padding:9px 8px}.result section{padding:12px}}
@media(max-width:710px){.barcell,.average,.speed{display:none}main{padding:17px 12px}.result{grid-template-columns:1fr}.result section{display:flex;align-items:baseline;gap:6px 12px;flex-wrap:wrap;border-left:none;padding:10px 13px}.result section+section{border-top:1px solid var(--edge)}.result small{font-size:12px}.summary{font-size:18px}.result .hint{margin-left:auto}.xs{display:inline}.fields{gap:9px}.legend{margin-top:14px}header{margin-bottom:17px;gap:8px}table{font-size:13px}th,td{padding:9px 6px}}
@media(max-width:440px){.time{display:none}.fields{grid-template-columns:1fr}.summary{font-size:16px}th,td{font-size:12px;padding:9px 5px}.label{font-size:12px}.timeshort{display:block}.result .hint{width:100%}}
@media(min-width:441px){.timeshort{display:none}}
@media print{body{background:#fff;color:#182c3b}main{padding:0}.fields{display:none}tr,section{break-inside:avoid}select{border:0}.barcell{display:none}}
</style>
</head>
<body>
<main>
<header><div><p class="intro">ASCEND 910B3　 /　 GEMM</p><h1>双乘速度与误差对照</h1></div><small>实机测量　·　三个独立种子　·　<a href="research_report.md">研究报告</a></small></header>
<div class="fields">
<label>试验组<select id="group"></select></label>
<label id="lawlabel"><span id="lawtext">条件</span><select id="law"></select></label>
<label>矩阵 M × N × K<select id="shape"></select></label>
<label>相对 Frobenius 误差上限<select id="threshold">
<option value="0.001">10⁻³</option><option value="0.0001">10⁻⁴</option><option value="0.00001" selected>10⁻⁵</option><option value="0.000001">10⁻⁶</option><option value="0.0000001">10⁻⁷</option><option value="any">仅要求有限</option>
</select></label>
</div>
<div class="result" id="summary" aria-live="polite"></div>
<div class="legend"><h2 id="tabletitle">按实测延迟排序</h2><small id="coverage"></small></div>
<div class="chart"><div class="tablebox"><table><thead id="head"></thead><tbody id="body"></tbody></table></div></div>
<footer><p id="note"></p><p>误差上限检查三个种子的最大相对 Frobenius 误差，每个种子都须有限且达标。抽样组只评价所选输出。缺少同计划精度记录的方案保留计时，不参与达标排序。</p>
<p id="baseline"></p><p>数据来自 <span id="sources"></span>。原始记录与选择规则见报告 §§2、5、7。</p></footer>
<noscript>请在支持 JavaScript 的本地浏览器打开。可直接查看上级目录 results 的 CSV 表。</noscript>
</main>
<script>
'use strict'
const groups=/*DATA*/
const $=id=>document.getElementById(id)
const title={fp:'自研 FP32',fp_asym:'FP32 非对称',fp_nd:'FP32 ND',fp_old:'旧版 FP32',fp_vendor:'厂商 FP32',cast:'单项 FP16',cast_old:'旧版单项',onlyA:'仅补 A',onlyB:'仅补 B',rot:'rot128',rot_old:'旧版 rot128',w64:'W64',L64:'λ=64',L86:'λ=86',L90:'λ=90',scale11:'缩放三项 2048',adaptive:'保护缩放三项',scaled:'缩放三项',three:'面板三项',three_old:'旧版三项',three_guard:'保护三项',cast_guard:'保护单项',w_guard:'保护 W64',rot_guard:'保护 rot128',rot_mix:'rot128 融合',rot_wave:'rot128 双流',rot_QP128:'rot128 QP128',half_dev:'FP16 含打包',half_nd:'FP16 ND',half_pk:'FP16 已打包'}
const shown=q=>title[q]||q
const select=(id,entries,prior)=>{
 const el=$(id);el.replaceChildren(...Array.from(new Set(entries),v=>new Option(v,v)))
 if(entries.includes(prior))el.value=prior
}
const f32=name=>['fp','fp_nd','fp_asym','fp_old','fp_vendor'].includes(name)
const metric=x=>x===null?'—':(x===0?'0':x.toExponential(3).replace('e+','e'))
const card=(h,v,d,t='')=>'<section><small>'+h+'</small><div class="summary '+t+'">'+v+'</div><small class="hint">'+d+'</small></section>'
const td=(v,c='')=>'<td class="'+c+'">'+v+'</td>'
const th=(v,c='')=>'<th scope="col" class="'+c+'">'+v+'</th>'
function view(){
 const a=groups.find(t=>t.group===$('group').value&&t.law===$('law').value&&t.label===$('shape').value)
 const timed=a.data[0][1]!==null
 const native=a.group==='原生 FP16'
 const limit=$('threshold').value==='any'?Infinity:Number($('threshold').value)
 const q=a.data.map(([key,t,lo,hi,sd,avg,rf,worst,bad,fail])=>({key,t,lo,hi,sd,avg,rf,worst,bad,fail,pass:bad===0&&worst!==null&&worst<=limit})).sort((b,c)=>timed?b.t-c.t:(b.worst??Infinity)-(c.worst??Infinity))
 const ok=q.filter(t=>t.pass), best=ok[0], baseline=q.find(t=>f32(t.key)),eligibleFP=ok.find(t=>f32(t.key)),rot=q.find(t=>t.key==='rot')
 const factor=(den,t)=>den&&t&&t.t?(den.t/t.t).toFixed(3)+'×':'—'
 const isMs=timed&&q.some(k=>k.t>=2000)
 const unit=isMs?'ms':'μs'
 const value=x=>(x/(isMs?1000:1)).toFixed(isMs?3:2)
 const val=x=>value(x)+' '+unit
 const missing=q.filter(t=>t.bad===null).length
 let summary=card('达到上限的方案',ok.length+' / '+q.length,missing?missing+' 项缺匹配精度':'按三种子最坏值检查')
 if(native){const dx=q.find(t=>t.key==='half_nd'),pk=q.find(t=>t.key==='half_pk')
   summary+=card('标准 ND',val(dx.t),'纯矩阵乘')+card('预打包',val(pk.t),'不含打包成本')
 }else if(timed){
   summary+=card('达标方案中最快',best?shown(best.key):'无',best?val(best.t):'没有符合要求的记录',best?'good':'fail')
   const v=rot.pass?factor(eligibleFP,rot):'未达标'
   summary+=card('rot128 对合格 FP32',v,rot.pass?(eligibleFP?shown(eligibleFP.key):'缺合格对照'):'误差或非有限值',rot.pass?'':'fail')
 }else{
   summary+=card('最低最坏误差',q[0].worst!==null?shown(q[0].key):'无有限值',metric(q[0].worst),'good')+
     card('rot128 最坏误差',rot.bad?'非有限':metric(rot.worst),rot.pass?'达标':'未达标',rot.pass?'':'fail')
 }
 $('summary').innerHTML=summary
 $('tabletitle').textContent=timed?'按实测中位延迟排序':'按三种子最坏误差排序'
 $('coverage').textContent=a.coverage+(timed?' · 线段为 P10 至 P90，圆点为中位数':' · 非有限输出单列')
 const scale=Math.max(...q.map(t=>t.hi||0),.00001)
 $('head').innerHTML='<tr>'+th('算法')+(timed?th('延迟区间，0 至 '+val(scale),'barcell')+th('中位 '+unit,'time')+th('P10–P90','range')+th('标准差','sigma')+(native?'':th('倍速','speed')):'')+th('误差中位','average')+th('最坏误差')+th('判定')+'</tr>'
 $('body').innerHTML=q.map(t=>{
   const status=t.bad===null?'未核对':t.bad?'非有限':t.pass?'达标':'超限'
   const decor=t.key==='rot'?'rot':''
   const first=!native&&best&&t.key===best.key
   const mark=first?'<span class="badge">'+(timed?'最快达标':'误差最低')+'</span>':''
   const label=shown(t.key)+mark+(timed?'<small class="timeshort">'+val(t.t)+'</small>':'')
   let cells=td(label)
   if(timed){
     const rail='<div class="rail" aria-hidden="true"><span class="band" style="left:'+t.lo/scale*100+'%;width:'+(t.hi-t.lo)/scale*100+'%"></span><span class="dot" style="left:'+t.t/scale*100+'%"></span></div>'
     cells+=td(rail,'barcell')+td(value(t.t),'time')+td(value(t.lo)+'–'+value(t.hi),'range')+td(value(t.sd),'sigma')
     if(!native)cells+=td(factor(baseline,t),'speed')
   }
   cells+=td(metric(t.rf),'average')+td(t.bad?'非有限':metric(t.worst))+td(status,t.pass?'good':t.bad===null?'empty':'fail')
   return '<tr class="'+decor+(first?' chosen':'')+'">'+cells+'</tr>'
 }).join('')
 $('note').textContent=a.label+'　·　'+a.law+'。'+a.note
 $('baseline').textContent=timed&&!native?'表中倍速使用当组实测最快 FP32（'+shown(baseline.key)+'，'+val(baseline.t)+'）作为分子，保留所有性能结果。上方的 rot128 倍速另要求双方都达标。':''
 $('sources').textContent=a.source
}
function changeLaw(){
 const x=groups.filter(q=>q.group===$('group').value&&q.law===$('law').value)
 select('shape',x.map(q=>q.label),$('shape').value||'8192 × 8192 × 8192')
 view()
}
function changeGroup(){
 const g=$('group').value
 const order=groups.filter(q=>q.group===g).map(q=>q.law)
 $('lawtext').textContent=['主试验','原生 FP16'].includes(g)?'时间口径':'输入分布'
 select('law',order,order.includes($('law').value)?$('law').value:g==='主试验'?'完整设备':g==='未调优尺寸'?'独立随机':'标准正态')
 changeLaw()
}
select('group',groups.map(q=>q.group),'主试验')
$('group').addEventListener('change',changeGroup)
$('law').addEventListener('change',changeLaw)
$('shape').addEventListener('change',view)
$('threshold').addEventListener('change',view)
changeGroup()
</script>
</body></html>
