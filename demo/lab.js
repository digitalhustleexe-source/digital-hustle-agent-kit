"use strict";
const $ = id => document.getElementById(id);
for(let i=0;i<180;i+=5){
  const ellipse=document.createElementNS("http://www.w3.org/2000/svg","ellipse");
  ellipse.setAttribute("rx",175); ellipse.setAttribute("ry",55);
  ellipse.setAttribute("transform","rotate("+i+")"); $("orbit").append(ellipse);
}
const fmt=n=>n.toLocaleString("en-US");
const colors=["#6cf2d6","#b198ff","#77baff"];
const money=n=>"$"+(typeof n==="string"?n:n.toFixed(8)).replace(/(\.\d{3}.*?)0+$/,"$1");
function sample(){
  if(!$("max").checkValidity()||!$("usd").checkValidity()||!$("max").value||!$("usd").value){
    $("status").textContent="CHECK LIMITS";$("status").className="flag bad";return;
  }
  const values=[...document.querySelectorAll("article input")].map(el=>+el.value);
  const agents=[["Planner",4000,25000,100000],["Builder",8000,55000,270000],["Reviewer",2000,20000,80000]]
    .map(([name,cached,cap,dollars],i)=>{
      const input=values[2*i], output=values[2*i+1], tokens=input+output;
      const micro=2*(input-cached)+cached/2+8*output;
      return {name,tokens,usd:micro/1e6,over:tokens>cap||micro>dollars};
    });
  draw(agents,+$("max").value,+$("usd").value);
}
function draw(agents,cap,usd,report){
  const tokens=agents.reduce((a,b)=>a+b.tokens,0);
  const cost=report?report.team.usd:agents.reduce((a,b)=>a+Math.round(b.usd*1e8),0);
  const over=report?report.team.exceeded.length:tokens>cap||cost>Math.round(usd*1e8);
  const names=agents.filter(a=>a.over).map(a=>a.name);
  $("status").textContent=over?"TEAM OVER LIMIT":names.length?"AGENT OVER LIMIT":"WITHIN LIMITS";
  $("status").className="flag"+(over||names.length?" bad":"");
  $("tokens").textContent=fmt(tokens); $("cost").textContent=money(report?cost:cost/1e8);
  $("meter").replaceChildren();
  agents.forEach((a,i)=>{
    const part=document.createElement("span");
    part.style.background=colors[i%3];part.style.width=(100*a.tokens/Math.max(cap,tokens,1))+"%";
    $("meter").append(part);
    const card=$("cards").children[i];
    card.querySelector("b").textContent=fmt(a.tokens)+" tokens";
    card.querySelector("strong").textContent=money(a.usd);
    card.querySelector(".flag").textContent=a.over?"OVER":"PASS";
    card.querySelector(".flag").className="flag"+(a.over?" bad":"");
    card.querySelectorAll("input").forEach(el=>el.previousElementSibling.textContent=fmt(+el.value));
  });
  $("mode").textContent=(report?"Local report · "+report.responses+" responses":"Sample · "+fmt(cap)+" token cap")+(names.length?" · Check "+names.join(", "):"");
}
function card(name,i){
  const el=document.createElement("article");
  el.innerHTML='<div class="row"><h2></h2><span class="flag"></span></div><p><b></b></p><strong></strong>';
  el.querySelector("h2").textContent=name;el.querySelector("h2").style.color=colors[i%3];
  $("cards").append(el);return el;
}
let selection = 0;
function init(spike=false){
  selection++;
  $("cards").replaceChildren(); $("limits").hidden=false;$("limits").style.display="flex";
  $("note").hidden=false;$("error").textContent="";$("usd").value="0.50";$("max").value="100000";
  [["Planner",14000,3000,4000,"25k / $0.10"],["Builder",38000,spike?20000:12000,8000,"55k / $0.27"],["Reviewer",12000,4000,2000,"20k / $0.08"]].forEach(([name,x,y,c,limit],i)=>{
    const el=card(name,i);
    el.insertAdjacentHTML("beforeend",'<p>Limit '+limit+'</p><label>Input ('+fmt(c)+' cached) · <output></output><input type="range" min="'+c+'" max="80000" step="1000" value="'+x+'"></label><label>Output · <output></output><input type="range" min="0" max="50000" step="1000" value="'+y+'"></label>');
  });
  sample();
}
$("cards").oninput=sample;$("limits").oninput=sample;
$("spike").onclick=()=>init(true);$("reset").onclick=()=>init();
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;e.target.value="";
  const current = ++selection;
  try {
    if (file.size > 1000000) throw new Error("Report too large");
    const data = JSON.parse(await file.text());
    if (current !== selection) return;
    const rows = readBudgetReport(data);
    $("error").textContent = "";
    $("cards").replaceChildren();
    $("limits").style.display = "none";
    $("note").hidden = true;
    rows.forEach((a,i) => card(a.name,i));
    draw(rows, data.team.tokens, 0, data);
  } catch {
    if (current !== selection) return;
    $("status").textContent = "INVALID REPORT";
    $("status").className = "flag bad";
    $("tokens").textContent = $("cost").textContent = "—";
    $("cards").replaceChildren();
    $("meter").replaceChildren();
    $("limits").style.display = "none";
    $("note").hidden = true;
    $("mode").textContent = "No report loaded";
    $("error").textContent = "Check the JSON format, totals and decision. Open a budget.py report with 1–100 agents, up to 1 MB.";
  }
};
init();
