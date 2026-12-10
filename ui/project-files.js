/* GateCar V2 document storage + ordinary browser downloads. */
(() => {
  function create({normalize,status,warn}){
    let revision=null,branch='',pending=null,active=null;
    const tab=crypto.randomUUID();
    async function open(){
      try{
        const r=await window.PVCBridge.request('draft',{op:'open'});revision=r.revision;
        status(r.draft?'已恢复项目草稿':'示例工程',r.path);return r.draft?normalize(r.draft):null;
      }catch(e){status('读取草稿失败',e.message);warn(e.message);throw e;}
    }
    function pump(){
      if(!active&&pending){
        active=(async()=>{
          while(pending){
            const draft=pending;pending=null;
            try{
              const r=await window.PVCBridge.request('draft',{op:'save',draft,revision,branch,tab},true);
              if(r.branch&&!branch)warn('另一窗口更新了草稿，本页已保留为独立副本。请下载工程备份。');
              branch=r.branch;revision=r.revision;
              if(!pending)status(branch?'已保存副本':'已保存到项目',r.path);
            }catch(e){if(!pending)pending=draft;status('保存失败',e.message);warn(e.message);throw e;}
          }
        })().finally(()=>{active=null;});
      }
      return active||Promise.resolve();
    }
    function save(draft){pending=structuredClone(draft);status('正在保存…');void pump().catch(()=>{});}
    async function flush(){do{await pump();}while(pending||active);}
    window.addEventListener('pagehide',()=>{if(pending)void window.PVCBridge.request('draft',{op:'save',draft:pending,revision,branch,tab},true).catch(()=>{});});
    return {open,save,flush,online:true};
  }
  async function output(kind,name,make){
    const content=await make(),png=kind==='track-png';
    const blob=png?content:new Blob([JSON.stringify(content,null,2)+'\n'],{type:'application/json'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
    return {filename:name,path:name};
  }
  window.GateCarFiles={create,output};
})();
