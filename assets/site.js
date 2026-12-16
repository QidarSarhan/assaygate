"use strict";
const byId = id => document.getElementById(id);
const ar = document.documentElement.lang === "ar";
const t = (en, arabic) => ar ? arabic : en;

if (byId("packet")) {
  const tabs = document.querySelectorAll("[data-row]");
  const change = byId("change");
  const mint = byId("excerpt").textContent;
  const explanation = byId("meaning").textContent;
  let included = true;
  function inspect(row) {
    const gap = row === 6 || (row === 0 && !included);
    for (const tab of tabs) tab.setAttribute("aria-pressed", Number(tab.dataset.row) === row);
    byId("status").textContent = gap ? "UNPROVEN" : "SOURCED";
    byId("pointer").textContent = gap ? "—" : "SYNTHETIC-SOURCE · " + (row === 0 ? "1–1" : "6–6");
    byId("excerpt").textContent = gap ? "MISSING_OBSERVATION" :
      row === 0 ? mint : "SYNTHETIC-CHAIN SYNTHETIC-TOKEN paid_visibility=true";
    byId("meaning").textContent = row === 6 ?
      t("No flow observation was supplied. The missing value cannot be read as zero.", "لم تُقدَّم ملاحظة عن التدفق. لا يعني غياب القيمة أنها صفر.") :
      row === 5 ? t("Line 6 reports paid visibility. It provides no evidence of net flow.", "يشير السطر 6 إلى ظهور مدفوع ولا يقدّم دليلًا على صافي التدفق.") :
      included ? explanation : t("The excerpt remains, but its observation is gone. A line alone cannot fill the row.", "بقي المقتطف بعد حذف الملاحظة. لا يكفي السطر وحده لإثبات البند.");
  }
  for (const tab of tabs) tab.onclick = () => inspect(Number(tab.dataset.row));
  change.onclick = () => {
    included = !included;
    change.textContent = included ? t("Remove mint observation", "احذف ملاحظة الإصدار") :
      t("Restore mint observation", "استعد ملاحظة الإصدار");
    const counts = included ? [6,1,5] : [5,2,4];
    document.querySelectorAll(".totals b").forEach((b,i) => b.textContent = counts[i]);
    inspect(0);
  };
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