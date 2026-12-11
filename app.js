"use strict";
const el = id => document.getElementById(id);
const pct = value => (100*value).toLocaleString("id-ID",{maximumFractionDigits:1,minimumFractionDigits:1})+"%";
const dec = (value, places=2) => Number(value).toLocaleString("id-ID",{minimumFractionDigits:places,maximumFractionDigits:places});
const label = y => y ? "Tinggi" : "Rendah";
const state = {model:null, dataset:null, examples:[], mode:"contoh", photo:null, example:null, token:0,
  cx:0.5, cy:0.5, geometry:null, stream:null, worker:null, hasResult:false};
const canvas = el("preview");
const cacheKey = () => "neojaundice-model-v1-"+state.dataset.data_version;
function message(node, text="") { node.textContent=text; node.hidden=!text; }
function setRoute() {
  const requested = location.hash.slice(1);
  const page = ["foto","latih","panduan"].includes(requested) ? requested : "foto";
  document.querySelectorAll(".page").forEach(panel=>panel.hidden=panel.id!==page);
  document.querySelectorAll("nav [data-route]").forEach(a=>{
    if(a.dataset.route===page) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current");
  });
  if (page!=="foto") { if(state.stream) stopCamera(); state.token++; }
  if(page==="foto" && state.photo) requestAnimationFrame(draw);
  document.title = ({foto:"Analisis foto",latih:"Pelatihan & evaluasi",panduan:"Panduan"})[page]+" · NeoJaundice Lab";
}
window.addEventListener("hashchange",()=>{setRoute();window.scrollTo(0,0);if(!el("foto").hidden && state.mode==="contoh" && !state.photo && state.examples.length) selectExample();});
function clearResult() {
  state.hasResult=false; el("result").hidden=true; el("result-empty").hidden=false;
  el("reference").hidden=true;el("reference-btn").setAttribute("aria-expanded","false");el("reference-btn").textContent="Lihat label rujukan";
}
function clearPhoto() {
  state.photo=null;state.example=null;state.geometry=null;clearResult();
  canvas.hidden=true;el("viewer-hint").hidden=true;el("empty-img").hidden=false;
  el("reset-roi").disabled=true;el("predict").disabled=true;el("adjust").hidden=true;
  el("empty-img").textContent="Pratinjau foto akan muncul di sini.";
  el("predict").textContent="Analisis foto";
  message(el("photo-msg")); resetCenter();
}
function resetCenter() {state.cx=.5;state.cy=.5;el("roi-x").value=50;el("roi-y").value=50;}
function acceptPhoto(img) {
  const w=img.naturalWidth||img.width, h=img.naturalHeight||img.height;
  if(Math.min(w,h)<64) throw new Error("Foto terlalu kecil. Pilih foto yang kedua sisinya minimal 64 piksel.");
  if(w*h>55000000) throw new Error("Resolusi foto terlalu besar. Perkecil hingga 55 megapiksel atau kurang.");
  state.photo={img,w,h};state.example=null;resetCenter();clearResult();
  canvas.hidden=false;el("empty-img").hidden=true;el("viewer-hint").hidden=false;
  el("predict").disabled=!state.model;el("reset-roi").disabled=false;el("adjust").hidden=false;
  message(el("photo-msg"));draw();
}
function draw() {
  if(!state.photo||el("foto").hidden||canvas.hidden) return;
  const bounds=canvas.getBoundingClientRect(); if(!bounds.width||!bounds.height) return;
  const dpr=Math.min(window.devicePixelRatio||1,2);
  canvas.width=Math.round(bounds.width*dpr);canvas.height=Math.round(bounds.height*dpr);
  const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);
  const {img,w,h}=state.photo;
  const ratio=Math.min(bounds.width/w,bounds.height/h);
  const dw=w*ratio, dh=h*ratio, ox=(bounds.width-dw)/2, oy=(bounds.height-dh)/2;
  ctx.drawImage(img,ox,oy,dw,dh);state.geometry={ox,oy,dw,dh};
  const patch=NeoLab.roi(w,h,state.cx,state.cy);
  const x=ox+patch.x*ratio,y=oy+patch.y*ratio,s=patch.side*ratio, edge=Math.max(7,s*.20);
  ctx.strokeStyle="#213a30";ctx.lineWidth=3.5;ctx.strokeRect(x,y,s,s);
  ctx.strokeStyle="#f7d175";ctx.lineWidth=1.5;ctx.strokeRect(x,y,s,s);
  ctx.strokeStyle="#fff1ba";ctx.lineWidth=3;
  for(const [cx,cy,sx,sy] of [[x,y,1,1],[x+s,y,-1,1],[x,y+s,1,-1],[x+s,y+s,-1,-1]]) {
    ctx.beginPath();ctx.moveTo(cx+sx*edge,cy);ctx.lineTo(cx,cy);ctx.lineTo(cx,cy+sy*edge);ctx.stroke();
  }
}
function moveROI(x,y) {
  if(!state.photo) return;
  state.cx=Math.min(1,Math.max(0,x));state.cy=Math.min(1,Math.max(0,y));
  el("roi-x").value=Math.round(state.cx*100);el("roi-y").value=Math.round(state.cy*100);
  clearResult();message(el("photo-msg"));draw();
}
canvas.addEventListener("click",event=>{
  if(!state.geometry) return;
  const b=canvas.getBoundingClientRect(), g=state.geometry;
  const x=(event.clientX-b.left-g.ox)/g.dw, y=(event.clientY-b.top-g.oy)/g.dh;
  if(x>=0&&x<=1&&y>=0&&y<=1) moveROI(x,y);
});
new ResizeObserver(draw).observe(el("viewer"));
el("roi-x").oninput=()=>moveROI(Number(el("roi-x").value)/100,state.cy);
el("roi-y").oninput=()=>moveROI(state.cx,Number(el("roi-y").value)/100);
el("reset-roi").onclick=()=>moveROI(.5,.5);
function valuesFromPhoto() {
  const {img, w, h} = state.photo;
  const box = NeoLab.roi(w, h, state.cx, state.cy);
  const patch = document.createElement("canvas");
  patch.width = patch.height = box.side;
  const ctx = patch.getContext("2d", {willReadFrequently:true, colorSpace:"srgb"});
  ctx.drawImage(img, box.x, box.y, box.side, box.side, 0, 0, box.side, box.side);
  return NeoLab.extract(ctx.getImageData(0, 0, box.side, box.side).data);
}
function analyze() {
  if (!state.model || (!state.photo && !state.example)) return;
  try {
    const values = state.example
      ? [state.example.L, state.example.a, state.example.b]
      : valuesFromPhoto();
    const prob=NeoLab.score(state.model,values), high=prob>.5;
    clearResult();message(el("photo-msg"));
    el("out-label").textContent=label(high);
    document.querySelector(".result-tint").classList.toggle("high",high);
    el("out-score").textContent=dec(prob,3);el("marker").style.left=(prob*100)+"%";
    ["out-L","out-a","out-b"].forEach((k,i)=>el(k).textContent=dec(values[i],1));
    el("result-empty").hidden=true;el("result").hidden=false;state.hasResult=true;
    el("reference-wrap").hidden=!state.example;
    if(state.example) {
      const entry=state.model.predictions.find(r=>r.id===state.example.id);
      el("reference").textContent="Label rujukan "+label(entry.label).toLowerCase()+". Prediksi untuk contoh ini "+(Number(high)===entry.label?"sesuai.":"berbeda dari label rujukan.");
    }
  } catch(err) {clearResult();message(el("photo-msg"),err.message);}
}
el("predict").onclick=analyze;
el("reference-btn").onclick=()=>{
 const expanded=el("reference").hidden;el("reference").hidden=!expanded;
 el("reference-btn").textContent=expanded?"Sembunyikan label rujukan":"Lihat label rujukan";
 el("reference-btn").setAttribute("aria-expanded",String(expanded));
};
async function loadImage(url) {
 const img=new Image();img.decoding="async";img.src=url;
 try {await img.decode();} catch {throw new Error("Foto tidak dapat dibaca. Pilih berkas JPG atau PNG yang utuh.");}
 return img;
}
function selectExample() {
  state.token++;
  clearPhoto();
  const selected = state.examples[Number(el("example").value) || 0];
  if (!selected) return;
  state.example = state.dataset.rows.find(row => row.id === selected.id);
  if (!state.example) {
    message(el("photo-msg"), "Fitur contoh ini tidak tersedia.");
    return;
  }
  el("empty-img").textContent = selected.name + " menggunakan tiga nilai warna dari foto uji. Pilih Unggah atau Kamera untuk mencoba gambar.";
  el("predict").textContent = "Hitung prediksi contoh";
  el("predict").disabled = !state.model;
  analyze();
}
el("example").onchange=selectExample;
el("file").onchange=async event=>{
  const file=event.target.files[0]; if(!file) return;
  const seq=++state.token;clearPhoto();
  if(file.size>20*1024*1024){message(el("photo-msg"),"Batas ukuran 20 MB per foto.");return;}
  if(!["image/jpeg","image/png"].includes(file.type)&&!(/\.(jpg|jpeg|png)$/i.test(file.name))){message(el("photo-msg"),"Pilih berkas JPG atau PNG.");return;}
  const url=URL.createObjectURL(file);
  try {const img=await loadImage(url);if(seq!==state.token)return;acceptPhoto(img);}
  catch(err){if(seq===state.token)message(el("photo-msg"),err.message);}
  finally {URL.revokeObjectURL(url);}
};
function stopCamera() {
 if(state.stream){state.stream.getTracks().forEach(t=>t.stop());state.stream=null;}
 el("video").srcObject=null;el("video").hidden=true;el("take").hidden=true;el("stop-camera").hidden=true;
 el("open-camera").hidden=false;
 if(state.photo){canvas.hidden=false;el("empty-img").hidden=true;el("viewer-hint").hidden=false;draw();}
 else el("empty-img").hidden=false;
}
el("open-camera").onclick=async()=>{
  const seq=++state.token;message(el("photo-msg"));
  let stream;
  try {
    if(!navigator.mediaDevices?.getUserMedia)throw new Error("unavailable");
    stream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:"environment"},width:{ideal:1280},height:{ideal:960}}});
    if(seq!==state.token||state.mode!=="kamera"||el("foto").hidden) {stream.getTracks().forEach(t=>t.stop());return;}
    clearPhoto();state.stream=stream;
    const v=el("video");v.hidden=false;el("empty-img").hidden=true;v.srcObject=stream;await v.play();
    if(seq!==state.token||state.stream!==stream) return;
    el("open-camera").hidden=true;el("stop-camera").hidden=false;el("take").hidden=false;
  } catch(err){
    if(stream) stream.getTracks().forEach(t=>t.stop());
    if(seq!==state.token) return;
    stopCamera();message(el("photo-msg"),"Kamera belum dapat dibuka. Izinkan kamera di browser, buka halaman melalui HTTPS, atau gunakan tab Unggah untuk memilih foto dari galeri.");
  }
};
el("stop-camera").onclick=()=>{state.token++;stopCamera();};
el("take").onclick=()=>{
 const v=el("video");
 if(!v.videoWidth){message(el("photo-msg"),"Tunggu hingga pratinjau kamera muncul.");return;}
 const img=document.createElement("canvas");img.width=v.videoWidth;img.height=v.videoHeight;
 img.getContext("2d").drawImage(v,0,0);stopCamera();acceptPhoto(img);
};
function setMode(mode) {
 if(state.mode===mode)return;state.token++;stopCamera();clearPhoto();state.mode=mode;
 ["contoh","unggah","kamera"].forEach(k=>el("mode-"+k).hidden=k!==mode);
 document.querySelectorAll("[data-mode]").forEach(b=>{const active=b.dataset.mode===mode;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active));});
 el("file").value="";if(mode==="contoh") selectExample();
}
document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>setMode(b.dataset.mode));
window.addEventListener("pagehide",stopCamera);
document.addEventListener("visibilitychange",()=>{if(document.hidden&&state.mode==="kamera"){state.token++;stopCamera();}});
function csvDownload() {
 const table=[["id_bayi","label_rujukan","prediksi","skor_kelas_tinggi"],
   ...state.model.predictions.map(r=>[r.id,r.label,r.predicted,Number(r.score).toFixed(6)])];
 const blob=new Blob([table.map(row=>row.join(",")).join("\r\n")+"\r\n"],{type:"text/csv;charset=utf-8"});
 const url=URL.createObjectURL(blob),a=document.createElement("a");
 a.href=url;a.download="prediksi_uji_neojaundice.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),4000);
}
el("export").onclick=csvDownload;
function drawMetrics(){
 const m=state.model,t=m.test,n=m.train.n;
 el("train-info").textContent=n+" bayi latih · "+t.n+" bayi uji · 3 fitur warna · seed "+m.seed;
 const metric=(name,value,desc)=>'<div class="metric"><span>'+name+'</span><b>'+value+'</b><small>'+desc+'</small></div>';
 el("metrics").innerHTML=[metric("Akurasi",pct(t.accuracy),"Semua prediksi benar"),metric("Sensitivitas",pct(t.sensitivity),"Kelas tinggi terdeteksi"),metric("Spesifisitas",pct(t.specificity),"Kelas rendah dikenali"),metric("ROC-AUC",dec(t.auc,3),"Pemisahan kedua kelas")].join("");
 el("matrix").innerHTML='<table class="confusion" aria-label="Matriks kebingungan data uji"><thead><tr><th scope="col">Rujukan / Prediksi</th><th scope="col">Rendah</th><th scope="col">Tinggi</th></tr></thead><tbody><tr><th scope="row">Rendah</th><td class="correct">'+Number(t.tn)+'</td><td class="error">'+Number(t.fp)+'</td></tr><tr><th scope="row">Tinggi</th><td class="error">'+Number(t.fn)+'</td><td class="correct">'+Number(t.tp)+'</td></tr></tbody></table>';
 el("misses").textContent="Dari "+t.high+" bayi berlabel tinggi, "+t.tp+" dikenali dan "+t.fn+" terlewat. Sebanyak "+t.fp+" bayi berlabel rendah diprediksi tinggi.";
 const mean=m.cv.reduce((a,b)=>a+b,0)/m.cv.length;
 const stat=(name,value)=>"<p><span>"+name+"</span><b>"+value+"</b></p>";
 el("comparison").innerHTML=stat("Selalu menebak rendah",pct(m.baseline))+stat("Akurasi uji Random Forest",pct(t.accuracy))+stat("Validasi silang 5 lipatan¹",pct(mean));
 el("ci-info").textContent="Interval kepercayaan 95% untuk akurasi uji "+pct(t.accuracy_ci[0])+" hingga "+pct(t.accuracy_ci[1])+" (Wilson). ¹Rata-rata validasi silang hanya dari data latih.";
 el("training-detail").innerHTML='<p>Presisi kelas tinggi <b>'+pct(t.precision)+'</b>, F1 kelas tinggi <b>'+dec(t.f1,3)+'</b>, dan balanced accuracy <b>'+pct(t.balanced_accuracy)+'</b>. Akurasi pada data latih '+pct(m.train.accuracy)+'.</p><p>Latih: '+Number(n-m.train.high)+' rendah dan '+Number(m.train.high)+' tinggi. Uji: '+Number(t.n-t.high)+' rendah dan '+Number(t.high)+' tinggi. Label positif adalah kelompok bilirubin tinggi.</p><p>100 pohon, kedalaman maksimum 5, minimal 5 sampel per daun, 2 fitur kandidat per percabangan. Bobot kelas disesuaikan pada tiap sampel bootstrap. Ambang prediksi tetap 0,5. Seluruh parameter ditetapkan sebelum melihat data uji.</p>';
 el("train-btn").disabled=!!state.worker;
}
function useModel(m) {state.model=m;el("model-status").textContent="Model siap";drawMetrics();if(state.photo || state.example)el("predict").disabled=false;}
function validModel(m) {
 return !!m&&m.method==="rf-lab-chest-v1"&&m.data_version===state.dataset.data_version&&m.trees?.length===100&&
   m.predictions?.length===149&&m.test?.n===149&&m.cv?.length===5&&Number.isFinite(m.test.auc);
}
el("train-btn").onclick=()=>{
 if(state.worker||!state.dataset)return;
 const output=el("train-status"), btn=el("train-btn");btn.disabled=true;btn.textContent="Sedang melatih…";
 const finish=()=>{if(state.worker)state.worker.terminate();state.worker=null;btn.disabled=false;btn.textContent="Latih ulang model";};
 const fail=()=>{finish();message(output,"Pelatihan belum selesai. Coba ulang saat koneksi stabil atau jalankan versi Streamlit dari paket proyek. Model terlatih sebelumnya tetap tersedia untuk analisis.");};
 try {
   state.worker=new Worker("train-worker.js");state.worker.onerror=fail;
   state.worker.onmessage=event=>{
     const data=event.data;
     if(data.type==="progress"){message(output,data.text);return;}
     if(data.type!=="done"||!validModel(data.model)){fail();return;}
     finish();useModel(data.model);
     let stored=true;try{localStorage.setItem(cacheKey(),JSON.stringify(data.model));}catch{stored=false;}
     message(output,stored?"Pelatihan selesai. Hasil uji diperbarui dan model tersimpan di browser ini.":"Pelatihan selesai. Model aktif untuk sesi ini.");if(state.hasResult)analyze();
   };
   message(output,"Menyiapkan pelatihan…");state.worker.postMessage(state.dataset);
 } catch{fail();}
};
async function getJSON(path){const r=await fetch(path);if(!r.ok)throw new Error("Gagal memuat data.");return r.json();}
async function start(){
 setRoute();
 try {
   const [ds,model,ex]=await Promise.all([getJSON("data/features.json"),getJSON("data/model.json"),getJSON("data/examples.json")]);
   state.dataset=ds;state.examples=ex;let saved;
   try{saved=JSON.parse(localStorage.getItem(cacheKey()));}catch{}
   useModel(validModel(saved)?saved:model);
   el("example").replaceChildren(...ex.map((item,i)=>new Option(item.name,i)));
   el("loading").hidden=true;
   if(!el("foto").hidden&&state.mode==="contoh") selectExample();
 } catch{message(el("loading"),"Data proyek gagal dimuat. Muat ulang halaman atau buka versi laptop dari paket proyek.");}
}
start();
