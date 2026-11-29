(function(){
  "use strict";
  const W = 240, H = 860;
  const PATCH = [0.17, 0.28, 0.83, 0.66];
  const ABSTAIN = 0.35;
  const SAMPLE_QUAD = [
    [349.4813537597656, 389.23504638671875],
    [531.3594970703125, 355.5259094238281],
    [652.1505737304688, 1007.2560424804688],
    [470.27239990234375, 1040.965087890625]
  ];

  const $ = (id) => document.getElementById(id);
  const stage = $("stage");
  const sctx = stage.getContext("2d", { willReadFrequently: true });
  const empty = $("stageEmpty");
  const hint = $("hint");
  const runBtn = $("runBtn");
  const quadInfo = $("quadInfo");
  const result = $("result");
  const elapsed = $("elapsed");

  let img = null;
  let quad = [];
  let objectUrl = null;

  function clamp(v, a, b){ return v < a ? a : (v > b ? b : v); }

  function fitCanvas(){
    if(!img) return;
    stage.width = img.naturalWidth;
    stage.height = img.naturalHeight;
    const maxH = 620;
    const s = Math.min(1, maxH / img.naturalHeight, (stage.parentElement.clientWidth - 4) / img.naturalWidth);
    stage.style.width = Math.max(120, Math.round(img.naturalWidth * s)) + "px";
    stage.style.height = "auto";
    stage.style.display = "block";
    empty.style.display = "none";
  }

  function draw(){
    if(!img) return;
    sctx.clearRect(0,0,stage.width,stage.height);
    sctx.drawImage(img,0,0,stage.width,stage.height);
    if(quad.length){
      sctx.lineWidth = Math.max(3, stage.width / 180);
      sctx.strokeStyle = "#111";
      sctx.beginPath();
      quad.forEach((p,i)=> i ? sctx.lineTo(p[0],p[1]) : sctx.moveTo(p[0],p[1]));
      if(quad.length === 4) sctx.closePath();
      sctx.stroke();
      quad.forEach((p,i)=>{
        sctx.beginPath();
        sctx.fillStyle = "#fff";
        sctx.strokeStyle = "#111";
        sctx.lineWidth = Math.max(2, stage.width / 260);
        sctx.arc(p[0],p[1], Math.max(6, stage.width/90), 0, Math.PI*2);
        sctx.fill(); sctx.stroke();
        sctx.fillStyle = "#111";
        sctx.font = "bold " + Math.max(12, stage.width/55) + "px sans-serif";
        sctx.textAlign = "center";
        sctx.textBaseline = "middle";
        sctx.fillText(String(i+1), p[0], p[1]);
      });
    }
    quadInfo.textContent = "四角：" + quad.length + " / 4";
    runBtn.disabled = quad.length !== 4;
  }

  function loadImage(src, preset){
    if(objectUrl){ URL.revokeObjectURL(objectUrl); objectUrl = null; }
    const im = new Image();
    im.onload = function(){
      img = im;
      fitCanvas();
      quad = [];
      if(preset && im.naturalWidth){
        const sx = im.naturalWidth / 1080;
        const sy = im.naturalHeight / 1440;
        quad = SAMPLE_QUAD.map(p => [p[0]*sx, p[1]*sy]);
        hint.textContent = "示例已标好四角；可直接判读，或点「重选四角」自己点。";
      } else {
        hint.textContent = "按 左上 → 右上 → 右下 → 左下 点卡盒四角。";
      }
      draw();
      if(preset) setTimeout(run, 250);
    };
    im.onerror = function(){ hint.textContent = "图片打不开，换一张 jpg / png。"; };
    im.src = src;
  }

  function eventPoint(e){
    const r = stage.getBoundingClientRect();
    const x = (e.clientX - r.left) * stage.width / r.width;
    const y = (e.clientY - r.top) * stage.height / r.height;
    return [clamp(x,0,stage.width-1), clamp(y,0,stage.height-1)];
  }

  stage.addEventListener("click", function(e){
    if(!img) return;
    if(quad.length >= 4) quad = [];
    quad.push(eventPoint(e));
    draw();
  });

  $("sampleBtn").addEventListener("click", function(){
    loadImage("samples/sample_01.jpg", true);
  });

  $("fileInput").addEventListener("change", function(e){
    const f = e.target.files && e.target.files[0];
    if(!f) return;
    objectUrl = URL.createObjectURL(f);
    loadImage(objectUrl, false);
  });

  $("resetBtn").addEventListener("click", function(){
    quad = [];
    draw();
    hint.textContent = "按 左上 → 右上 → 右下 → 左下 点卡盒四角。";
  });

  ["dragenter","dragover"].forEach(function(ev){
    stage.parentElement.addEventListener(ev, function(e){ e.preventDefault(); });
  });
  stage.parentElement.addEventListener("drop", function(e){
    e.preventDefault();
    const f = e.dataTransfer.files && e.dataTransfer.files[0];
    if(!f) return;
    objectUrl = URL.createObjectURL(f);
    loadImage(objectUrl, false);
  });

  // ---------- geometry ----------
  function solve8(A, b){
    const n = 8;
    for(let col=0; col<n; col++){
      let piv = col;
      for(let r=col+1; r<n; r++) if(Math.abs(A[r][col]) > Math.abs(A[piv][col])) piv = r;
      if(Math.abs(A[piv][col]) < 1e-10) return null;
      if(piv !== col){ const t=A[piv]; A[piv]=A[col]; A[col]=t; const tb=b[piv]; b[piv]=b[col]; b[col]=tb; }
      const d = A[col][col];
      for(let c=col; c<n; c++) A[col][c] /= d;
      b[col] /= d;
      for(let r=0; r<n; r++){
        if(r === col) continue;
        const f = A[r][col];
        if(!f) continue;
        for(let c=col; c<n; c++) A[r][c] -= f*A[col][c];
        b[r] -= f*b[col];
      }
    }
    return b;
  }

  function homography(src, dst){
    const A = [], b = [];
    for(let i=0; i<4; i++){
      const x=src[i][0], y=src[i][1], u=dst[i][0], v=dst[i][1];
      A.push([x,y,1,0,0,0,-u*x,-u*y]); b.push(u);
      A.push([0,0,0,x,y,1,-v*x,-v*y]); b.push(v);
    }
    return solve8(A,b);
  }

  function warpCanonical(image, q){
    const sw = image.naturalWidth, sh = image.naturalHeight;
    const off = document.createElement("canvas");
    off.width = sw; off.height = sh;
    const octx = off.getContext("2d", { willReadFrequently: true });
    octx.drawImage(image,0,0);
    const src = octx.getImageData(0,0,sw,sh).data;
    const srcGray = new Float32Array(sw*sh);
    for(let i=0, j=0; i<src.length; i+=4, j++){
      srcGray[j] = 0.299*src[i] + 0.587*src[i+1] + 0.114*src[i+2];
    }
    const h = homography([[0,0],[W,0],[W,H],[0,H]], q);
    if(!h) throw new Error("四个角不能共线");
    const rgb = new Uint8ClampedArray(W*H*3);
    const gray = new Float32Array(W*H);
    for(let y=0; y<H; y++){
      for(let x=0; x<W; x++){
        const den = h[6]*x + h[7]*y + 1;
        const u = (h[0]*x + h[1]*y + h[2]) / den;
        const v = (h[3]*x + h[4]*y + h[5]) / den;
        const x0 = clamp(Math.floor(u), 0, sw-1), y0 = clamp(Math.floor(v), 0, sh-1);
        const x1 = Math.min(sw-1, x0+1), y1 = Math.min(sh-1, y0+1);
        const fx = clamp(u - x0, 0, 1), fy = clamp(v - y0, 0, 1);
        const i00=(y0*sw+x0), i10=(y0*sw+x1), i01=(y1*sw+x0), i11=(y1*sw+x1);
        const g = (srcGray[i00]*(1-fx)+srcGray[i10]*fx)*(1-fy) + (srcGray[i01]*(1-fx)+srcGray[i11]*fx)*fy;
        gray[y*W+x] = g;
        const p = (y*W+x)*3;
        for(let c=0; c<3; c++){
          const a=src[i00*4+c], bb=src[i10*4+c], cc=src[i01*4+c], dd=src[i11*4+c];
          rgb[p+c] = (a*(1-fx)+bb*fx)*(1-fy) + (cc*(1-fx)+dd*fx)*fy;
        }
      }
    }
    return {rgb, gray};
  }

  // ---------- photometry ----------
  function morph1d(src, w, h, r, isMax){
    const n=w*h, tmp=new Float32Array(n), out=new Float32Array(n);
    for(let y=0; y<h; y++){
      for(let x=0; x<w; x++){
        let v = isMax ? -1e9 : 1e9;
        for(let k=-r; k<=r; k++){
          const xx = clamp(x+k,0,w-1), q=src[y*w+xx];
          if(isMax ? q>v : q<v) v=q;
        }
        tmp[y*w+x]=v;
      }
    }
    for(let y=0; y<h; y++){
      for(let x=0; x<w; x++){
        let v = isMax ? -1e9 : 1e9;
        for(let k=-r; k<=r; k++){
          const yy = clamp(y+k,0,h-1), q=tmp[yy*w+x];
          if(isMax ? q>v : q<v) v=q;
        }
        out[y*w+x]=v;
      }
    }
    return out;
  }

  function gaussian(src, w, h, sigma){
    const r = Math.ceil(sigma*3);
    const k = new Float32Array(2*r+1);
    let sum=0;
    for(let i=-r; i<=r; i++){ const v=Math.exp(-(i*i)/(2*sigma*sigma)); k[i+r]=v; sum+=v; }
    for(let i=0; i<k.length; i++) k[i]/=sum;
    const tmp=new Float32Array(w*h), out=new Float32Array(w*h);
    for(let y=0; y<h; y++) for(let x=0; x<w; x++){
      let v=0;
      for(let i=-r; i<=r; i++) v += src[y*w+clamp(x+i,0,w-1)]*k[i+r];
      tmp[y*w+x]=v;
    }
    for(let y=0; y<h; y++) for(let x=0; x<w; x++){
      let v=0;
      for(let i=-r; i<=r; i++) v += tmp[clamp(y+i,0,h-1)*w+x]*k[i+r];
      out[y*w+x]=v;
    }
    return out;
  }

  function percentile(arr, p){
    const a = Array.from(arr).sort(function(x,y){ return x-y; });
    const idx = (a.length-1)*p, lo=Math.floor(idx), hi=Math.ceil(idx);
    return a[lo] + (a[hi]-a[lo])*(idx-lo);
  }

  function l4(gray){
    const bg0 = morph1d(gray, W, H, 15, true);
    const bg1 = morph1d(bg0, W, H, 15, false);
    const bg = gaussian(bg1, W, H, 31/3);
    const ff = new Float32Array(W*H);
    for(let i=0; i<ff.length; i++){
      ff[i] = clamp(gray[i] / Math.max(bg[i],1) * 180, 0, 255);
    }
    const paper = percentile(ff, 0.88);
    const out = new Float32Array(W*H);
    for(let i=0; i<out.length; i++) out[i] = clamp(ff[i] * 200 / Math.max(paper,1), 0, 255);
    return out;
  }

  // ---------- features + model ----------
  function resizeArea(src, sw, sh, dw, dh){
    const out = new Float32Array(dw*dh);
    for(let oy=0; oy<dh; oy++){
      const y0=oy*sh/dh, y1=(oy+1)*sh/dh;
      for(let ox=0; ox<dw; ox++){
        const x0=ox*sw/dw, x1=(ox+1)*sw/dw;
        let sum=0, ws=0;
        for(let y=Math.floor(y0); y<Math.ceil(y1); y++){
          const wy = Math.min(y+1,y1) - Math.max(y,y0);
          if(wy<=0) continue;
          for(let x=Math.floor(x0); x<Math.ceil(x1); x++){
            const wx = Math.min(x+1,x1) - Math.max(x,x0);
            if(wx<=0) continue;
            sum += src[y*sw+x]*wx*wy; ws += wx*wy;
          }
        }
        out[oy*dw+ox] = ws ? sum/ws : 0;
      }
    }
    return out;
  }

  function zscore(a){
    let m=0; for(let i=0;i<a.length;i++) m+=a[i]; m/=a.length;
    let v=0; for(let i=0;i<a.length;i++){ const d=a[i]-m; v+=d*d; } v=Math.sqrt(v/a.length)+1e-4;
    const o=new Float32Array(a.length);
    for(let i=0;i<a.length;i++) o[i]=(a[i]-m)/v;
    return o;
  }

  function features(l4img){
    const paper = percentile(l4img, 0.90);
    const ink = new Float32Array(W*H);
    for(let i=0;i<ink.length;i++) ink[i] = clamp((paper-l4img[i])/Math.max(paper,1), 0, 2);
    const x0=Math.trunc(PATCH[0]*W), y0=Math.trunc(PATCH[1]*H);
    const x1=Math.trunc(PATCH[2]*W), y1=Math.trunc(PATCH[3]*H);
    const pw=x1-x0, ph=y1-y0;
    const patch=new Float32Array(pw*ph);
    for(let y=0;y<ph;y++) for(let x=0;x<pw;x++) patch[y*pw+x]=ink[(y0+y)*W+(x0+x)];
    const p=resizeArea(patch,pw,ph,16,64);
    const col=new Float32Array(64), row=new Float32Array(16);
    for(let y=0;y<64;y++){ let s=0; for(let x=0;x<16;x++) s+=p[y*16+x]; col[y]=s/16; }
    for(let x=0;x<16;x++){ let s=0; for(let y=0;y<64;y++) s+=p[y*16+x]; row[x]=s/64; }
    const zc=zscore(col), zr=zscore(row);
    const f=new Float32Array(80);
    f.set(zc,0); f.set(zr,64);
    return f;
  }

  function scoreOf(f, g){
    const w=MODEL[g+"_w"], mu=MODEL[g+"_mu"], sd=MODEL[g+"_sd"];
    let s=MODEL[g+"_b"][0];
    for(let i=0;i<80;i++) s += ((f[i]-mu[i])/sd[i])*w[i];
    return s;
  }

  function gradeOf(s, g){
    const cuts=GRADE[g].cuts, grades=GRADE[g].grades;
    let i=0; while(i<cuts.length && cuts[i] < s) i++;
    return grades[Math.min(i, grades.length-1)];
  }

  function sigmoid(s){ return 1/(1+Math.exp(-Math.max(-30,Math.min(30,s)))); }

  function laplacianVar(gray, w, h){
    let sum=0, sum2=0, n=0;
    for(let y=1;y<h-1;y++) for(let x=1;x<w-1;x++){
      const v = -4*gray[y*w+x] + gray[(y-1)*w+x] + gray[(y+1)*w+x] + gray[y*w+x-1] + gray[y*w+x+1];
      sum+=v; sum2+=v*v; n++;
    }
    const m=sum/n;
    return sum2/n - m*m;
  }

  // ---------- render ----------
  function fmt(s){ return (s>=0?"+":"") + s.toFixed(2); }

  function canvasFromRGB(rgb,w,h){
    const c=document.createElement("canvas"); c.width=w; c.height=h;
    const cx=c.getContext("2d");
    const id=cx.createImageData(w,h);
    for(let i=0,j=0;i<w*h;i++,j+=3){ id.data[i*4]=rgb[j]; id.data[i*4+1]=rgb[j+1]; id.data[i*4+2]=rgb[j+2]; id.data[i*4+3]=255; }
    cx.putImageData(id,0,0);
    return c;
  }

  function canvasFromGray(g,w,h){
    const c=document.createElement("canvas"); c.width=w; c.height=h;
    const cx=c.getContext("2d");
    const id=cx.createImageData(w,h);
    for(let i=0;i<w*h;i++){ const v=clamp(g[i],0,255); id.data[i*4]=v; id.data[i*4+1]=v; id.data[i*4+2]=v; id.data[i*4+3]=255; }
    cx.putImageData(id,0,0);
    return c;
  }

  function thumbFromImage(image, sx, sy, sw, sh){
    const c=document.createElement("canvas"); c.width=110; c.height=150;
    const cx=c.getContext("2d");
    cx.fillStyle="#e8e8e4"; cx.fillRect(0,0,110,150);
    const s=Math.min(110/sw,150/sh);
    const dw=sw*s, dh=sh*s;
    cx.drawImage(image, sx,sy,sw,sh, (110-dw)/2,(150-dh)/2,dw,dh);
    return c.toDataURL("image/jpeg",0.8);
  }

  function thumbFromCanvas(c){
    const out=document.createElement("canvas"); out.width=110; out.height=150;
    const ox=out.getContext("2d");
    ox.fillStyle="#f1f1ee"; ox.fillRect(0,0,110,150);
    const s=Math.min(110/c.width,150/c.height);
    const dw=c.width*s, dh=c.height*s;
    ox.drawImage(c,(110-dw)/2,(150-dh)/2,dw,dh);
    return out.toDataURL("image/jpeg",0.82);
  }

  function qbox(q){
    let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    q.forEach(p=>{ x0=Math.min(x0,p[0]); y0=Math.min(y0,p[1]); x1=Math.max(x1,p[0]); y1=Math.max(y1,p[1]); });
    const m=Math.max(x1-x0,y1-y0)*0.08;
    return [Math.max(0,x0-m),Math.max(0,y0-m),Math.min(img.naturalWidth,x1+m),Math.min(img.naturalHeight,y1+m)];
  }

  function render(out){
    const A=out.A, B=out.B;
    const aPos=A.score>0, bPos=B.score>0;
    const aTxt=aPos?"甲流阳性":"甲流阴性", bTxt=bPos?"乙流阳性":"乙流阴性";
    const flags=out.flags;
    const flagHtml = flags.length
      ? flags.map(f=>'<span class="flag">'+f+'</span>').join("")
      : '<span class="okflag">质量通过</span>';

    result.className="result";
    result.innerHTML = ''
      + '<div class="verdict">'
      +   '<div class="ch A"><div class="tag">甲流 A</div><strong>'+aTxt+'</strong>'
      +     '<div class="score">score '+fmt(A.score)+' · p '+A.p.toFixed(2)+'</div>'
      +     '<div class="sub">'+A.grade+' 级 ±1'+(A.abstain?' · 建议人工复核':'')+'</div></div>'
      +   '<div class="ch B"><div class="tag">乙流 B</div><strong>'+bTxt+'</strong>'
      +     '<div class="score">score '+fmt(B.score)+' · p '+B.p.toFixed(2)+'</div>'
      +     '<div class="sub">'+B.grade+' 级 ±1'+(B.abstain?' · 建议人工复核':'')+'</div></div>'
      + '</div>'
      + '<div class="qbox"><b>质量</b> '+flagHtml
      +   '<div class="mono" style="margin-top:6px">清晰度 '+out.sharp.toFixed(1)+' · 高光占比 '+(out.glare*100).toFixed(2)+'% · 手动四角，未做字标/ECC</div>'
      + '</div>'
      + '<div class="crops">'
      +   '<figure><img src="'+out.crops.L0+'"><figcaption>L0 原图</figcaption></figure>'
      +   '<figure><img src="'+out.crops.L1+'"><figcaption>L1 裁卡</figcaption></figure>'
      +   '<figure><img src="'+out.crops.L2+'"><figcaption>L2 规范帧</figcaption></figure>'
      +   '<figure><img src="'+out.crops.L4+'"><figcaption>L4 光度归一</figcaption></figure>'
      + '</div>'
      + '<div class="mono" style="margin-top:8px">分数 &gt; 0 判阳性；|分数| &lt; 0.35 建议人工复核。等级为 1–10 经验映射，不是测量值。</div>';
    elapsed.textContent = out.ms + " ms";
  }

  function run(){
    if(!img || quad.length !== 4){
      hint.textContent = "先选照片，再点满四个角。";
      return;
    }
    const t0 = performance.now();
    try{
      const canon = warpCanonical(img, quad);
      const L4 = l4(canon.gray);
      const f = features(L4);
      const A = {score: scoreOf(f,"A")}, B = {score: scoreOf(f,"B")};
      [A,B].forEach(function(o){
        o.p = sigmoid(o.score);
        o.positive = o.score > 0;
        o.abstain = Math.abs(o.score) < ABSTAIN;
      });
      A.grade = gradeOf(A.score,"A"); B.grade = gradeOf(B.score,"B");
      const sharp = laplacianVar(canon.gray, W, H);
      const x0=Math.trunc(PATCH[0]*W), y0=Math.trunc(PATCH[1]*H);
      const x1=Math.trunc(PATCH[2]*W), y1=Math.trunc(PATCH[3]*H);
      let clipped=0, total=0;
      for(let y=y0;y<y1;y++) for(let x=x0;x<x1;x++){ total++; if(L4[y*W+x]>=250) clipped++; }
      const glare = total ? clipped/total : 0;
      const flags=[];
      if(sharp < 12) flags.push("画面偏糊");
      if(glare > 0.10) flags.push("高光过曝");

      const canonCanvas = canvasFromRGB(canon.rgb,W,H);
      const l4Canvas = canvasFromGray(L4,W,H);
      const bbox = qbox(quad);
      const crops = {
        L0: thumbFromImage(img,0,0,img.naturalWidth,img.naturalHeight),
        L1: thumbFromImage(img,bbox[0],bbox[1],bbox[2]-bbox[0],bbox[3]-bbox[1]),
        L2: thumbFromCanvas(canonCanvas),
        L4: thumbFromCanvas(l4Canvas)
      };
      render({A:A,B:B,sharp:sharp,glare:glare,flags:flags,crops:crops,ms:Math.round(performance.now()-t0)});
    }catch(err){
      result.className="result";
      result.textContent = "判读失败：" + err.message;
    }
  }

  runBtn.addEventListener("click", run);
})();
