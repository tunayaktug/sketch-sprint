const DEFAULT_FRAME = {width: 960, height: 600};
const PEN_WIDTH = 5;
const ERASER_RADIUS = 18;

const distance = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
const samePoint = (a, b) => distance(a, b) < 1e-6;

export function eraseAt(lines, center, radius) {
  const remaining = [];
  for (const line of lines) {
    if (line.length === 1) {
      if (distance(line[0], center) >= radius) remaining.push(line);
      continue;
    }
    let part = null;
    for (let i = 1; i < line.length; i++) {
      const start = line[i - 1];
      const end = line[i];
      const dx = end[0] - start[0];
      const dy = end[1] - start[1];
      const x = start[0] - center[0];
      const y = start[1] - center[1];
      const a = dx * dx + dy * dy;
      const b = x * dx + y * dy;
      const c = x * x + y * y - radius * radius;
      const discriminant = b * b - a * c;
      const splits = [0, 1];
      if (a > 0 && discriminant > 0) {
        const root = Math.sqrt(discriminant);
        splits.splice(1, 0, ...[(-b - root) / a, (-b + root) / a].filter(t => t > 0 && t < 1));
      }
      for (let j = 1; j < splits.length; j++) {
        const low = splits[j - 1];
        const high = splits[j];
        if (distance(lerp(start, end, (low + high) / 2), center) < radius) {
          part = null;
          continue;
        }
        const first = lerp(start, end, low);
        const last = lerp(start, end, high);
        if (part && samePoint(part.at(-1), first)) {
          if (!samePoint(part.at(-1), last)) part.push(last);
        } else {
          part = samePoint(first, last) ? [first] : [first, last];
          remaining.push(part);
        }
      }
    }
  }
  return remaining;
}

export function prefixLines(lines, fraction) {
  if (fraction === 1) return lines;
  let length = 0;
  for (const line of lines) {
    for (let i = 1; i < line.length; i++) length += distance(line[i - 1], line[i]);
  }
  let remaining = length * fraction;
  const output = [];
  for (const line of lines) {
    const prefix = [line[0]];
    output.push(prefix);
    for (let i = 1; i < line.length; i++) {
      const segment = distance(line[i - 1], line[i]);
      if (segment && remaining > 0 && remaining <= segment) {
        prefix.push(lerp(line[i - 1], line[i], remaining / segment));
        return output;
      }
      remaining -= segment;
      prefix.push(line[i]);
    }
  }
  return output;
}

function fit(width, height, frame) {
  const scale = Math.min(width / frame.width, height / frame.height);
  return {scale, left: (width - frame.width * scale) / 2, top: (height - frame.height * scale) / 2};
}

export function paint(canvas, lines, frame = DEFAULT_FRAME) {
  const context = canvas.getContext("2d");
  const {scale, left, top} = fit(canvas.width, canvas.height, frame);
  context.resetTransform();
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.setTransform(scale, 0, 0, scale, left, top);
  context.strokeStyle = context.fillStyle = "#26352b";
  context.lineWidth = PEN_WIDTH;
  context.lineCap = context.lineJoin = "round";
  for (const line of lines) {
    const [x, y] = line[0];
    context.beginPath();
    if (line.length === 1) {
      context.arc(x, y, PEN_WIDTH / 2, 0, Math.PI * 2);
      context.fill();
    } else {
      context.moveTo(x, y);
      for (const point of line.slice(1)) context.lineTo(...point);
      context.stroke();
    }
  }
}

export function setupBoard(canvas, onChange) {
  let lines = [];
  let tool = "pen";
  let enabled = false;
  let gesture = null;
  let frame = DEFAULT_FRAME;

  function resize() {
    const {width, height} = canvas.getBoundingClientRect();
    if (!width || !height) return;
    if (!lines.length && !gesture) {
      const scale = Math.max(width, height) / 960;
      frame = {width: width / scale, height: height / scale};
    }
    const density = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * density);
    canvas.height = Math.round(height * density);
    paint(canvas, lines, frame);
  }

  new ResizeObserver(resize).observe(canvas);

  function location(event) {
    const box = canvas.getBoundingClientRect();
    const {scale, left, top} = fit(box.width, box.height, frame);
    return [
      Math.max(0, Math.min(frame.width, (event.clientX - box.left - left) / scale)),
      Math.max(0, Math.min(frame.height, (event.clientY - box.top - top) / scale)),
    ];
  }

  function update() {
    paint(canvas, lines, frame);
    onChange(lines);
  }

  function extend(point, ending = false) {
    const step = distance(gesture.last, point);
    if (step < (ending ? 0.1 : 2.5)) return false;
    if (gesture.erasing) {
      const stops = Math.ceil(step / (ERASER_RADIUS / 2));
      for (let i = 1; i <= stops; i++) {
        lines = eraseAt(lines, lerp(gesture.last, point, i / stops), ERASER_RADIUS + PEN_WIDTH / 2);
      }
    } else if (gesture.stroke.length < 2300) {
      gesture.stroke.push(point);
    }
    gesture.last = point;
    return true;
  }

  function stopGesture() {
    if (gesture && canvas.hasPointerCapture(gesture.id)) canvas.releasePointerCapture(gesture.id);
    gesture = null;
  }

  canvas.addEventListener("pointerdown", event => {
    if (!enabled || gesture || ![0, 5].includes(event.button)) return;
    const point = location(event);
    const erasing = tool === "eraser" || event.button === 5;
    gesture = {id: event.pointerId, erasing, last: point, stroke: [point]};
    if (erasing) {
      lines = eraseAt(lines, point, ERASER_RADIUS + PEN_WIDTH / 2);
    } else {
      lines.push(gesture.stroke);
    }
    canvas.setPointerCapture(event.pointerId);
    update();
  });

  canvas.addEventListener("pointermove", event => {
    if (!enabled || gesture?.id !== event.pointerId) return;
    const samples = event.getCoalescedEvents?.() || [];
    let changed = false;
    for (const sample of samples.length ? samples : [event]) {
      if (extend(location(sample))) changed = true;
    }
    if (changed) update();
  });

  canvas.addEventListener("pointerup", event => {
    if (gesture?.id !== event.pointerId) return;
    if (extend(location(event), true)) update();
    stopGesture();
  });
  for (const type of ["pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(type, event => {
      if (gesture?.id === event.pointerId) stopGesture();
    });
  }

  return {
    get lines() { return lines; },
    get frame() { return frame; },
    enable(value) {
      enabled = value;
      if (value) resize();
      else stopGesture();
    },
    setTool(value) {
      tool = value;
      canvas.classList.toggle("eraser", value === "eraser");
    },
    clear() {
      stopGesture();
      lines = [];
      resize();
      update();
    },
  };
}
