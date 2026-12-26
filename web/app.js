'use strict';
const $ = id => document.getElementById(id);
const icon = name => '<svg class="ic" aria-hidden="true"><use href="#'+name+'"/></svg>';
const number = p => (p / 100).toLocaleString('en-IN', {maximumFractionDigits: 2});
const money = p => (p < 0 ? '−' : '') + '₹' + number(Math.abs(p));
let current, mode, chatVersion = 0, previewVersion = 0, custVersion = 0, busy = false;
const prompts = [
  ['graph','How much more to reach the next tier?','Next tier'],
  ['calc','How is my rebate calculated?','Calculation'],
  ['clock','What is my settlement status?','Settlement'],
  ['receipt','Can I download my statement?','Statement'],
  ['receipt','Which invoices count?','Invoices'],
  ['graph','What if I spend ₹1,20,000?','What if?'],
  ['medal','What is my current rebate?','Balance']
];
const path = () => '/api/customers/'+current.id;
async function api(url,opts) {
  const r=await fetch(url,opts);
  if (!r.ok) throw Error('HTTP '+r.status);
  return r.json();
}
function error(msg='') {
  $('error').textContent=msg;
  $('error').hidden=!msg;
}
function el(tag,cls,text) {
  const n=document.createElement(tag);
  n.className=cls;
  if (text!==undefined) n.textContent=text;
  return n;
}
function welcome() {
  chatVersion++;busy=false;
  $('feed').textContent='';
  $('ask').value=''; updateSend();
  message('Hi! I can help you check your rebate, understand your tier or see how a new purchase would affect your earnings.');
  $('feed').append(el('p','suggest','Suggested questions'));
  for (const [symbol,q] of prompts.slice(0,4)) {
    const btn=el('button','prompt');
    btn.innerHTML=icon(symbol)+q+icon('arrow');
    btn.onclick=()=>send(q);
    $('feed').append(btn);
  }
  $('feed').scrollTop=0;
}
function message(text,who='bot'){
  const box=el('div','msg '+who,text);
  $('feed').append(box);
  return box;
}
function updateSend(){
  document.querySelector('.send').disabled=busy||!current||!$('ask').value.trim();
}
function scrollDown() { $('feed').scrollTop=$('feed').scrollHeight; }
function openLedger() { $('ledger').showModal(); }
async function send(q){
  if (!q || busy || !current) return;
  const version=chatVersion;
  busy=true;$('ask').value='';updateSend();
  document.querySelectorAll('.suggest,.prompt,.chips').forEach(n=>n.remove());
  message(q,'user');
  const pending=message('Checking…');scrollDown();
  try {
    const a=await api(path()+'/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});
    if(version!==chatVersion) return;
    pending.textContent=a.message;
    if(a.action){
      const btn=el(a.action==='statement'?'a':'button','action');
      if(a.action==='statement'){
        btn.href=$('downloadLink').href;btn.download='';
        btn.innerHTML=icon('download')+'Download PDF';
      }else if(a.action==='ledger'){
        btn.onclick=openLedger;btn.innerHTML=icon('receipt')+'View ledger';
      }else{
        btn.innerHTML=icon('calc')+'Open simulator';
        btn.onclick=()=>{
          if(a.extra!=null) setExtra(a.extra);
          $('calculator').scrollIntoView({block:'center'});
          $('purchase').focus({preventScroll:true});$('purchase').select();
        };
      }
      pending.append(btn);
    }
    if(mode==='ibm') pending.append(el('span','source',a.engine));
    const chips=el('div','chips');
    for(const [,question,short] of prompts.filter(p=>p[1]!==q).slice(0,4)){
      const b=el('button','action',short);b.onclick=()=>send(question);chips.append(b);
    }
    $('feed').append(chips);
  }catch(e){
    if(version===chatVersion) pending.textContent='I couldn’t reach the server. Check that RebateDesk is running and try again.';
  }finally{
    if(version===chatVersion){busy=false;updateSend();scrollDown();}
  }
}
function displayProjection(p){
  $('projected').textContent=money(p.rebate);
  $('projectedTier').textContent=p.tier+' · '+p.rate+'%';
  $('increase').textContent=p.increase?'+'+money(p.increase):'';
  $('hint').textContent='Based on '+money(p.net)+' in net purchases.';
}
function resetProjection(msg){
  $('projected').textContent='—';
  $('increase').textContent=$('projectedTier').textContent='';
  $('hint').textContent=msg;
}
async function preview(){
  const v=++previewVersion;
  const raw=$('purchase').value.trim();
  if(!/^(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?$/.test(raw)){
    return resetProjection('Enter a positive amount or zero, with up to two decimal places.');
  }
  const p=Math.round(Number(raw.replace(/,/g,''))*100);
  if(p>1e9) return resetProjection('Use an amount up to ₹1,00,00,000.');
  const slider=$('slider');
  slider.max=Math.max(300000,Math.ceil(p/10000000)*100000);
  slider.value=p/100;
  $('maximum').textContent=money(slider.max*100);
  const pc=100*slider.value/slider.max;
  slider.style.background='linear-gradient(to right,#00755f '+pc+'%,#e3ece8 '+pc+'%)';
  try {
    const result=await api(path()+'/projection?extra='+p);
    if(v===previewVersion) displayProjection(result);
  }catch(e){if(v===previewVersion) resetProjection('Unable to calculate. Please retry.');}
}
function setExtra(p){$('purchase').value=number(p);preview();}
function resetExtra(){setExtra(current.next?.gap??5000000);}
async function loadCustomer(){
  const id=$('customer').value, version=++custVersion;
  chatVersion++;previewVersion++;
  error();
  try{
    const s=await api('/api/customers/'+id);
    if(version!==custVersion)return;
    current=s;
    $('accountName').textContent=s.name;
    $('avatar').textContent=s.name.split(' ').map(x=>x[0]).join('');
    $('tier').textContent=s.tier+' tier';
    $('earn').textContent=money(s.rebate);
    $('basis').textContent=s.rate+'% of '+money(s.net)+' in net purchases';
    $('nextLabel').textContent=s.next?'Next tier · '+s.next.tier:'Gold · Highest tier';
    $('gap').textContent=s.next?money(s.next.gap)+' to go':'Top rate reached';
    const pct=s.next?Math.floor(100*s.net/s.next.target):100;
    $('bar').style.width=pct+'%';
    $('progress').textContent=s.next?pct+'% of target':'All tiers unlocked';
    $('target').textContent=s.next?money(s.next.target):money(s.net)+' eligible';
    $('downloadLink').href=path()+'/statement.pdf';
    $('whose').textContent=s.name+' · Q4 2026';
    $('entries').textContent='';
    for(const e of s.entries){
      const tr=el('tr','');
      for(const str of [e.posted,e.ref,money(e.paise)]) tr.append(el('td','',str));
      $('entries').append(tr);
    }
    $('total').textContent=money(s.net);
    resetExtra(); welcome();
  }catch(e){if(version===custVersion){if(current){$('customer').value=current.id;welcome();}error('Unable to load this customer. Please refresh.');}}
}
async function start(){
  const check=el('div','');
  check.style.cssText='display:flex;flex-direction:column;row-gap:1px;position:absolute';
  check.append(el('i',''),el('i',''));
  document.body.append(check);
  if(check.scrollHeight!==1) document.body.classList.add('nogap');
  check.remove();
  const art=document.querySelector('.art');
  for(let i=0;i<38;i++){
    const curve=document.createElementNS('http://www.w3.org/2000/svg','path');
    curve.setAttribute('d','M '+(155+6*i)+' 295 C '+(352+2*i)+' '+(225-i*6)+' '+(294+5*i)+' '+(72+6*i)+' 525 '+(-21+i*3.7));
    curve.setAttribute('stroke','#a2f6ce');curve.setAttribute('fill','none');
    curve.setAttribute('stroke-opacity',.07+i*.005);curve.setAttribute('stroke-width','.9');
    art.append(curve);
  }
  try{
    const data=await api('/api/customers');
    mode=data.mode;
    $('mode').textContent=mode==='ibm'?'IBM mode · see reply source':'Local ML · Demo data';
    $('privacy').textContent=mode==='ibm'?'Questions go to IBM Cloud. Use fictional data only.':'Demo data only. Your questions stay on this device.';
    for (const c of data.customers) $('customer').add(new Option(c.name,c.id));
    await loadCustomer();
  }catch(e){error('Start the Python server and open http://127.0.0.1:8000 in your browser.');}
}
$('customer').onchange=loadCustomer;
$('question').onsubmit=e=>{e.preventDefault();send($('ask').value.trim());};
$('ask').oninput=updateSend;
$('purchase').oninput=preview;
$('purchase').onblur=()=>{if($('projected').textContent!=='—')$('purchase').value=number(Math.round(Number($('purchase').value.replace(/,/g,''))*100));};
$('slider').oninput=()=>setExtra($('slider').value*100);
$('restore').onclick=resetExtra;
$('transactions').onclick=openLedger;
$('close').onclick=()=>$('ledger').close();
$('reset').onclick=welcome;
start();
