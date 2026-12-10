"""Acceptance in an unmodified host, including side-by-side scene studio navigation."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import
from test_integration import HOST, config, install

MEASURE=(Path(__file__).parent/'measure_labels.js').read_text(encoding='utf-8')


def check_labels(frame):
    root=frame.locator('.board-frame')
    result=root.evaluate(MEASURE)
    assert result['count']>=2,result
    assert not result['outside'] and not result['overlaps'],result
    return result


def test_browser_workflow(tmp_path):
    from playwright.sync_api import sync_playwright, expect
    output = Path(os.environ.get('PVC_EVIDENCE_DIR',str(tmp_path/'evidence')))
    output.mkdir(parents=True,exist_ok=True)
    with Application(config(tmp_path),HOST/'examples') as app, sync_playwright() as p:
        runtime = install(app,tmp_path)
        scene = os.environ.get('PVC_SCENE_PLUGIN_ROOT')
        if scene:
            runtime.plugins.install(normalize_import(Path(scene)))
            runtime.plugin_host.rescan()
            assert runtime.plugin_host.enable('thread-the-needle')
        browser=p.chromium.launch()
        try:
            page=browser.new_page(viewport={'width':1600,'height':1050},accept_downloads=True)
            page.set_extra_http_headers({'Cache-Control':'no-cache'})
            errors=[]
            external=[]
            popups=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
            endpoint=app.kernel.root.get('transport.http').endpoint
            def request(req):
                if '/ui/index.html' in req.frame.url and urlsplit(req.url).scheme in ('http','https') and urlsplit(req.url).netloc!=urlsplit(endpoint).netloc:
                    external.append(req.url)
            page.on('request',request)
            page.on('popup',lambda popup:popups.append(popup.url))
            page.goto(endpoint)
            launch=page.get_by_role('button',name='PVC 赛道工作室',exact=True)
            launch.wait_for(state='visible',timeout=30000)
            assert launch.evaluate('(b)=>b.parentElement.matches(".primary-nav")')
            if scene:
                lab=page.get_by_role('button',name='场地工作室',exact=True)
                lab.wait_for(state='visible')
                assert lab.evaluate('(b)=>b.parentElement.matches(".primary-nav")')
            page.screenshot(path=str(output/'pvc-navigation.png'))
            launch.click()
            dialog=page.get_by_role('dialog',name='PVC 赛道工作室',exact=True)
            frame=page.frame_locator('iframe[title="PVC 元件赛道编辑器"]')
            expect(frame.locator('#board')).to_have_attribute('data-ready','true',timeout=30000)
            frame.locator('#newMenu summary').click()
            frame.locator('#newOval').click()
            # Change real geometry, verify closure becomes invalid, then undo it.
            frame.locator('#piecePicker').select_option(index=1)
            frame.locator('#prop-length').fill('3.1')
            frame.locator('#prop-length').press('Tab')
            expect(frame.locator('#tryTrack')).to_be_disabled()
            frame.locator('#undo').click()
            expect(frame.locator('#tryTrack')).to_be_enabled()
            frame.get_by_label('赛道名称',exact=True).fill('PVC 验收椭圆')
            frame.get_by_label('赛道名称',exact=True).press('Tab')
            expect(frame.locator('#saveState')).to_have_text('已保存到项目',timeout=10000)
            expect(frame.locator('#tryTrack')).to_be_enabled()
            frame.locator('#fileMenu summary').click()
            with page.expect_download() as download:frame.locator('#saveDraft').click()
            draft=json.loads(Path(download.value.path()).read_text(encoding='utf-8'))
            assert draft['name']=='PVC 验收椭圆' and draft['pieces']
            frame.locator('#fileMenu summary').click()
            with page.expect_download() as download:frame.locator('#exportPng').click()
            assert Path(download.value.path()).read_bytes().startswith(b'\x89PNG')
            desktop_metrics=check_labels(frame)
            # Prove that the metric check finds overflow and intersecting labels.
            frame.locator('.board-frame').evaluate('''root=>{
              for(const [id,left,top,width] of [['overflow',-2,70,30],['overlap-a',20,110,60],['overlap-b',20,110,60],['off-chart',root.clientWidth-2,150,40]]){
                const label=document.createElement('span');label.dataset.metricProbe='';label.id=id;label.textContent='测试标签';
                label.style.cssText=`position:absolute;left:${left}px;top:${top}px;width:${width}px;height:20px`;root.append(label);
              }
            }''')
            bad=frame.locator('.board-frame').evaluate(MEASURE)
            assert {'overflow','off-chart'}.issubset(set(bad['outside'])) and ['overlap-a','overlap-b'] in bad['overlaps'],bad
            frame.locator('[data-metric-probe]').evaluate_all('(nodes)=>nodes.forEach(n=>n.remove())')
            check_labels(frame)
            dialog.screenshot(path=str(output/'pvc-editor.png'))
            frame.locator('#freePreviewButton').click()
            expect(frame.locator('#previewTelemetry canvas')).to_be_visible(timeout=30000)
            expect(frame.locator('#previewTelemetry [data-status]')).to_contain_text('80 × 60',timeout=30000)
            camera=frame.locator('#previewTelemetry canvas')
            before=camera.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(0,0,80,60).data)')
            frame.locator('#previewY').fill('3')
            frame.locator('#previewY').press('Tab')
            page.wait_for_function("()=>{const f=document.querySelector('iframe[title=\"PVC 元件赛道编辑器\"]').contentDocument;return f.querySelector('#previewY').value==='3'}")
            page.wait_for_timeout(500)
            after=camera.evaluate('(c)=>Array.from(c.getContext("2d").getImageData(0,0,80,60).data)')
            assert before!=after
            frame.locator('#previewHome').click()
            frame.locator('#previewTop').click()
            dialog.screenshot(path=str(output/'pvc-preview.png'))
            frame.locator('#previewClose').click()
            frame.locator('#tryTrack').click()
            expect(dialog).not_to_be_visible(timeout=30000)
            state=page.request.get(endpoint+'/api/state').json()
            assert state['engine']['config']['mode']=='demo' and not state['error']
            assert app.kernel.root.get('simulation.session').scene['id'].startswith('pvc_')
            launch.click()
            expect(frame.get_by_label('赛道名称',exact=True)).to_have_value('PVC 验收椭圆')
            # Closing the workroom disposes its WebGL context; reopening preview
            # must render again on a fresh canvas and keep the real camera live.
            frame.locator('#freePreviewButton').click()
            expect(frame.locator('#previewTelemetry [data-status]')).to_contain_text('80 × 60',timeout=30000)
            frame.locator('#previewClose').click()
            dialog.get_by_role('button',name='关闭',exact=True).click()
            page.reload()
            launch.click()
            expect(frame.get_by_label('赛道名称',exact=True)).to_have_value('PVC 验收椭圆',timeout=30000)
            page.set_viewport_size({'width':430,'height':932})
            mobile_metrics=check_labels(frame)
            (output/'label-metrics.json').write_text(json.dumps({'desktop':desktop_metrics,'mobile':mobile_metrics,'injected_errors':bad},ensure_ascii=False,indent=2),encoding='utf-8')
            dialog.screenshot(path=str(output/'pvc-mobile.png'))
            assert frame.locator('body').evaluate('(b)=>b.scrollWidth<=innerWidth+1')
            assert errors==[],errors
            assert external==[] and popups==[]
            assert runtime.plugin_host.disable('pvc-workshop')
            expect(launch).to_have_count(0,timeout=10000)
            expect(dialog).to_have_count(0)
            assert not app.kernel.root.get('simulation.session').snapshot()['error']
        finally:browser.close()
