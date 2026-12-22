import {paint} from "./board.js";

const element = id => document.getElementById(id);
const FRAME = {width: 256, height: 256};

function drawExample(canvas, lines) {
  const points = lines.flat();
  const xs = points.map(point => point[0]);
  const ys = points.map(point => point[1]);
  const left = Math.min(...xs);
  const top = Math.min(...ys);
  const width = Math.max(...xs) - left;
  const height = Math.max(...ys) - top;
  const scale = 202 / Math.max(width, height, 1);
  const centered = lines.map(line => line.map(([x, y]) => [
    128 + (x - left - width / 2) * scale,
    128 + (y - top - height / 2) * scale,
  ]));
  paint(canvas, centered, FRAME);
}

function searchKey(value) {
  return value.toLocaleLowerCase("tr-TR").normalize("NFD")
    .replace(/\p{Mark}/gu, "").replaceAll("ı", "i").replace(/[-\s]+/g, " ").trim();
}

export function setupGallery() {
  const grid = element("gallery-grid");
  const search = element("gallery-search");
  const random = element("gallery-random");
  const count = element("gallery-count");
  const dialog = element("example-dialog");
  const bigCanvas = element("example-large");
  const previous = element("example-prev");
  const next = element("example-next");
  let cards = [];
  let pending;
  let current;

  function filter() {
    const query = searchKey(search.value);
    let visibleWords = 0;
    let visibleDrawings = 0;
    for (const {card, label, drawings} of cards) {
      card.hidden = !label.includes(query);
      if (!card.hidden) {
        visibleWords++;
        visibleDrawings += drawings.length;
      }
    }
    count.textContent = visibleWords ? `${visibleWords} kelime · ${visibleDrawings} çizim` :
      "Aramana uyan kelime bulunamadı.";
    random.disabled = !visibleDrawings;
  }

  function displayDrawing() {
    const {category, drawings, index} = current;
    element("example-title").textContent = category.name;
    element("example-translation").textContent = category.label_tr;
    element("example-position").textContent = `${index + 1} / ${drawings.length}`;
    bigCanvas.setAttribute("aria-label", `${category.label_tr}, örnek çizim ${index + 1}`);
    previous.disabled = index === 0;
    next.disabled = index === drawings.length - 1;
    drawExample(bigCanvas, drawings[index]);
  }

  function move(offset) {
    if (!current) return;
    const index = current.index + offset;
    if (index >= 0 && index < current.drawings.length) {
      current.index = index;
      displayDrawing();
      if (offset < 0 && previous.disabled) next.focus();
      if (offset > 0 && next.disabled) previous.focus();
    }
  }

  function openDrawing(example) {
    current = example;
    displayDrawing();
    dialog.showModal();
  }

  function categoryCard(category, drawings, playable) {
    const card = document.createElement("article");
    card.className = "gallery-card";
    const title = document.createElement("h2");
    title.lang = "en";
    title.textContent = category.name;
    const translation = document.createElement("p");
    translation.className = "gallery-translation";
    translation.textContent = category.label_tr;
    if (!playable) {
      const tag = document.createElement("span");
      tag.className = "gallery-tag";
      tag.textContent = "Galeride";
      translation.append(tag);
    }
    const samples = document.createElement("div");
    samples.className = "example-strip";

    for (const [index, drawing] of drawings.entries()) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "example-thumb";
      button.setAttribute("aria-label", `${category.label_tr}, ${index + 1}. örneği büyüt`);
      const canvas = document.createElement("canvas");
      canvas.width = 240;
      canvas.height = 204;
      canvas.setAttribute("aria-hidden", "true");
      drawExample(canvas, drawing);
      button.append(canvas);
      button.addEventListener("click", () => openDrawing({category, drawings, index}));
      samples.append(button);
    }
    card.append(title, translation, samples);
    return {card, label: searchKey(`${category.name} ${category.label_tr}`), category, drawings};
  }

  search.addEventListener("input", filter);
  random.addEventListener("click", () => {
    const examples = cards.filter(({card}) => !card.hidden).flatMap(({category, drawings}) =>
      drawings.map((_, index) => ({category, drawings, index})));
    const otherExamples = examples.filter(({category, index}) =>
      category !== current?.category || index !== current?.index);
    const choices = otherExamples.length ? otherExamples : examples;
    if (choices.length) openDrawing(choices[Math.floor(Math.random() * choices.length)]);
  });
  element("example-close").addEventListener("click", () => dialog.close());
  previous.addEventListener("click", () => move(-1));
  next.addEventListener("click", () => move(1));
  dialog.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") move(-1);
    if (event.key === "ArrowRight") move(1);
  });

  return {
    load(categories, playable) {
      if (cards.length || pending) return pending;
      count.textContent = "Çizimler yükleniyor…";
      pending = (async () => {
        try {
          const response = await fetch("/category-examples.json");
          if (!response.ok) throw new Error("Drawing examples unavailable");
          const examples = await response.json();
          cards = categories.map(category => categoryCard(category, examples[category.slug] ?? [], playable.has(category.slug)));
          grid.replaceChildren(...cards.map(item => item.card));
          search.disabled = false;
          filter();
        } catch {
          count.textContent = "Çizim örnekleri yüklenemedi. Sayfayı yenileyip tekrar dene.";
        } finally {
          pending = undefined;
        }
      })();
      return pending;
    },
  };
}
