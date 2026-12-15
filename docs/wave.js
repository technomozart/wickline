// An illustration of voice patterns. No microphone or market-data connection.
(() => {
  const canvas = document.querySelector('#ribbon');
  const ctx = canvas.getContext('2d');
  const toggle = document.querySelector('#motion');
  if (!ctx) { toggle.hidden = true; return; }
  const backdrop = document.createElement('canvas');
  const g = backdrop.getContext('2d');
  const tau = 2*Math.PI;
  let w, h, scale, t = 0, last = 0, frameId, visible = true;
  const preference = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = preference.matches;
  function resize() {
    w = canvas.clientWidth; h = canvas.clientHeight;
    scale = Math.min(2, devicePixelRatio || 1);
    if (!w || !h) return;
    canvas.width = backdrop.width = Math.round(w*scale);
    canvas.height = backdrop.height = Math.round(h*scale);
    for (const c of [ctx,g]) c.setTransform(scale,0,0,scale,0,0);
    const center = h*.441;
    let halo = g.createRadialGradient(w*.53,center,0,w*.53,center,w*.52);
    halo.addColorStop(0,'#4268196b');halo.addColorStop(.55,'#30541830');halo.addColorStop(1,'#09100a00');
    g.fillStyle=halo;g.fillRect(0,0,w,h);
    const step = Math.max(34,Math.round(w/15));
    for(let i=-9;i<10;i++)for(let j=-7;j<8;j++){
      const x=w*.51+i*step,y=center+j*step;
      const alpha=Math.max(0,1-((x-w*.52)/(w*.54))**2-((y-center)/(h*.455))**2);
      if (!alpha) continue;
      g.fillStyle='rgba(171,220,132,'+(alpha*.105)+')';
      g.fillRect(x,y,step,.8);g.fillRect(x,y,.8,step);
      g.fillStyle='rgba(214,255,164,'+(alpha*.34)+')';
      g.fillRect(x-1,y-1,2,2);
      if (i%3===0 && j%2===0){g.fillRect(x-4,y,9,1);g.fillRect(x,y-4,1,9)}
    }
    // Hand-composed candles give the sound wave a second silhouette.
    const values=[58,55,60,57,52,49,45,48,43,38,40,35,39,47,43,46,52,55,51,47,40,33,35,31,25,22,27,30,26,32,34,43,41,46,53,49,50,45,42,47,44,42,46,47,44,46,44];
    const dy=Math.min(h,w*.81)/100, dx=w*.019;
    for(let i=0;i<values.length-1;i++) {
      const x=w*.095+i*dx, y=center+(values[i]-46)*dy, next=center+(values[i+1]-46)*dy;
      const up=next<y, a = Math.pow(Math.sin(Math.PI*i/values.length),.8);
      const b=Math.min(y,next), len=Math.max(1.6,Math.abs(next-y)), wick=dy*(1.65+2.6*(.5+.5*Math.cos(i*3.7)));
      g.fillStyle=up?'rgba(186,255,106,'+a*.38+')':'rgba(163,198,162,'+a*.19+')';
      g.fillRect(x,b-wick,1,len+wick*1.8);
      g.fillRect(x-dx*.23,b,dx*.46,len);
    }
    const edge=g.createLinearGradient(0,0,0,h);
    edge.addColorStop(0,'transparent');edge.addColorStop(.14,'black');
    edge.addColorStop(.76,'black');edge.addColorStop(1,'transparent');
    g.globalCompositeOperation='destination-in';g.fillStyle=edge;g.fillRect(0,0,w,h);
    draw();
  }
  function draw(){
    ctx.clearRect(0,0,w,h);ctx.drawImage(backdrop,0,0,w,h);
    const amp=Math.min(h*.313,w*.22),cy=h*.441;
    const n=Math.round(w/3)+10, count=w<600?66:100;
    const grad=ctx.createLinearGradient(0,0,w,0);
    ['#83c8a2','#a2f36d','#dbff77','#bcff4a','#a1f96d','#80e6ae','#89d691'].forEach((v,i)=>grad.addColorStop(i/6,v));
    ctx.save();ctx.globalCompositeOperation='lighter';ctx.strokeStyle=grad;
    for(let j=0;j<count;j++){
      const s=j/(count-1),f=s-.5, a=f*3.85+.42*Math.sin(t*.56);
      ctx.lineWidth=j%8===0?1.1:.72;
      ctx.globalAlpha=.17+.4*Math.pow(Math.abs(f)*2,2)+.095*Math.sin(a*2+1+t*.65);
      ctx.beginPath();
      for(let i=0;i<=n;i++){
        const u=i/n,x=u*w,env=Math.sin(u*Math.PI)**1.55;
        const phase=u*tau*1.9 - t*.37+.53 + f*1.16;
        const twist=u*tau*1.16+t*.24+a;
        const base=.7*Math.sin(phase)*(.34+.72*env)+.16*Math.sin(phase*2-.55+t*.2);
        const bend=.69*Math.cos(twist)*Math.sin(phase*.71+f+1.25);
        const y=cy + amp*env*(base+bend+.13*Math.sin(phase*2.3+f*2.6+t*.85));
        const xx=x+amp*env*.39*Math.cos(twist+.3);
        if(!i)ctx.moveTo(xx,y);else ctx.lineTo(xx,y);
      }
      ctx.stroke();
    }
    ctx.restore();
    // Thin energy trace and an illuminated playhead.
    const px=w*(.49+.17*Math.sin(t*.55+.2));
    ctx.fillStyle='#d4ff9690';
    for(let i=0;i<w;i+=5)ctx.fillRect(i,cy,.9,1);
    const glow=ctx.createRadialGradient(px,cy,0,px,cy,23);
    glow.addColorStop(0,'#edffd5');glow.addColorStop(.18,'#caff7494');glow.addColorStop(1,'#aaff4400');
    ctx.fillStyle=glow;ctx.fillRect(px-24,cy-24,48,48);
    ctx.fillStyle='#f8ffe2';ctx.beginPath();ctx.arc(px,cy,3,0,tau);ctx.fill();
  }
  function animate(now){
    if(now-last>32){
      t+=Math.min(.065,(now-last)/1000);
      draw(); last=now;
    }
    frameId=requestAnimationFrame(animate);
  }
  function sync(){
    cancelAnimationFrame(frameId);
    const label=paused?'Play waveform':'Pause waveform';
    toggle.classList.toggle('paused',paused);toggle.title=label;toggle.setAttribute('aria-label',label);
    if(!paused&&visible&&!document.hidden){last=performance.now();frameId=requestAnimationFrame(animate)}
  }
  toggle.addEventListener('click',()=>{paused=!paused;sync()});
  preference.addEventListener('change',()=>{paused=preference.matches;sync()});
  document.addEventListener('visibilitychange',sync);
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync()}).observe(canvas);
  resize();sync();
})();
