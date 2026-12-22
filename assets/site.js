"use strict";
const byId = id => document.getElementById(id);
const ar = document.documentElement.lang === "ar";
const t = (en, arabic) => ar ? arabic : en;

if (byId("packet")) {
  const board = document.querySelector(".board");
  const paths = byId("paths");
  const rows = Array.from(document.querySelectorAll(".claim"));
  const lines = Array.from(document.querySelectorAll(".line"));
  const detail = byId("detail");
  const change = byId("change");
  const mobile = matchMedia("(max-width: 800px)");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const prefix = document.querySelector(".prefix").textContent;
  let current = rows[0], included = true;
  const citation = row => row === rows[0] && !included ? 0 : Number(row.dataset.source);
  function draw(animate) {
    paths.replaceChildren();
    if (mobile.matches) return;
    const box = board.getBoundingClientRect();
    function shape(tag,attrs) {
      const el = document.createElementNS(paths.namespaceURI,tag);
      for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
      paths.appendChild(el);
      return el;
    }
    const order = rows.filter(row => row !== current).concat(current);
    for (const row of order) {
      const n = citation(row), active = row === current;
      const a = row.getBoundingClientRect(), b = lines[(n || 1) - 1].getBoundingClientRect();
      const x = (ar ? a.left : a.right) - box.left, y = a.top + a.height/2 - box.top;
      const dx = (ar ? b.right : b.left) - box.left - x;
      const end = x + dx * (n ? 1 : .39);
      const ey = n ? b.top + b.height/2 - box.top : y;
      const d = 'M'+x+' '+y+' C'+(x+dx*.5)+' '+y+' '+(end-dx*.5)+' '+ey+' '+end+' '+ey;
      const color = !n ? "#d87928" : active ? "#6a3df2" : "#bdb2dd";
      if (active && n) shape('path',{d,stroke:color,'stroke-width':10,opacity:.09});
      const wire = shape('path',{d,stroke:color,'stroke-width':active ? 3 : 1.6,'stroke-dasharray':n?'none':'5 6'});
      if (active && animate && !motion.matches && n) {
        const len = wire.getTotalLength();
        wire.animate([{strokeDasharray:len,strokeDashoffset:len},{strokeDasharray:len,strokeDashoffset:0}],{duration:470,easing:'ease-in-out'});
      }
      for (const [cx,cy] of [[x,y],[end,ey]]) {
        if (active) shape('circle',{cx,cy,r:11,fill:color,opacity:.14});
        shape('circle',{cx,cy,r:active?5.7:n?3.1:4.4,stroke:color,'stroke-width':active?2.7:1.6,fill:active&&n?color:'#fff'});
        if (active && n) shape('circle',{cx,cy,r:2.2,fill:'#fff'});
      }
      if (!n) shape('path',{d:'M'+(end-3)+' '+(ey-3)+'l6 6m0 -6l-6 6',stroke:color,'stroke-width':1.8});
    }
  }
  function place() {
    if (mobile.matches) current.after(detail);
    else document.querySelector('.source-pane').append(detail);
  }
  function inspect(row,animate=true) {
    current = row;
    const n = citation(row);
    for (const item of rows) item.setAttribute("aria-pressed",String(item===row));
    lines.forEach((line,i)=>line.classList.toggle("lit",i===n-1));
    detail.classList.toggle("gap",!n);
    byId("status").textContent = n ? "SOURCED" : "UNPROVEN";
    byId("pointer").textContent = n ? "SYNTHETIC-SOURCE · "+n+"–"+n : t("No citation","بلا إحالة");
    byId("excerpt").textContent = n ? prefix+" "+lines[n-1].querySelector("code").textContent : "MISSING_OBSERVATION";
    byId("meaning").textContent = !included && row===rows[0] ?
      t("The source line remains. Without an observation, there is no value to check.","ما زال السطر في المصدر. بعد حذف الملاحظة لم تعد هناك قيمة لمقارنتها به.") : row.dataset.note;
    place();
    draw(animate);
    if (animate && !motion.matches && (mobile.matches || !n)) {
      detail.animate([{backgroundColor:n?"#e1d7ff":"#ffe8c6"},{backgroundColor:getComputedStyle(detail).backgroundColor}],{duration:420});
    }
  }
  rows.forEach((row,i)=>{
    row.addEventListener("click",()=>inspect(row));
    row.addEventListener("keydown",event=>{
      const index = {ArrowUp:(i+6)%7,ArrowDown:(i+1)%7,Home:0,End:6}[event.key];
      if (index===undefined) return;
      event.preventDefault();
      inspect(rows[index]);
      rows[index].focus();
    });
  });
  const icon = rows[0].querySelector(".state").cloneNode(true);
  change.addEventListener("click",()=>{
    included=!included;
    rows[0].classList.toggle("gap",!included);
    rows[0].querySelector(".state").replaceWith((included?icon:rows[5].querySelector(".state")).cloneNode(true));
    change.querySelector("span").textContent = included?t("Remove mint observation","احذف ملاحظة الإصدار"):t("Restore mint observation","أعِد ملاحظة الإصدار");
    const counts = included?[6,1,5]:[5,2,4];
    document.querySelectorAll(".totals b").forEach((b,i)=>b.textContent=counts[i]);
    inspect(rows[0]);
    if (mobile.matches) rows[0].focus();
  });
  mobile.addEventListener("change",()=>{place();draw(false)});
  motion.addEventListener("change",()=>draw(false));
  new ResizeObserver(()=>draw(false)).observe(board);
  inspect(current,false);
  document.fonts.ready.then(()=>draw(true));
}

for (const button of document.querySelectorAll(".copy")) {
  button.addEventListener("click",async()=>{
    const text = button.closest(".cmd").querySelector("code");
    const label = button.querySelector("span");
    try {
      await navigator.clipboard.writeText(text.textContent);
      label.textContent=t("Copied","تم النسخ");
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(text);
      label.textContent=t("Press Ctrl+C","اضغط Ctrl+C");
    }
    setTimeout(()=>label.textContent=t("Copy","نسخ"),2200);
  });
}

if (byId("game")) {
  const rounds = [
    [5, "Paid visibility was reported.", "وردت إشارة إلى ظهور مدفوع."],
    [1, "Freeze authority was reported as false.", "تفيد الملاحظة بعدم وجود صلاحية للتجميد."],
    [6, "Find the reported 24-hour net flow.", "ابحث عن صافي التدفق المسجّل خلال 24 ساعة."],
    [2, "The top ten holders account for 4720 basis points.", "تبلغ حصة أكبر عشرة حائزين 4720 نقطة أساس."],
    [0, "Mint authority was reported as true.", "تفيد الملاحظة بوجود صلاحية لإصدار الرموز."],
    [4, "Two prior failed launches were reported.", "ورد أن محاولتَي إطلاق سابقتين قد فشلتا."],
    [3, "Liquidity was reported as restricted.", "ورد أن السيولة مقيّدة."]
  ];
  const choices = byId("choices"), feedback = byId("feedback"), next = byId("next");
  const question = byId("question");
  let current = 0;
  function present(focus) {
    next.hidden = true;
    choices.hidden = false;
    feedback.textContent = "";
    byId("round").textContent = t("Observation ", "الملاحظة ") + (current+1) + " / " + rounds.length;
    question.textContent = rounds[current][ar ? 2 : 1];
    for (const item of choices.children) {
      item.disabled = false;
      item.classList.remove("match");
    }
    if (focus) question.focus();
  }
  for (const item of choices.children) item.onclick = () => {
    const line = Number(item.dataset.line);
    if (line !== rounds[current][0]) {
      feedback.textContent = line === 6 ? t("There is a matching line. Check the field names again.", "يوجد سطر مطابق. راجع أسماء الحقول مرة أخرى.") :
        t("That line describes a different field. Try another line or leave a gap.", "يتناول هذا السطر حقلًا آخر. جرّب سطرًا آخر أو اترك البند دون إثبات.");
      return;
    }
    item.classList.add("match");
    feedback.textContent = line === 6 ? t("Correct. No supplied line reports flow.", "صحيح. لا يذكر أي سطر قيمة التدفق.") :
      t("The field and value match line ", "يتطابق الحقل والقيمة مع السطر ") + (line+1) + ".";
    for (const button of choices.children) button.disabled = true;
    if (current === rounds.length-1) {
      feedback.textContent += t(" Review complete. The flow gap remains open.", " انتهت المراجعة. ما زال بند التدفق غير مُثبت.");
      byId("reset").focus();
    } else {
      next.hidden = false;
      next.focus();
    }
  };
  next.onclick = () => { current++; present(true); };
  byId("reset").onclick = () => { current = 0; present(true); };
  present(false);
}