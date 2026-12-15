import { checked, decode, encode, estimate, positions, resized } from "./quote.mjs";

const $ = id => document.getElementById(id);
const local = document.documentElement.dataset.mode === "local";
const amount = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g," ") + " ₽";
const node = (tag,text,cls) => {
  const part = document.createElement(tag);
  if (text != null) part.textContent = text;
  if (cls) part.className = cls;
  return part;
};
const labels = {
  base:"Основание и крепёж", shelves:"Горизонтальные полки", dividers:"Перегородки и боковины",
  doors:"Дверцы", assembly:"Сборка",
};
const views=[
  ["room-moss","Мох","Стеллаж с четырьмя оливковыми дверцами в светлой комнате"],
  ["detail-clay","Глина","Крупный план терракотовой дверцы и деревянной ручки"],
  ["side-chalk","Мел","Светлые дверцы и открытые полки, вид слева"],
];
let currentView=0;
function showView(delta) {
  currentView=(currentView+delta+views.length)%views.length;
  const [file,name,description]=views[currentView];
  $("scene").src="./images/"+file+".webp";
  $("scene").alt=description;
  $("counter").textContent="0"+(currentView+1)+" / 03";
  $("colorTitle").textContent=name+" · 162 × 120 см";
}
$("prev").onclick=()=>showView(-1);
$("next").onclick=()=>showView(1);

let prices, spec, quote, activeSubmission, lastSubmission;
const base = $("outline");
const front = $("front");
const stage = document.querySelector(".stage");

function sizing() {
  if (!quote) return;
  const {width,height}=quote.dimensions_cm;
  const style=getComputedStyle(stage);
  const heightLimit=stage.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
  const widthLimit=stage.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);
  const scale=Math.min(widthLimit/width,heightLimit/height);
  base.style.setProperty("--width-limit",Math.floor(width*scale)+"px");
  base.style.setProperty("--aspect",width+"/"+height);
  base.style.setProperty("--body-height",((height-prices.module.feet)/height*100)+"%");
  base.style.setProperty("--wood",Math.max(3,prices.module.board*scale)+"px");
}
new ResizeObserver(sizing).observe(stage);

function updateScene() {
  const {width,height,depth}=quote.dimensions_cm;
  $("width").textContent=width+" см";
  $("height").textContent=height+" см";
  $("sizes").textContent=width+" × "+height+" × "+depth+" см. Дверцы — "+spec.doors.length;
  $("total").textContent=amount(quote.total_rub);
  $("assembly").checked=spec.assembly;
  const ids=positions(spec.columns,spec.rows);
  const previous=front.querySelectorAll("button");
  const changed=ids.length!==previous.length || ids.some((id,i)=>previous[i]?.dataset.cell!==id);
  if (changed) {
    front.replaceChildren(...ids.map(id=>{
      const button=node("button",null,"cell");
      button.type="button";
      button.dataset.cell=id;
      button.onclick=()=>{
        spec.doors=spec.doors.includes(id) ? spec.doors.filter(x=>x!==id) : [...spec.doors,id];
        refresh();
      };
      return button;
    }));
  }
  for (const button of front.children) {
    const id=button.dataset.cell;
    button.setAttribute("aria-label","Дверца "+id);
    button.setAttribute("aria-pressed",spec.doors.includes(id));
    button.title=(spec.doors.includes(id)?"Убрать дверцу ":"Добавить дверцу ")+id;
  }
  base.style.setProperty("--cols",spec.columns);
  base.style.setProperty("--rows",spec.rows);
  base.style.setProperty("--finish",prices.finishes[spec.finish].color);
  for (const key of ["columns","rows","finish"]) {
    for (const button of $(key==="finish"?"finishes":key).children) {
      button.setAttribute("aria-pressed",button.dataset.choice===String(spec[key]));
    }
  }
  sizing();
}

function permanentLink() {
  const url = new URL(location.pathname,location.origin);
  url.search=encode(spec);
  url.hash="design";
  return url.href;
}

function clearStatus() {
  activeSubmission=null;
  $("submit").disabled=false;
  $("outcome").textContent="";
}

function refresh(alert="",changeUrl=true) {
  spec=checked(spec,prices);
  quote=estimate(spec,prices);
  clearStatus();
  $("notice").textContent=alert;
  $("url").hidden=true;
  updateScene();
  renderEstimate();
  if (changeUrl) {
    const href=new URL(permanentLink());
    href.hash=location.hash;
    window.history.replaceState(null,"",href);
  }
}

function options() {
  const sizes=prices.module;
  for (const key of ["columns","rows"]) {
    for (let count=2;count<=5;count++) {
      const size=key==="columns" ? count*sizes.width+sizes.board : count*sizes.height+sizes.board+sizes.feet;
      const button=node("button",size+" см");
      button.type="button";
      button.dataset.choice=count;
      button.onclick=()=>{
        const before=spec.doors.length;
        const next={...spec,[key]:count};
        spec=resized(spec,next.columns,next.rows,prices);
        const removed=before-spec.doors.length;
        refresh(removed?"Убрали дверцы за пределами стеллажа. Количество — "+removed+".":"");
      };
      $(key).append(button);
    }
  }
  for (const [key,finish] of Object.entries(prices.finishes)) {
    const button=node("button",finish.name);
    button.type="button";
    button.dataset.choice=key;
    const swatch=node("span",null,"swatch");
    swatch.style.backgroundColor=finish.color;
    button.prepend(swatch);
    button.onclick=()=>{spec.finish=key;refresh();};
    $("finishes").append(button);
  }
  $("fee").textContent="+ "+amount(prices.assembly);
  $("assembly").onchange=event=>{spec.assembly=event.target.checked;refresh();};
  $("reset").onclick=()=>{spec=checked(prices.default,prices);refresh("Вернули исходный стеллаж.");};
  $("share").onclick=async()=>{
    const link=permanentLink();
    try {
      await navigator.clipboard.writeText(link);
      $("notice").textContent="Ссылка на этот вариант скопирована.";
    } catch {
      $("url").value=link;
      $("url").hidden=false;
      $("url").select();
      $("notice").textContent="Скопируйте выделенную ссылку.";
    }
  };
}

function description() {
  const {width,height,depth}=quote.dimensions_cm;
  const finish=spec.doors.length ? "Дверцы «"+prices.finishes[spec.finish].name+"» в ячейках "+spec.doors.join(", ")+"." : "Без дверец.";
  return "Стеллаж "+width+" × "+height+" × "+depth+" см. "+finish+(spec.assembly?" Со сборкой.":" Без сборки.");
}

function renderEstimate() {
  $("description").textContent=description();
  const drawing=$("sketch");
  drawing.style.setProperty("--cols",spec.columns);
  drawing.style.setProperty("--finish",prices.finishes[spec.finish].color);
  drawing.replaceChildren(...positions(spec.columns,spec.rows).map(id=>
    node("span",id,spec.doors.includes(id)?"closed":"open")));
  $("lines").replaceChildren(...quote.parts.map(part=>{
    const row=node("div",null,"line");
    const text=node("span",labels[part.id]);
    text.append(node("small",part.qty+" × "+amount(part.unit_rub)));
    row.append(text,node("strong",amount(part.sum_rub)));
    return row;
  }));
  $("grand").textContent=amount(quote.total_rub);
  $("estimate").dataset.revision=quote.revision;
}

function showEstimate() {
  $("estimate").showModal();
  $("estimate").scrollTop=0;
}

function download() {
  const body=[
    "Стык. Смета на стеллаж",description(),"",
    ...quote.parts.map(p=>labels[p.id]+" — "+p.qty+" × "+amount(p.unit_rub)+" = "+amount(p.sum_rub)),
    "","Всего "+amount(quote.total_rub),"Доставка не включена.",
    "",...Array.from({length:spec.rows},(_,i)=>positions(spec.columns,spec.rows)
      .slice(i*spec.columns,(i+1)*spec.columns).map(id=>id+(spec.doors.includes(id)?" [x]":" [ ]")).join("   ")),
    "[x] — дверца, [ ] — открытая ячейка.",
    "Ячейка A1 находится внизу слева. Столбцы идут слева направо, ряды снизу вверх.",
    "Демонстрационные цены по прайсу "+quote.revision+".","",permanentLink(),
  ].join("\r\n");
  const a=node("a");
  a.href=URL.createObjectURL(new Blob(["\uFEFF",body],{type:"text/plain;charset=utf-8"}));
  a.download="styk-"+spec.columns+"x"+spec.rows+".txt";
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),4000);
}

async function submit(event) {
  event.preventDefault();
  if (!local || $("submit").disabled) return;
  const form=new FormData(event.currentTarget);
  const request={configuration:spec,revision:quote.revision,expected_rub:quote.total_rub,
    name:form.get("name").trim(),contact:form.get("contact").trim()};
  // Keep the last attempt only in this tab. Changing a control and changing it back is a retry.
  const signature=JSON.stringify(request);
  if (lastSubmission?.signature!==signature) {
    lastSubmission={signature,id:crypto.randomUUID()};
  }
  const body={request_id:lastSubmission.id,...request};
  activeSubmission=body;
  $("submit").disabled=true;
  $("outcome").textContent="Сохраняем заявку…";
  try {
    const res=await fetch("./api/furniture/requests",{
      method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
    });
    if (activeSubmission!==body) return;
    if (!res.ok) {
      if (res.status===409) $("outcome").textContent="Условия изменились. Обновите страницу и заново проверьте смету.";
      else if (res.status===422) $("outcome").textContent="Проверьте имя и контакт. Введите тестовые данные без переносов строк.";
      else throw new Error("Cannot confirm submission");
      return;
    }
    const data=await res.json();
    if (activeSubmission!==body) return;
    $("outcome").textContent="Заявка № "+data.number+(data.repeat?" уже была сохранена.":" сохранена локально.")+
      " Сумма "+amount(data.quote.total_rub)+".";
  } catch {
    if (activeSubmission===body) {
      $("outcome").textContent="Не удалось проверить сохранение. Повторите отправку с теми же данными в этой вкладке.";
    }
  } finally {
    if (activeSubmission===body) $("submit").disabled=false;
  }
}

async function start() {
  const response=await fetch("./pricing.json");
  if (!response.ok) throw new Error("Missing price list");
  prices=await response.json();
  let note="";
  try { spec=decode(location.search,prices); }
  catch {
    spec=checked(prices.default,prices);
    note="В ссылке ошибка. Показываем исходный вариант.";
  }
  options();
  $("review").onclick=showEstimate;
  $("close").onclick=()=>$("estimate").close();
  $("download").onclick=download;
  $("print").onclick=()=>window.print();
  if (local) {
    $("submitForm").hidden=false;
    $("submitForm").onsubmit=submit;
    $("submitForm").oninput=clearStatus;
    $("scope").textContent="В локальной версии заявку с тестовыми данными можно записать в SQLite. Уведомления и платежи отключены.";
  }
  const minimum=estimate({columns:2,rows:2,doors:[],finish:"moss",assembly:false},prices);
  $("startPrice").textContent="От "+amount(minimum.total_rub)+" за открытый стеллаж";
  refresh(note,false);
}
start().catch(()=>{
  $("notice").textContent="Прайс не загрузился. Обновите страницу.";
  for (const button of document.querySelectorAll("#options button, #reset")) button.disabled=true;
});
