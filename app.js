const $ = id => document.getElementById(id);
let allQuotes=[], activeExchange="ALL", side="BUY";
const fmt = n => "₹" + Number(n||0).toLocaleString("en-IN",{minimumFractionDigits:2,maximumFractionDigits:2});
const signed = n => (n>=0?"+":"") + fmt(n);
function toast(msg){const t=$("toast");t.textContent=msg;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),3200)}
function exchangeQuotes(ex){return allQuotes.filter(q=>q.exchange===ex)}
function updateSymbolOptions(){
 const ex=$("exchange").value, list=exchangeQuotes(ex), sel=$("symbol"), old=sel.value;
 sel.innerHTML=list.map(q=>`<option value="${q.symbol}">${q.symbol} — ${q.name}</option>`).join("");
 if(list.some(q=>q.symbol===old))sel.value=old;
 updateEstimate();
}
function selectedQuote(){return allQuotes.find(q=>q.exchange===$("exchange").value&&q.symbol===$("symbol").value)}
function updateEstimate(){const q=selectedQuote();$("estimate").textContent=q?fmt(q.price*Math.max(0,Number($("quantity").value)||0)):"₹—"}
function renderQuotes(){
 const rows=allQuotes.filter(q=>activeExchange==="ALL"||q.exchange===activeExchange);
 $("quotes").innerHTML=rows.map(q=>`<tr><td><span class="symbol">${q.symbol}</span><span class="name">${q.name}</span></td><td><span class="exchange-tag">${q.exchange}</span></td><td><b>${fmt(q.price)}</b></td><td class="${q.change>=0?'up':'down'}">${q.change>=0?'▲':'▼'} ${fmt(Math.abs(q.change))}</td><td><button class="mini-buy" data-buy="${q.exchange}|${q.symbol}">Trade</button></td></tr>`).join("");
 document.querySelectorAll("[data-buy]").forEach(b=>b.onclick=()=>{const [ex,sym]=b.dataset.buy;$("exchange").value=ex;updateSymbolOptions();$("symbol").value=sym;updateEstimate();document.querySelector(".order-panel").scrollIntoView({behavior:"smooth"})});
}
async function loadQuotes(){try{const r=await fetch("/api/quotes");const d=await r.json();if(!r.ok)throw Error(d.detail||"Market data unavailable");allQuotes=d.quotes;renderQuotes();updateSymbolOptions();const badge=document.querySelector(".badge");badge.textContent=d.mode==="LIVE"?"UPSTOX LIVE":"SIMULATED DATA";badge.style.background=d.mode==="LIVE"?"#e5f8f1":"#fff3dd";badge.style.color=d.mode==="LIVE"?"#0d9b74":"#b27a20";document.querySelector(".market-panel .panel-head p").textContent=d.mode==="LIVE"?"Upstox market quotes · refreshed every 3 seconds":"Indicative prices · simulated ticks"}catch(e){toast(e.message||"Could not load market data.")}}
async function loadDashboard(){
 const r=await fetch("/api/dashboard"),d=await r.json();
 $("equity").textContent=fmt(d.equity);$("cash").textContent=fmt(d.cash);$("mv").textContent=fmt(d.market_value);
 $("pnl").textContent=signed(d.unrealized_pnl);$("pnl").className=d.unrealized_pnl>=0?"positive":"negative";
 $("holdings").innerHTML=d.holdings.length?d.holdings.map(h=>`<tr><td><span class="symbol">${h.symbol}</span></td><td><span class="exchange-tag">${h.exchange}</span></td><td>${h.quantity}</td><td>${fmt(h.avg_price)}</td><td>${fmt(h.ltp)}</td><td>${fmt(h.market_value)}</td><td class="${h.pnl>=0?'up':'down'}">${signed(h.pnl)}</td></tr>`).join(""):`<tr><td colspan="7" class="empty">No holdings yet. Select an instrument and place a paper order.</td></tr>`;
 $("orders").innerHTML=d.orders.length?d.orders.map(o=>`<tr><td>${o.time}</td><td><b>${o.symbol}</b></td><td>${o.exchange}</td><td class="${o.side==='BUY'?'up':'down'}">${o.side}</td><td>${o.quantity}</td><td>${fmt(o.price)}</td><td><span class="exchange-tag">${o.status}</span></td></tr>`).join(""):`<tr><td colspan="7" class="empty">No orders placed.</td></tr>`;
}
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));b.classList.add("active");activeExchange=b.dataset.ex;renderQuotes()});
document.querySelectorAll(".side").forEach(b=>b.onclick=()=>{document.querySelectorAll(".side").forEach(x=>x.classList.remove("active"));b.classList.add("active");side=b.dataset.side;$("submitBtn").textContent=side+" / PLACE PAPER ORDER";$("submitBtn").classList.toggle("sell-mode",side==="SELL")});
$("exchange").onchange=updateSymbolOptions;$("symbol").onchange=updateEstimate;$("quantity").oninput=updateEstimate;
$("orderForm").onsubmit=async e=>{e.preventDefault();const payload={exchange:$("exchange").value,symbol:$("symbol").value,side,quantity:Number($("quantity").value)};const btn=$("submitBtn");btn.disabled=true;try{const r=await fetch("/api/order",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const d=await r.json();if(!r.ok)throw Error(d.detail||"Order failed");toast(d.message);await loadDashboard()}catch(err){toast(err.message)}finally{btn.disabled=false}};
$("resetBtn").onclick=async()=>{if(!confirm("Reset the paper account? All holdings and order history will be deleted."))return;const r=await fetch("/api/reset",{method:"POST"});const d=await r.json();toast(d.message);loadDashboard()};
async function refresh(){await loadQuotes();await loadDashboard()}
refresh();setInterval(refresh,3000);
