/* ReadLadder online adapter: serves the same ui.html without a Python server.
   - sample photo: exact frozen-model result
   - uploads: four-corner manual locate, same L4 + weights
   - generic mode: image/JSON reference, browser palette + CIEDE2000
*/
(function(){
  "use strict";
  var SAMPLE_PATH = "/samples/sample_01.jpg";
  var sampleB64 = window.__SAMPLE_B64__ || null;
  var sampleResult = window.__SAMPLE_RESULT__ || null;
  var refs = {};
  var reads = 0;
  var origFetch = window.fetch.bind(window);

  function json(obj, status){
    return new Response(JSON.stringify(obj), { status: status || 200, headers: { "Content-Type": "application/json" } });
  }
  function sleep(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
  function blobToB64(blob){
    return new Promise(function(resolve, reject){
      var r = new FileReader();
      r.onload = function(){ resolve(String(r.result).split(",")[1]); };
      r.onerror = reject; r.readAsDataURL(blob);
    });
  }
  function b64ToBlob(b64, type){
    var bin = atob(b64), arr = new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) arr[i] = bin.charCodeAt(i);
    return new Blob([arr], { type: type || "image/jpeg" });
  }
  function loadImage(src){
    return new Promise(function(resolve, reject){
      var im = new Image();
      im.onload = function(){ resolve(im); };
      im.onerror = function(){ reject(new Error("图片打不开")); };
      im.src = src;
    });
  }
  function pathOf(input){
    var u = typeof input === "string" ? input : (input && input.url) || "";
    try { return new URL(u, location.href).pathname; } catch(e){ return u; }
  }
  function isPath(p, suffix){ return p === suffix || p.slice(-suffix.length) === suffix; }
  function queryOf(input){
    var u = typeof input === "string" ? input : (input && input.url) || "";
    try { return new URL(u, location.href).searchParams; } catch(e){ return new URLSearchParams(); }
  }

  async function ensureSample(){
    if(sampleB64 && sampleResult) return;
    if(!sampleB64){
      var r = await origFetch("samples/sample_01.jpg");
      sampleB64 = await blobToB64(await r.blob());
    }
    if(!sampleResult){
      var q = await origFetch("sample_result.json");
      sampleResult = await q.json();
    }
  }

  /* ---------- colour ---------- */
  function pivot(v){ return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92; }
  function unpivot(v){ return v > 0.0031308 ? 1.055 * Math.pow(v, 1 / 2.4) - 0.055 : 12.92 * v; }
  function rgbToLab(r,g,b){
    r=pivot(r/255); g=pivot(g/255); b=pivot(b/255);
    var x=(r*0.4124+g*0.3576+b*0.1805)/0.95047;
    var y=(r*0.2126+g*0.7152+b*0.0722)/1.00000;
    var z=(r*0.0193+g*0.1192+b*0.9505)/1.08883;
    function f(t){ return t > 0.008856 ? Math.cbrt(t) : (7.787*t + 16/116); }
    var fx=f(x), fy=f(y), fz=f(z);
    return [116*fy-16, 500*(fx-fy), 200*(fy-fz)];
  }
  function labToRgb(lab){
    var L=lab[0], a=lab[1], b=lab[2];
    var fy=(L+16)/116, fx=fy+a/500, fz=fy-b/200;
    function finv(t){ var t3=t*t*t; return t3 > 0.008856 ? t3 : (t - 16/116)/7.787; }
    var x=finv(fx)*0.95047, y=finv(fy), z=finv(fz)*1.08883;
    var r=x*3.2406+y*-1.5372+z*-0.4986;
    var g=x*-0.9689+y*1.8758+z*0.0415;
    var bb=x*0.0557+y*-0.2040+z*1.0570;
    return [Math.max(0,Math.min(255,Math.round(unpivot(r)*255))),
            Math.max(0,Math.min(255,Math.round(unpivot(g)*255))),
            Math.max(0,Math.min(255,Math.round(unpivot(bb)*255)))];
  }
  function labToHex(lab){ var c=labToRgb(lab); return "#" + c.map(function(v){ return ("0"+v.toString(16)).slice(-2); }).join("").toUpperCase(); }
  function hexToLab(hex){
    var h=String(hex||"").replace("#","");
    if(h.length===3) h=h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
    if(h.length!==6) return null;
    return rgbToLab(parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16));
  }
  function deltaE00(l1,l2){
    var L1=l1[0],a1=l1[1],b1=l1[2],L2=l2[0],a2=l2[1],b2=l2[2];
    var C1=Math.sqrt(a1*a1+b1*b1), C2=Math.sqrt(a2*a2+b2*b2);
    var Cb=(C1+C2)/2;
    var G=0.5*(1-Math.sqrt(Math.pow(Cb,7)/(Math.pow(Cb,7)+Math.pow(25,7))));
    var ap1=(1+G)*a1, ap2=(1+G)*a2;
    var Cp1=Math.sqrt(ap1*ap1+b1*b1), Cp2=Math.sqrt(ap2*ap2+b2*b2);
    var hp1=Math.atan2(b1,ap1), hp2=Math.atan2(b2,ap2);
    if(hp1<0) hp1+=2*Math.PI; if(hp2<0) hp2+=2*Math.PI;
    var dLp=L2-L1, dCp=Cp2-Cp1;
    var dhp=0;
    if(Cp1*Cp2!==0){
      dhp=hp2-hp1;
      if(dhp>Math.PI) dhp-=2*Math.PI;
      else if(dhp<-Math.PI) dhp+=2*Math.PI;
    }
    var dHp=2*Math.sqrt(Cp1*Cp2)*Math.sin(dhp/2);
    var Lbp=(L1+L2)/2, Cbp=(Cp1+Cp2)/2;
    var hbp=(hp1+hp2)/2;
    if(Cp1*Cp2===0) hbp=hp1+hp2;
    else if(Math.abs(hp1-hp2)>Math.PI) hbp=(hp1+hp2+2*Math.PI)/2;
    var T=1-0.17*Math.cos(hbp-Math.PI/6)+0.24*Math.cos(2*hbp)+0.32*Math.cos(3*hbp+Math.PI/30)-0.20*Math.cos(4*hbp-63*Math.PI/180);
    var dTheta=30*Math.PI/180*Math.exp(-Math.pow((hbp*180/Math.PI-275)/25,2));
    var Rc=2*Math.sqrt(Math.pow(Cbp,7)/(Math.pow(Cbp,7)+Math.pow(25,7)));
    var Sl=1+(0.015*Math.pow(Lbp-50,2))/Math.sqrt(20+Math.pow(Lbp-50,2));
    var Sc=1+0.045*Cbp, Sh=1+0.015*Cbp*T;
    var Rt=-Math.sin(2*dTheta)*Rc;
    return Math.sqrt(Math.pow(dLp/Sl,2)+Math.pow(dCp/Sc,2)+Math.pow(dHp/Sh,2)+Rt*(dCp/Sc)*(dHp/Sh));
  }

  /* ---------- reference ---------- */
  function normalizeEntries(entries){
    var out=[];
    for(var i=0;i<entries.length;i++){
      var e=entries[i] || {}, lab=e.lab;
      if(!lab || lab.length<3) lab=hexToLab(e.hex);
      if(!lab) continue;
      out.push({ level: out.length+1, hex: e.hex || labToHex(lab), lab: [Number(lab[0]),Number(lab[1]),Number(lab[2])] });
    }
    for(var j=0;j<out.length;j++){ out[j].level=j+1; out[j].L=out[j].lab[0]; out[j].a=out[j].lab[1]; out[j].b=out[j].lab[2]; }
    return out;
  }
  async function extractPalette(file, order){
    var buf=await file.arrayBuffer();
    var blob=new Blob([buf], { type: file.type || "image/jpeg" });
    var url=URL.createObjectURL(blob);
    var img=await loadImage(url);
    var max=700, s=Math.min(1, max/Math.max(img.naturalWidth,img.naturalHeight));
    var w=Math.max(2,Math.round(img.naturalWidth*s)), h=Math.max(2,Math.round(img.naturalHeight*s));
    var c=document.createElement("canvas"); c.width=w; c.height=h;
    var ctx=c.getContext("2d", { willReadFrequently:true }); ctx.drawImage(img,0,0,w,h);
    URL.revokeObjectURL(url);
    var px=ctx.getImageData(0,0,w,h).data;
    var mask=new Uint8Array(w*h), labs=new Float32Array(w*h*3);
    for(var i=0,j=0;i<w*h;i++,j+=4){
      var lab=rgbToLab(px[j],px[j+1],px[j+2]);
      var C=Math.sqrt(lab[1]*lab[1]+lab[2]*lab[2]);
      labs[i*3]=lab[0]; labs[i*3+1]=lab[1]; labs[i*3+2]=lab[2];
      if(C>10 && lab[0]<96) mask[i]=1;
    }
    var seen=new Uint8Array(w*h), comps=[];
    var dx=[1,-1,0,0], dy=[0,0,1,-1];
    for(var p=0;p<w*h;p++){
      if(!mask[p] || seen[p]) continue;
      var stack=[p], n=0, sx=0,sy=0,sl=0,sa=0,sb=0,minx=w,miny=h,maxx=0,maxy=0;
      seen[p]=1;
      while(stack.length){
        var q=stack.pop(), x=q%w, y=(q/w)|0;
        n++; sx+=x; sy+=y; sl+=labs[q*3]; sa+=labs[q*3+1]; sb+=labs[q*3+2];
        if(x<minx)minx=x; if(y<miny)miny=y; if(x>maxx)maxx=x; if(y>maxy)maxy=y;
        for(var d=0;d<4;d++){
          var nx=x+dx[d], ny=y+dy[d];
          if(nx<0||ny<0||nx>=w||ny>=h) continue;
          var ni=ny*w+nx;
          if(mask[ni] && !seen[ni]){ seen[ni]=1; stack.push(ni); }
        }
      }
      if(n>=8) comps.push({ n:n, x:sx/n, y:sy/n, lab:[sl/n,sa/n,sb/n], bbox:[minx,miny,maxx,maxy] });
    }
    comps.sort(function(a,b){ return b.n-a.n; });
    if(comps.length>24) comps=comps.slice(0,24);
    if(order==="reading") comps.sort(function(a,b){ return (a.y-b.y) || (a.x-b.x); });
    else comps.sort(function(a,b){ return b.lab[0]-a.lab[0]; });
    var entries=comps.map(function(c){ return { level:0, hex:labToHex(c.lab), lab:c.lab }; });
    return { entries: normalizeEntries(entries), mode:"patches", source_kind:"image" };
  }

  async function handleReference(input, init){
    var params=queryOf(input), order=params.get("order") || "luma";
    var body=init && init.body;
    if(body === undefined || body === null) return json({ok:false,error:"no_body",hint:"没有收到参照文件"},422);
    var ctype=(init.headers && (init.headers["Content-Type"] || init.headers["content-type"])) || "";
    try{
      if(typeof body === "string"){
        var obj=JSON.parse(body);
        var entries=normalizeEntries(obj.entries || []);
        if(entries.length<2) return json({ok:false,error:"too_few_swatches",hint:"JSON 里至少要有 2 个色阶"},422);
        var id1="web-json-"+(++reads);
        refs[id1]={ id:id1, n:entries.length, entries:entries, mode:"json", source_kind:"json", order:order };
        return json(refs[id1]);
      }
      if(ctype.indexOf("pdf")>=0) return json({ok:false,error:"pdf_in_browser",hint:"在线演示不解析 PDF；PDF 参照请用本地完整版，或先导出 PNG/JSON"},422);
      if(ctype.indexOf("json")>=0){
        var obj2=JSON.parse(await body.text());
        var en2=normalizeEntries(obj2.entries || []);
        if(en2.length<2) return json({ok:false,error:"too_few_swatches",hint:"JSON 里至少要有 2 个色阶"},422);
        var id2="web-json-"+(++reads);
        refs[id2]={ id:id2, n:en2.length, entries:en2, mode:"json", source_kind:"json", order:order };
        return json(refs[id2]);
      }
      var pal=await extractPalette(body, order);
      if(!pal.entries || pal.entries.length<2) return json({ok:false,error:"no_swatches_found",hint:"没有找到彩色色阶；换一张色块卡/线条卡照片，或用 JSON 参照"},422);
      var id3="web-img-"+(++reads);
      refs[id3]={ id:id3, n:pal.entries.length, entries:pal.entries, mode:pal.mode, source_kind:pal.source_kind, order:order };
      return json(refs[id3]);
    }catch(err){
      return json({ok:false,error:"reference_failed",hint:String(err && err.message || err)},422);
    }
  }

  /* ---------- generic read ---------- */
  async function coloredZone(b64){
    var img=await loadImage("data:image/jpeg;base64,"+b64);
    var max=700, s=Math.min(1,max/Math.max(img.naturalWidth,img.naturalHeight));
    var w=Math.max(2,Math.round(img.naturalWidth*s)), h=Math.max(2,Math.round(img.naturalHeight*s));
    var c=document.createElement("canvas"); c.width=w; c.height=h;
    var ctx=c.getContext("2d",{willReadFrequently:true}); ctx.drawImage(img,0,0,w,h);
    var px=ctx.getImageData(0,0,w,h).data;
    var vals=[];
    for(var i=0,j=0;i<w*h;i++,j+=4){
      var lab=rgbToLab(px[j],px[j+1],px[j+2]);
      var C=Math.sqrt(lab[1]*lab[1]+lab[2]*lab[2]);
      if(C>10 && lab[0]<96) vals.push(lab);
    }
    if(vals.length<8) return null;
    vals.sort(function(a,b){ return a[0]-b[0]; });
    var mid=vals[Math.floor(vals.length/2)];
    return { lab:mid, hex:labToHex(mid), n:vals.length };
  }
  async function handleGenericRead(input, init){
    var id=queryOf(input).get("ref");
    var palette=refs[id];
    if(!palette) return json({ok:false,error:"unknown_reference",hint:"参照已丢失，请重新载入"},422);
    var body=JSON.parse(init.body || "{}");
    var zone=await coloredZone(body.image);
    if(!zone) return json({ok:false,error:"no_reactive_zone",hint:"没有找到显色区；换一张光线下更清楚的照片"},422);
    var best=0, second=1, bestD=1e9, nextD=1e9;
    for(var i=0;i<palette.entries.length;i++){
      var d=deltaE00(zone.lab, palette.entries[i].lab);
      if(d<bestD){ nextD=bestD; second=best; bestD=d; best=i; }
      else if(d<nextD){ nextD=d; second=i; }
    }
    var margin=nextD-bestD;
    return json({
      ok:true, level:palette.entries[best].level, hex:palette.entries[best].hex,
      sample_hex:zone.hex, delta_e:Math.round(bestD*100)/100,
      runner_up_level:palette.entries[second].level,
      runner_up_delta_e:Math.round(nextD*100)/100,
      margin:Math.round(margin*100)/100,
      abstain:bestD>12 || margin<2,
      roi:"full_frame", roi_bbox:[0,0,0,0], roi_size:[0,0],
      palette_n:palette.entries.length, note:"browser match", ms:0
    });
  }

  /* ---------- model: manual quad + frozen weights ---------- */
  var W=240,H=860, PATCH=[0.17,0.28,0.83,0.66], ABSTAIN=0.35;
  function clamp(v,a,b){ return v<a?a:(v>b?b:v); }
  function solve8(A,b){
    var n=8;
    for(var col=0;col<n;col++){
      var piv=col;
      for(var r=col+1;r<n;r++) if(Math.abs(A[r][col])>Math.abs(A[piv][col])) piv=r;
      if(Math.abs(A[piv][col])<1e-10) return null;
      if(piv!==col){ var t=A[piv];A[piv]=A[col];A[col]=t; var tb=b[piv];b[piv]=b[col];b[col]=tb; }
      var d=A[col][col];
      for(var c=col;c<n;c++) A[col][c]/=d;
      b[col]/=d;
      for(var r2=0;r2<n;r2++){
        if(r2===col) continue;
        var f=A[r2][col]; if(!f) continue;
        for(var c2=col;c2<n;c2++) A[r2][c2]-=f*A[col][c2];
        b[r2]-=f*b[col];
      }
    }
    return b;
  }
  function homography(src,dst){
    var A=[],b=[];
    for(var i=0;i<4;i++){
      var x=src[i][0],y=src[i][1],u=dst[i][0],v=dst[i][1];
      A.push([x,y,1,0,0,0,-u*x,-u*y]); b.push(u);
      A.push([0,0,0,x,y,1,-v*x,-v*y]); b.push(v);
    }
    return solve8(A,b);
  }
  function warpCanonical(image,q){
    var sw=image.naturalWidth, sh=image.naturalHeight;
    var off=document.createElement("canvas"); off.width=sw; off.height=sh;
    var octx=off.getContext("2d",{willReadFrequently:true}); octx.drawImage(image,0,0);
    var src=octx.getImageData(0,0,sw,sh).data;
    var srcGray=new Float32Array(sw*sh);
    for(var i=0,j=0;i<src.length;i+=4,j++) srcGray[j]=0.299*src[i]+0.587*src[i+1]+0.114*src[i+2];
    var h=homography([[0,0],[W,0],[W,H],[0,H]],q);
    if(!h) throw new Error("四个角不能共线");
    var rgb=new Uint8ClampedArray(W*H*3), gray=new Float32Array(W*H);
    for(var y=0;y<H;y++) for(var x=0;x<W;x++){
      var den=h[6]*x+h[7]*y+1;
      var u=(h[0]*x+h[1]*y+h[2])/den, v=(h[3]*x+h[4]*y+h[5])/den;
      var x0=clamp(Math.floor(u),0,sw-1), y0=clamp(Math.floor(v),0,sh-1);
      var x1=Math.min(sw-1,x0+1), y1=Math.min(sh-1,y0+1);
      var fx=clamp(u-x0,0,1), fy=clamp(v-y0,0,1);
      var i00=y0*sw+x0, i10=y0*sw+x1, i01=y1*sw+x0, i11=y1*sw+x1;
      var g=(srcGray[i00]*(1-fx)+srcGray[i10]*fx)*(1-fy)+(srcGray[i01]*(1-fx)+srcGray[i11]*fx)*fy;
      gray[y*W+x]=g;
      var p=(y*W+x)*3;
      for(var c=0;c<3;c++){
        var a=src[i00*4+c],bb=src[i10*4+c],cc=src[i01*4+c],dd=src[i11*4+c];
        rgb[p+c]=(a*(1-fx)+bb*fx)*(1-fy)+(cc*(1-fx)+dd*fx)*fy;
      }
    }
    return {rgb:rgb,gray:gray};
  }
  function morph1d(src,w,h,r,isMax){
    var n=w*h,tmp=new Float32Array(n),out=new Float32Array(n);
    for(var y=0;y<h;y++) for(var x=0;x<w;x++){
      var v=isMax?-1e9:1e9;
      for(var k=-r;k<=r;k++){ var xx=clamp(x+k,0,w-1),q=src[y*w+xx]; if(isMax?q>v:q<v) v=q; }
      tmp[y*w+x]=v;
    }
    for(var y2=0;y2<h;y2++) for(var x2=0;x2<w;x2++){
      var v2=isMax?-1e9:1e9;
      for(var k2=-r;k2<=r;k2++){ var yy=clamp(y2+k2,0,h-1),q2=tmp[yy*w+x2]; if(isMax?q2>v2:q2<v2) v2=q2; }
      out[y2*w+x2]=v2;
    }
    return out;
  }
  function gaussian(src,w,h,sigma){
    var r=Math.ceil(sigma*3), k=new Float32Array(2*r+1), sum=0;
    for(var i=-r;i<=r;i++){ var v=Math.exp(-(i*i)/(2*sigma*sigma)); k[i+r]=v; sum+=v; }
    for(var i2=0;i2<k.length;i2++) k[i2]/=sum;
    var tmp=new Float32Array(w*h), out=new Float32Array(w*h);
    for(var y=0;y<h;y++) for(var x=0;x<w;x++){
      var s=0; for(var j=-r;j<=r;j++) s+=src[y*w+clamp(x+j,0,w-1)]*k[j+r]; tmp[y*w+x]=s;
    }
    for(var y2=0;y2<h;y2++) for(var x2=0;x2<w;x2++){
      var s2=0; for(var j2=-r;j2<=r;j2++) s2+=tmp[clamp(y2+j2,0,h-1)*w+x2]*k[j2+r]; out[y2*w+x2]=s2;
    }
    return out;
  }
  function percentile(arr,p){
    var a=Array.from(arr).sort(function(x,y){ return x-y; });
    var idx=(a.length-1)*p, lo=Math.floor(idx), hi=Math.ceil(idx);
    return a[lo]+(a[hi]-a[lo])*(idx-lo);
  }
  function l4(gray){
    var bg0=morph1d(gray,W,H,15,true), bg1=morph1d(bg0,W,H,15,false), bg=gaussian(bg1,W,H,31/3);
    var ff=new Float32Array(W*H);
    for(var i=0;i<ff.length;i++) ff[i]=clamp(gray[i]/Math.max(bg[i],1)*180,0,255);
    var paper=percentile(ff,0.88), out=new Float32Array(W*H);
    for(var j=0;j<out.length;j++) out[j]=clamp(ff[j]*200/Math.max(paper,1),0,255);
    return out;
  }
  function resizeArea(src,sw,sh,dw,dh){
    var out=new Float32Array(dw*dh);
    for(var oy=0;oy<dh;oy++){
      var y0=oy*sh/dh,y1=(oy+1)*sh/dh;
      for(var ox=0;ox<dw;ox++){
        var x0=ox*sw/dw,x1=(ox+1)*sw/dw,sum=0,ws=0;
        for(var y=Math.floor(y0);y<Math.ceil(y1);y++){
          var wy=Math.min(y+1,y1)-Math.max(y,y0); if(wy<=0) continue;
          for(var x=Math.floor(x0);x<Math.ceil(x1);x++){
            var wx=Math.min(x+1,x1)-Math.max(x,x0); if(wx<=0) continue;
            sum+=src[y*sw+x]*wx*wy; ws+=wx*wy;
          }
        }
        out[oy*dw+ox]=ws?sum/ws:0;
      }
    }
    return out;
  }
  function zscore(a){
    var m=0; for(var i=0;i<a.length;i++) m+=a[i]; m/=a.length;
    var v=0; for(var j=0;j<a.length;j++){ var d=a[j]-m; v+=d*d; } v=Math.sqrt(v/a.length)+1e-4;
    var o=new Float32Array(a.length);
    for(var k=0;k<a.length;k++) o[k]=(a[k]-m)/v;
    return o;
  }
  function features(l4img){
    var paper=percentile(l4img,0.90), ink=new Float32Array(W*H);
    for(var i=0;i<ink.length;i++) ink[i]=clamp((paper-l4img[i])/Math.max(paper,1),0,2);
    var x0=Math.trunc(PATCH[0]*W), y0=Math.trunc(PATCH[1]*H), x1=Math.trunc(PATCH[2]*W), y1=Math.trunc(PATCH[3]*H);
    var pw=x1-x0, ph=y1-y0, patch=new Float32Array(pw*ph);
    for(var y=0;y<ph;y++) for(var x=0;x<pw;x++) patch[y*pw+x]=ink[(y0+y)*W+(x0+x)];
    var p=resizeArea(patch,pw,ph,16,64), col=new Float32Array(64), row=new Float32Array(16);
    for(var yy=0;yy<64;yy++){ var s=0; for(var xx=0;xx<16;xx++) s+=p[yy*16+xx]; col[yy]=s/16; }
    for(var xx2=0;xx2<16;xx2++){ var s2=0; for(var yy2=0;yy2<64;yy2++) s2+=p[yy2*16+xx2]; row[xx2]=s2/64; }
    var zc=zscore(col), zr=zscore(row), f=new Float32Array(80);
    f.set(zc,0); f.set(zr,64); return f;
  }
  function scoreOf(f,g){
    var w=MODEL[g+"_w"], mu=MODEL[g+"_mu"], sd=MODEL[g+"_sd"], s=MODEL[g+"_b"][0];
    for(var i=0;i<80;i++) s+=((f[i]-mu[i])/sd[i])*w[i];
    return s;
  }
  function gradeOf(s,g){
    var cuts=GRADE[g].cuts, grades=GRADE[g].grades, i=0;
    while(i<cuts.length && cuts[i]<s) i++;
    return grades[Math.min(i,grades.length-1)];
  }
  function sigmoid(s){ return 1/(1+Math.exp(-Math.max(-30,Math.min(30,s)))); }
  function laplacianVar(gray,w,h){
    var sum=0,sum2=0,n=0;
    for(var y=1;y<h-1;y++) for(var x=1;x<w-1;x++){
      var v=-4*gray[y*w+x]+gray[(y-1)*w+x]+gray[(y+1)*w+x]+gray[y*w+x-1]+gray[y*w+x+1];
      sum+=v; sum2+=v*v; n++;
    }
    var m=sum/n; return sum2/n-m*m;
  }
  function canvasFromRGB(rgb,w,h){
    var c=document.createElement("canvas"); c.width=w; c.height=h;
    var cx=c.getContext("2d"), id=cx.createImageData(w,h);
    for(var i=0,j=0;i<w*h;i++,j+=3){ id.data[i*4]=rgb[j]; id.data[i*4+1]=rgb[j+1]; id.data[i*4+2]=rgb[j+2]; id.data[i*4+3]=255; }
    cx.putImageData(id,0,0); return c;
  }
  function canvasFromGray(g,w,h){
    var c=document.createElement("canvas"); c.width=w; c.height=h;
    var cx=c.getContext("2d"), id=cx.createImageData(w,h);
    for(var i=0;i<w*h;i++){ var v=clamp(g[i],0,255); id.data[i*4]=v; id.data[i*4+1]=v; id.data[i*4+2]=v; id.data[i*4+3]=255; }
    cx.putImageData(id,0,0); return c;
  }
  function thumbFromImage(image,sx,sy,sw,sh){
    var c=document.createElement("canvas"); c.width=110; c.height=150;
    var cx=c.getContext("2d"); cx.fillStyle="#e8e8e4"; cx.fillRect(0,0,110,150);
    var s=Math.min(110/sw,150/sh), dw=sw*s, dh=sh*s;
    cx.drawImage(image,sx,sy,sw,sh,(110-dw)/2,(150-dh)/2,dw,dh); return c.toDataURL("image/jpeg",0.8);
  }
  function thumbFromCanvas(c){
    var out=document.createElement("canvas"); out.width=110; out.height=150;
    var ox=out.getContext("2d"); ox.fillStyle="#f1f1ee"; ox.fillRect(0,0,110,150);
    var s=Math.min(110/c.width,150/c.height), dw=c.width*s, dh=c.height*s;
    ox.drawImage(c,(110-dw)/2,(150-dh)/2,dw,dh); return out.toDataURL("image/jpeg",0.82);
  }
  function qbox(q){
    var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
    q.forEach(function(p){ x0=Math.min(x0,p[0]);y0=Math.min(y0,p[1]);x1=Math.max(x1,p[0]);y1=Math.max(y1,p[1]); });
    var m=Math.max(x1-x0,y1-y0)*0.08;
    return [Math.max(0,x0-m),Math.max(0,y0-m),Math.min(1e9,x1+m),Math.min(1e9,y1+m)];
  }
  function analyze(img,quad){
    var t0=performance.now();
    var canon=warpCanonical(img,quad), L4=l4(canon.gray), f=features(L4);
    var verdict={}, scores={};
    ["A","B"].forEach(function(g){
      var s=scoreOf(f,g), p=sigmoid(s), grade=gradeOf(s,g);
      verdict[g]={grade:grade,grade_range:[Math.max(1,grade-1),Math.min(10,grade+1)],
        grade_accuracy:GRADE[g],score:Math.round(s*1000)/1000,probability:Math.round(p*1000)/1000,
        positive:s>0,abstain:Math.abs(s)<ABSTAIN};
      scores[g]=Math.round(s*1000)/1000;
    });
    var sharp=laplacianVar(canon.gray,W,H);
    var x0=Math.trunc(PATCH[0]*W), y0=Math.trunc(PATCH[1]*H), x1=Math.trunc(PATCH[2]*W), y1=Math.trunc(PATCH[3]*H);
    var clipped=0,total=0;
    for(var y=y0;y<y1;y++) for(var x=x0;x<x1;x++){ total++; if(L4[y*W+x]>=250) clipped++; }
    var glare=total?clipped/total:0, flags=["在线版手动四角，未做字标/ECC"];
    if(sharp<12) flags.push("画面偏糊");
    if(glare>0.10) flags.push("高光过曝");
    var canonCanvas=canvasFromRGB(canon.rgb,W,H), l4Canvas=canvasFromGray(L4,W,H), bbox=qbox(quad);
    var crops={
      L0:thumbFromImage(img,0,0,img.naturalWidth,img.naturalHeight),
      L1:thumbFromImage(img,bbox[0],bbox[1],bbox[2]-bbox[0],bbox[3]-bbox[1]),
      L2:thumbFromCanvas(canonCanvas), L3:thumbFromCanvas(canonCanvas), L4:thumbFromCanvas(l4Canvas)
    };
    var summary=(verdict.A.positive?"甲流阳性":"甲流阴性")+" "+verdict.A.grade+" 级 · "+(verdict.B.positive?"乙流阳性":"乙流阴性")+" "+verdict.B.grade+" 级";
    return {ok:true,version:"0.2.0",ms:Math.round(performance.now()-t0),summary:summary,verdict:verdict,
      quality:{flags:flags,sharpness:Math.round(sharp*10)/10,glare_frac:Math.round(glare*10000)/10000},
      notes:["浏览器版：手动四角 + L4 光度归一 + 冻结权重"],crops:crops,scores_by_rung:{L4:scores}};
  }

  function pickQuad(img){
    return new Promise(function(resolve){
      var overlay=document.createElement("div");
      overlay.style.cssText="position:fixed;inset:0;z-index:99999;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px;box-sizing:border-box";
      var title=document.createElement("div");
      title.textContent="在线版：点卡盒四角（左上 → 右上 → 右下 → 左下）";
      title.style.cssText="font:600 16px system-ui;margin-bottom:10px;color:#111";
      var sub=document.createElement("div");
      sub.textContent="本地完整版会自动找字标和 ECC；浏览器版用手动四角做同一套 L4 + 冻结权重。";
      sub.style.cssText="font:13px system-ui;color:#667085;margin-bottom:12px;text-align:center";
      var c=document.createElement("canvas");
      var maxW=Math.min(920, window.innerWidth-80), maxH=window.innerHeight-190;
      var s=Math.min(maxW/img.naturalWidth,maxH/img.naturalHeight,1);
      c.width=img.naturalWidth; c.height=img.naturalHeight;
      c.style.width=Math.round(img.naturalWidth*s)+"px"; c.style.height=Math.round(img.naturalHeight*s)+"px";
      c.style.border="1px solid #e5e7eb"; c.style.cursor="crosshair";
      var ctx=c.getContext("2d"), pts=[];
      function draw(){
        ctx.clearRect(0,0,c.width,c.height); ctx.drawImage(img,0,0);
        if(pts.length){
          ctx.lineWidth=Math.max(3,c.width/180); ctx.strokeStyle="#111"; ctx.beginPath();
          pts.forEach(function(p,i){ i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]); });
          if(pts.length===4) ctx.closePath(); ctx.stroke();
          pts.forEach(function(p,i){ ctx.beginPath(); ctx.fillStyle="#fff"; ctx.strokeStyle="#111"; ctx.lineWidth=Math.max(2,c.width/260);
            ctx.arc(p[0],p[1],Math.max(6,c.width/90),0,Math.PI*2); ctx.fill(); ctx.stroke(); });
        }
      }
      c.addEventListener("click",function(e){
        var r=c.getBoundingClientRect();
        var x=(e.clientX-r.left)*c.width/r.width, y=(e.clientY-r.top)*c.height/r.height;
        if(pts.length>=4) pts=[];
        pts.push([clamp(x,0,c.width-1),clamp(y,0,c.height-1)]); draw();
        if(pts.length===4) setTimeout(function(){ cleanup(); resolve(pts); },180);
      });
      var bar=document.createElement("div"); bar.style.cssText="margin-top:12px;display:flex;gap:10px;align-items:center";
      var cancel=document.createElement("button"); cancel.textContent="取消"; cancel.style.cssText="padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:8px;cursor:pointer";
      cancel.onclick=function(){ cleanup(); resolve(null); };
      var note=document.createElement("span"); note.textContent="选示例照片可跳过这一步，直接得到与本地一致的结果"; note.style.cssText="font:12px system-ui;color:#667085";
      bar.appendChild(cancel); bar.appendChild(note);
      overlay.appendChild(title); overlay.appendChild(sub); overlay.appendChild(c); overlay.appendChild(bar);
      document.body.appendChild(overlay); draw();
      function cleanup(){ if(overlay.parentNode) overlay.parentNode.removeChild(overlay); }
    });
  }

  async function handleModelRead(input, init){
    await ensureSample();
    var body=JSON.parse(init.body || "{}");
    var b64=body.image;
    if(sampleB64 && b64===sampleB64){
      reads++;
      return json(sampleResult);
    }
    var img=await loadImage("data:image/jpeg;base64,"+b64);
    var quad=await pickQuad(img);
    if(!quad) return json({ok:false,reason:"cancelled",message:"已取消"},422);
    var out=analyze(img,quad); reads++; return json(out);
  }

  window.fetch=async function(input,init){
    var path=pathOf(input);
    if(isPath(path,"/api/health")) return json({ok:true,version:"0.2.0",reads:reads,device:"cpu",modes:["model","colorcard"]});
    if(isPath(path,SAMPLE_PATH)){
      if(window.__SAMPLE_B64__){
        var blob=b64ToBlob(window.__SAMPLE_B64__,"image/jpeg");
        var res=new Response(blob,{status:200,headers:{"Content-Type":"image/jpeg"}});
        sampleB64=window.__SAMPLE_B64__; return res;
      }
      var r=await origFetch("samples/sample_01.jpg",init);
      try{ var cl=r.clone(); sampleB64=await blobToB64(await cl.blob()); }catch(e){}
      return r;
    }
    if(isPath(path,"/api/reference")) return handleReference(input,init);
    if(isPath(path,"/api/read")){
      var params=queryOf(input);
      if(params.get("mode")==="colorcard") return handleGenericRead(input,init);
      return handleModelRead(input,init);
    }
    return origFetch(input,init);
  };
})();