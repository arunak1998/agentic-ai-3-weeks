const $$ = (selector) => [...document.querySelectorAll(selector)];

const sections = $$("main .section");
const railNodes = $$(".rail-node");
const menu = document.querySelector(".chapters");
const menuLinks = $$(".chapters a");
const weekTabs = $$(".vt");
const thumb = document.querySelector(".view-thumb");
const progress = document.querySelector(".progress");

function onScroll() {
  const root = document.documentElement;
  progress.style.transform = `scaleX(${root.scrollTop / (root.scrollHeight - innerHeight)})`;

  const line = innerHeight * 0.35;
  const passed = (element) => element.getBoundingClientRect().top <= line;
  const current = sections.filter(passed).length - 1;
  railNodes.forEach((node, i) => {
    node.classList.toggle("done", i < current);
    node.classList.toggle("active", i === current);
  });

  menuLinks.forEach((link, i) => link.classList.toggle("active", i === current));
  const chapter = railNodes[current]?.querySelector(".rail-label").textContent;
  menu.querySelector("summary").textContent = `${chapter || "Chapters"} ▴`;

  const atLinks = sections.length - 1 === current;
  const week = atLinks ? 0 : $$(".week-banner").filter(passed).length;
  weekTabs.forEach((tab, i) => tab.classList.toggle("on", i + 1 === week));
  thumb.style.opacity = week ? 1 : 0;
  if (week) thumb.style.transform = `translateX(${(week - 1) * 100}%)`;
}

menu.addEventListener("click", (event) => {
  if (event.target.closest("a")) menu.open = false;
});

let waiting = false;
addEventListener("scroll", () => {
  if (waiting) return;
  waiting = true;
  requestAnimationFrame(() => {
    waiting = false;
    onScroll();
  });
});
addEventListener("resize", onScroll);
onScroll();

$$(".step").forEach((button) => {
  button.addEventListener("click", () => {
    const box = document.getElementById(button.dataset.file);
    const { first, last } = button.dataset;
    const lines = [...box.querySelectorAll(".line")];
    lines.forEach((line, i) => line.classList.toggle("lit", i + 1 >= first && i + 1 <= last));
    $$(`.step[data-file="${box.id}"]`).forEach((s) => s.classList.toggle("on", s === button));
    const pre = box.querySelector("pre");
    pre.scrollTop = lines[first - 1].offsetTop - 12;
    box.scrollIntoView({ block: "nearest" });
  });
});

$$(".copy").forEach((button) => {
  button.addEventListener("click", async () => {
    const code = button.closest(".code").querySelector("code").textContent;
    try {
      await navigator.clipboard.writeText(code);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Press Ctrl+C";
      getSelection().selectAllChildren(button.closest(".code").querySelector("code"));
    }
    setTimeout(() => (button.textContent = "Copy"), 1500);
  });
});

const KEY = "3-weeks-done";
const boxes = $$(".done-when input");
let saved = [];
try {
  saved = JSON.parse(localStorage.getItem(KEY)) || [];
} catch {}

function showTicks() {
  const done = boxes.filter((box) => box.checked).length;
  document.querySelector(".ticks").textContent = done ? `${done} of ${boxes.length} done` : "";
}
boxes.forEach((box) => {
  box.checked = saved.includes(box.dataset.day);
  box.addEventListener("change", () => {
    showTicks();
    try {
      const days = boxes.filter((b) => b.checked).map((b) => b.dataset.day);
      localStorage.setItem(KEY, JSON.stringify(days));
    } catch {}
  });
});
showTicks();
