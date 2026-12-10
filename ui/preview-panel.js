/* A native GateCar planar camera, not a repackaged USTB controller. */
export async function mountPreviewPanel(host,{onSettings}){
  host.innerHTML=`<h3>GateCar 原生相机</h3>
    <canvas width="80" height="60" aria-label="GateCar 原生平面灰度相机"></canvas>
    <p data-status role="status">等待图像</p>
    <label>相机高度 / m <input aria-label="相机高度" name="camera_h" type="number" min="0.03" max="1" step="0.01" value="0.2"></label>
    <label>俯角 / ° <input aria-label="相机俯角" name="camera_pitch_deg" type="number" min="5" max="85" step="1" value="30"></label>
    <label>水平视场 / ° <input aria-label="相机水平视场" name="camera_hfov_deg" type="number" min="20" max="120" step="1" value="70"></label>
    <p>按位置实时投影白道与斑马线。坡道仅三维展示；取像和试跑均采用宿主平面模型。应用后默认为理想演示，可在仿真中另选视觉控制器。</p>`;
  const canvas=host.querySelector('canvas'),context=canvas.getContext('2d');
  const lifetime=new AbortController();
  for(const el of host.querySelectorAll('input'))el.addEventListener('change',()=>{if(el.checkValidity())onSettings();},{signal:lifetime.signal});
  return {
    getSettings:()=>Object.fromEntries([...host.querySelectorAll('input')].map(el=>[el.name,el.valueAsNumber])),
    clear(message){host.querySelector('[data-status]').textContent=message;context.clearRect(0,0,80,60);},
    render(frame){
      const image=context.createImageData(80,60),pixels=frame.camera.flat();
      pixels.forEach((v,i)=>{image.data.set([v,v,v,255],4*i);});context.putImageData(image,0,0);
      host.querySelector('[data-status]').textContent='80 × 60 · '+(frame.valid?'白道可见':'白道未检出');
    },
    destroy(){lifetime.abort();host.replaceChildren();}
  };
}
