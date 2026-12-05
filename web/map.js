const SVG = "http://www.w3.org/2000/svg";
const RAD = Math.PI / 180;
const labels = {
  YT: [-137, 64], NT: [-118, 65], NU: [-89, 68], BC: [-125, 54], AB: [-115, 54],
  SK: [-106, 54], MB: [-98, 55], ON: [-84, 51], QC: [-72, 54],
  NL: [-57, 52], NB: [-67.2, 47], NS: [-63, 44.7], PE: [-61.4, 46.8],
};

// Lambert azimuthal equal-area projection centered on Canada.
function project([longitude, latitude]) {
  const phi = latitude * RAD;
  const lambda = (longitude + 95) * RAD;
  const center = 60 * RAD;
  const scale = Math.sqrt(2 / (1 + Math.sin(center) * Math.sin(phi) + Math.cos(center) * Math.cos(phi) * Math.cos(lambda)));
  return [
    scale * Math.cos(phi) * Math.sin(lambda) * 700,
    -scale * (Math.cos(center) * Math.sin(phi) - Math.sin(center) * Math.cos(phi) * Math.cos(lambda)) * 700,
  ];
}

function rings(geometry) {
  return geometry.type === "Polygon" ? geometry.coordinates : geometry.coordinates.flat();
}

function pathData(geometry) {
  return rings(geometry).map(ring => "M" + ring.map(point => project(point).map(n => n.toFixed(1)).join(",")).join("L") + "Z").join("");
}

function svgElement(name, properties) {
  const el = document.createElementNS(SVG, name);
  for (const [key, val] of Object.entries(properties)) el.setAttribute(key, val);
  return el;
}

function mapBounds(features) {
  const points = features.flatMap(feature => rings(feature.geometry).flat().map(project));
  const xs = points.map(point => point[0]);
  const ys = points.map(point => point[1]);
  return [Math.min(...xs) - 14, Math.min(...ys) - 12, Math.max(...xs) - Math.min(...xs) + 28, Math.max(...ys) - Math.min(...ys) + 24];
}

function centeredBox([x, y], width, ratio) {
  const height = width / ratio;
  return [x - width / 2, y - height / 2, width, height];
}

function center([x, y, width, height]) {
  return [x + width / 2, y + height / 2];
}

function activate(element, action) {
  element.addEventListener("click", action);
  element.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      action();
    }
  });
}

export async function loadMap(svg, onChoose, onPoint, controls) {
  const read = async name => {
    const response = await fetch(new URL(name, import.meta.url));
    if (!response.ok) throw new Error(name + " is unavailable");
    return response.json();
  };
  const [provinceData, contextData] = await Promise.all([
    read("map-provinces.json"), read("map-outline.json").catch(() => ({ features: [] })),
  ]);
  const provinces = provinceData.features;
  const paths = new Map();
  const canada = mapBounds(provinces);
  const ratio = canada[2] / canada[3];
  const minWidth = 5;
  const pinLayer = svgElement("g", { class: "map-pins" });
  const labelLayer = svgElement("g", { "aria-hidden": true });
  let view = canada;
  let region = "";
  let active = "";
  let pins = [];

  function setView(box) {
    view = box;
    const [x, y, width, height] = view;
    svg.setAttribute("viewBox", view.join(" "));
    controls.in.disabled = width <= minWidth + .01;
    controls.out.disabled = width >= canada[2] - .01;
    labelLayer.toggleAttribute("hidden", width < canada[2] / 3);
    for (const pin of pins) {
      const [px, py] = pin.position;
      pin.group.toggleAttribute("hidden", px < x || px > x + width || py < y || py > y + height);
      pin.dot.setAttribute("r", width * .010);
      pin.hit.setAttribute("r", width * .036);
    }
  }

  function resetView() {
    const bounds = paths.get(region)?.bounds;
    if (!bounds) return setView(canada);
    return setView(centeredBox(center(bounds), Math.min(canada[2], Math.max(bounds[2], bounds[3] * ratio)), ratio));
  }

  function zoom(factor) {
    const width = Math.max(minWidth, Math.min(canada[2], view[2] * factor));
    setView(width === canada[2] ? canada : centeredBox(center(view), width, ratio));
  }

  controls.in.addEventListener("click", () => zoom(.57));
  controls.out.addEventListener("click", () => zoom(1 / .57));
  controls.reset.addEventListener("click", resetView);
  controls.group.hidden = false;
  let pan;
  svg.addEventListener("pointerdown", event => {
    const scale = svg.getScreenCTM()?.a;
    if (!event.isPrimary || event.button !== 0 || !(scale > 0)) return;
    pan = { id: event.pointerId, x: event.clientX, y: event.clientY, view, scale };
  });
  svg.addEventListener("pointermove", event => {
    if (!pan || pan.id !== event.pointerId) return;
    const dx = event.clientX - pan.x;
    const dy = event.clientY - pan.y;
    if (!svg.hasPointerCapture(pan.id)) {
      if (Math.hypot(dx, dy) < 6) return;
      svg.setPointerCapture(pan.id);
    }
    const [x, y, width, height] = pan.view;
    setView([x - dx / pan.scale, y - dy / pan.scale, width, height]);
  });
  for (const type of ["pointerup", "pointercancel", "pointerleave"]) {
    svg.addEventListener(type, event => {
      if (pan?.id === event.pointerId && (type !== "pointerleave" || !svg.hasPointerCapture(pan.id))) pan = null;
    });
  }
  svg.addEventListener("keydown", event => {
    const moves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (event.target !== svg || !Object.hasOwn(moves, event.key)) return;
    event.preventDefault();
    const [dx, dy] = moves[event.key];
    setView([view[0] + dx * view[2] / 5, view[1] + dy * view[3] / 5, view[2], view[3]]);
  });

  for (const feature of contextData.features) {
    svg.append(svgElement("path", { d: pathData(feature.geometry), class: "context-path", "aria-hidden": true }));
  }
  for (const feature of provinces) {
    const { name, code } = feature.properties;
    const path = svgElement("path", { d: pathData(feature.geometry), class: "province", tabindex: 0,
      role: "button", "aria-label": name, "aria-pressed": false, "fill-rule": "evenodd", "vector-effect": "non-scaling-stroke" });
    const title = svgElement("title", {});
    title.textContent = name;
    path.append(title);
    svg.append(path);
    activate(path, () => onChoose(code));
    paths.set(code, { path, title, name, bounds: mapBounds([feature]) });
  }
  for (const [code, position] of Object.entries(labels)) {
    const [x, y] = project(position);
    const label = svgElement("text", { x, y, class: "region-label", "aria-hidden": true });
    label.textContent = code;
    labelLayer.append(label);
  }
  svg.append(labelLayer, pinLayer);
  setView(canada);
  return {
    focus(point) {
      active = point.id;
      for (const pin of pins) pin.group.classList.toggle("selected", pin.id === active);
      setView(centeredBox(project(point.point), Math.min(view[2], 15), ratio));
    },
    update(counts, selected, points, selectedPoint) {
      active = selectedPoint;
      const max = Math.max(1, ...Object.values(counts));
      for (const [code, { path, title, name }] of paths) {
        const count = counts[code] || 0;
        const lightness = Math.round(31 + Math.sqrt(count / max) * 36);
        const text = `${name}: ${count.toLocaleString("en-CA")} matching ${count === 1 ? "place" : "places"}`;
        path.style.setProperty("--region-fill", `hsl(100 25% ${lightness}%)`);
        path.classList.toggle("selected", selected === code);
        path.classList.toggle("dim", Boolean(selected && selected !== code) || count === 0);
        path.setAttribute("aria-pressed", String(selected === code));
        path.setAttribute("aria-label", text);
        title.textContent = text;
      }
      pins = points.map(row => {
        const position = project(row.point);
        const [cx, cy] = position;
        const group = svgElement("g", { class: "site-pin", role: "button", tabindex: 0, "aria-label": `Locate ${row.name}` });
        group.classList.toggle("selected", row.id === active);
        const title = svgElement("title", {});
        title.textContent = row.name;
        const hit = svgElement("circle", { cx, cy, class: "site-hit", "aria-hidden": true });
        const dot = svgElement("circle", { cx, cy, class: "site-dot", "aria-hidden": true });
        group.append(title, hit, dot);
        activate(group, () => onPoint(row));
        return { id: row.id, group, dot, hit, position };
      });
      pinLayer.replaceChildren(...pins.map(pin => pin.group));
      if (selected !== region) {
        region = selected;
        resetView();
      } else {
        setView(view);
      }
    },
  };
}
