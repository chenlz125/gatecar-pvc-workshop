"""An already-open native viewport must display the newly applied geometry."""
import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright,expect
from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import
from test_integration import HOST,config,install


@pytest.mark.parametrize('plugin',['pvc','needle'])
@pytest.mark.parametrize('engine',['differential','front_steer'])
def test_apply_refreshes_open_native_viewport(tmp_path,plugin,engine):
    scene=os.environ.get('PVC_SCENE_PLUGIN_ROOT')
    if plugin=='needle' and not scene:pytest.skip('Set PVC_SCENE_PLUGIN_ROOT')
    with Application(config(tmp_path,engine),HOST/'examples') as app,sync_playwright() as p:
        runtime=install(app,tmp_path)
        if scene:
            runtime.plugins.install(normalize_import(Path(scene)))
            runtime.plugin_host.rescan()
            assert runtime.plugin_host.enable('thread-the-needle')
        browser=p.chromium.launch()
        try:
            page=browser.new_page(viewport={'width':1440,'height':1000})
            endpoint=app.kernel.root.get('transport.http').endpoint
            page.goto(endpoint)
            page.wait_for_function('()=>window.__gatecarWorkbench?.ready',timeout=30000)
            native=page.frame_locator('iframe[data-workbench-page="simulation"]')
            native.locator('body').evaluate('()=>window.__threewheelTest.setView("3d")')
            before=native.locator('body').evaluate('()=>window.__threewheelTest.track.title')
            if plugin=='pvc':
                page.get_by_role('button',name='PVC 赛道工作室',exact=True).click()
                editor=page.frame_locator('iframe[title="PVC 元件赛道编辑器"]')
                expect(editor.locator('#board')).to_have_attribute('data-ready','true')
                editor.locator('#newMenu summary').click();editor.locator('#newOval').click()
                editor.get_by_label('赛道名称',exact=True).fill('视图同步验收椭圆')
                editor.get_by_label('赛道名称',exact=True).press('Tab')
                editor.locator('#tryTrack').click()
                expect(page.get_by_role('dialog',name='PVC 赛道工作室',exact=True)).not_to_be_visible()
            else:
                page.get_by_role('button',name='场地工作室',exact=True).click()
                editor=page.frame_locator('iframe[title="场地编辑器"]')
                expect(editor.locator('#apply-map')).to_be_visible()
                editor.locator('#apply-map').click()
                expect(editor.locator('#status')).to_contain_text('场地已应用并复位')
                page.get_by_role('dialog',name='穿针引线场地工作室').get_by_role('button',name='关闭',exact=True).click()
            actual=page.request.get(endpoint+'/api/track').json()
            assert actual['title']!=before
            expect(native.locator('#mapTitle')).to_contain_text(actual['title'],timeout=8000)
            native_frame=page.locator('iframe[data-workbench-page="simulation"]').element_handle().content_frame()
            native_frame.wait_for_function('sha=>window.__threewheelTest?.track?.source_map_sha256===sha && window.__threewheelTest.get3d().sourceMapSHA256===sha',
                                           arg=actual['source_map_sha256'],timeout=10000)
            shown=native.locator('body').evaluate('()=>({title:window.__threewheelTest.track.title,sha:window.__threewheelTest.track.source_map_sha256,length:window.__threewheelTest.state.route_length_m})')
            assert shown['title']==actual['title'] and shown['sha']==actual['source_map_sha256']
            assert shown['length']==pytest.approx(actual['length_m'])
            diagnostics=native.locator('body').evaluate('()=>window.__threewheelTest.get3d()')
            assert diagnostics['sourceMapSHA256']==actual['source_map_sha256']
            assert diagnostics['roadPolygons']==len(actual['road']['polygons'])
            output=Path(os.environ.get('PVC_EVIDENCE_DIR',str(tmp_path/'evidence')))
            output.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(output/f'{plugin}-{engine}-applied.png'))
        finally:browser.close()
