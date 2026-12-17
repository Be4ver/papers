"""Optional offline browser test. Only local Chromium and Playwright are needed."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import argparse,json
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--executable')
p.add_argument('--captures',action='store_true')
a=p.parse_args()
with sync_playwright() as pw:
    opt={'executable_path':a.executable} if a.executable else {}
    b=pw.chromium.launch(headless=True,**opt)
    page=b.new_page(viewport={'width':1400,'height':940})
    errors=[];external=[]
    page.on('pageerror',lambda x:errors.append(str(x)))
    page.on('request',lambda x:external.append(x.url) if not x.url.startswith('file:') else None)
    page.goto((root/'report/explore.html').as_uri())
    initial=page.locator('#summary').inner_text()
    assert '1.610×' in initial and '10.278' in initial,initial
    def capture(stage):
        if a.captures:page.screenshot(path=root/f'tmp/{stage}.png')
    capture('large')
    score=page.evaluate("""()=>{
      let states=0,rows=0
      const opts=id=>Array.from(document.getElementById(id).options,x=>x.value)
      const set=(id,v)=>{const el=document.getElementById(id);el.value=v;el.dispatchEvent(new Event('change'))}
      const unique=new Set()
      for (let g of opts('group')){
        set('group',g)
        for(let j of opts('law')){
          set('law',j)
          for(let m of opts('shape')){
            set('shape',m)
            const stamp=JSON.stringify([g,j,m])
            if(unique.has(stamp))throw Error('repeated group')
            unique.add(stamp)
            for(let f of opts('threshold')){
               set('threshold',f);states++
               const records=document.querySelectorAll('#body tr')
               const contents=document.getElementById('body').innerText+document.getElementById('summary').innerText
               if(!records.length || /undefined|NaN|Infinity/.test(contents))throw Error(stamp+' missing fields')
               const d=groups.find(o=>o.group===g&&o.label===m&&o.law===j)
               if(d.data.length!==records.length)throw Error(stamp+' unmatched records')
               if(f==='any')rows+=records.length
               const valid=d.data.filter(q=>q[8]===0&&q[7]!==null&&(f==='any'||q[7]<=Number(f)))
               if(valid.length!==document.querySelectorAll('#body td.good').length)throw Error(stamp+' eligibility')
            }
          }
        }
      }
      return [states,rows,unique.size]
    }""")
    assert score==[1194,2787,199],score
    page.locator('#group').select_option('等精度对照')
    page.locator('#law').select_option('消去 A')
    page.locator('#threshold').select_option('0.00001')
    assert '0 / 15' in page.locator('#summary').inner_text()
    page.locator('#law').select_option('尺度 10⁵')
    assert '非有限' in page.locator('#body').inner_text()
    page.locator('#group').select_option('未调优尺寸')
    page.locator('#law').select_option('反号配对')
    page.locator('#shape').select_option('1280 × 1280 × 1280')
    assert '0 / 14' in page.locator('#summary').inner_text()
    page.locator('#group').select_option('主试验')
    page.locator('#law').select_option('连续 492 次')
    assert '1.580×' in page.locator('#summary').inner_text()
    page.locator('#law').select_option('完整设备')
    page.locator('#shape').select_option('8192 × 8192 × 8192')
    page.locator('#threshold').select_option('0.000001')
    assert '未达标' in page.locator('#summary').inner_text()
    for width in [320,375,704,760,1024,1366]:
        page.set_viewport_size({'width':width,'height':870})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if width==375:capture('mobile')
    page.emulate_media(color_scheme='dark')
    capture('dark')
    assert not errors and not external,(errors[:2],external)
    b.close()
    print(json.dumps(dict(states=score[0],rows=score[1],groups=score[2],page_errors=errors,external_requests=external)))
