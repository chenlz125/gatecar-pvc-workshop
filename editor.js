export function mount(ctx) {
  const button=document.createElement('button');
  button.type='button';button.textContent='PVC 赛道工作室';
  (document.querySelector('.primary-nav')||ctx.element).append(button);
  const dialog=document.createElement('dialog');
  dialog.setAttribute('aria-label','PVC 赛道工作室');
  dialog.style.cssText='width:98vw;max-width:1800px;height:96vh;max-height:100vh;padding:0;border:1px solid #9db5bf;border-radius:8px;overflow:hidden;background:#edf3f6';
  const bar=document.createElement('header');
  bar.style.cssText='display:flex;align-items:center;justify-content:space-between;padding:6px 16px;background:#183344;color:white;height:40px;box-sizing:border-box';
  const title=document.createElement('strong');title.textContent='PVC 赛道工作室 · 元件拼装与相机预览';
  const close=document.createElement('button');close.type='button';close.textContent='关闭';
  close.style.cssText='position:static;min-height:28px;height:28px;padding:2px 12px;background:white;color:#183344;border:1px solid #9db5bf;border-radius:4px;font-size:14px;flex:none';
  bar.append(title,close);
  const frame=document.createElement('iframe');frame.title='PVC 元件赛道编辑器';
  // V2 code plugins are trusted same-origin code. ESM/Three.js need this origin;
  // this iframe is a layout boundary, not an OS or security sandbox.
  frame.style.cssText='display:block;width:100%;height:calc(100% - 40px);border:0';
  dialog.append(bar,frame);document.body.append(dialog);
  const dispose=()=>frame.contentWindow?.dispatchEvent(new Event('pvc:dispose'));
  ctx.cleanup(()=>{dispose();button.remove();dialog.remove();});
  ctx.listen(button,'click',()=>{
    if(!frame.getAttribute('src')){
      const url=new URL('./ui/index.html',import.meta.url);
      url.searchParams.set('service',ctx.service);url.searchParams.set('generation',ctx.generation);
      frame.src=url.href;
    }
    if(!dialog.open)dialog.showModal();
  });
  ctx.listen(close,'click',()=>dialog.close());
  ctx.listen(dialog,'close',dispose);
  ctx.listen(window,'message',async event=>{
    if(event.source!==frame.contentWindow||event.origin!==location.origin||!dialog.isConnected)return;
    if(event.data?.type==='pvc:close')dialog.close();
    if(event.data?.type==='pvc:applied'){
      try{
        const [scene,state]=await Promise.all([ctx.get('/api/track'),ctx.get('/api/state')]);
        ctx.emit('scene.changed',scene);
        // The full workbench has its own native iframe. Its public vehicle
        // event resynchronizes that workspace, including refreshTrack(), while
        // retaining the current model and the code editor's document lifetime.
        const model=state.engine?.drive_model;
        if(model==='differential'||model==='front_steer')ctx.emit('workbench.vehicle',{model});
      }
      catch(error){title.textContent='赛道已应用，视图刷新失败：'+error.message;return;}
      dialog.close();ctx.emit('workbench.navigate',{route:'simulation',section:'run'});
    }
  });
}
