/* Localized host adapter; no upstream fetch interception or extra HTTP server. */
(() => {
  const q=new URLSearchParams(location.search);
  const registration={service:q.get('service'),generation:Number(q.get('generation'))};
  const prefix='/api/pvc-workshop/';
  async function response(part,data,keepalive=false){
    const body=JSON.stringify({...data,_ui:registration});
    return fetch(prefix+part,{method:'POST',headers:{'Content-Type':'application/json'},body,
      keepalive:keepalive&&new Blob([body]).size<55000,cache:'no-store',signal:AbortSignal.timeout(15000)});
  }
  async function request(part,data,keepalive=false){
    const r=await response(part,data,keepalive),result=await r.json();
    if(!r.ok)throw Error(result.error||'PVC 服务请求失败');
    return result;
  }
  window.PVCBridge={response,request,get:part=>fetch(prefix+part,{cache:'no-store'}),
    close:()=>parent.postMessage({type:'pvc:close'},location.origin),
    applied:()=>parent.postMessage({type:'pvc:applied'},location.origin)};
})();
