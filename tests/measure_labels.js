(root) => {
  const container=root.getBoundingClientRect();
  const labels=[...root.querySelectorAll('.board-heading,#scaleLabel,#stretchReadout,[data-metric-probe]')]
    .filter(el=>el.checkVisibility()&&el.textContent.trim())
    .map(el=>({name:el.id||el.className||el.textContent,rect:el.getBoundingClientRect()}))
    .filter(({rect:r})=>r.bottom>container.top&&r.top<container.bottom&&r.right>container.left&&r.left<container.right);
  const outside=labels.filter(({rect:r})=>r.left<container.left-1||r.right>container.right+1||r.top<container.top-1||r.bottom>container.bottom+1).map(x=>x.name);
  const overlaps=[];
  for(let i=0;i<labels.length;i++)for(let j=i+1;j<labels.length;j++){
    const a=labels[i].rect,b=labels[j].rect;
    if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1)
      overlaps.push([labels[i].name,labels[j].name]);
  }
  return {count:labels.length,outside,overlaps};
}
