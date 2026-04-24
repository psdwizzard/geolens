import { app } from "../../scripts/app.js";

const cssPath = new URL("./geolens.css", import.meta.url).href;
const link = document.createElement("link");
link.rel = "stylesheet";
link.href = cssPath;
document.head.appendChild(link);

app.registerExtension({
  name: "GeoLens.UI",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== "GeoLensPinOverlayUI") {
      return;
    }

    const originalOnExecuted = nodeType.prototype.onExecuted;
    nodeType.prototype.onExecuted = function onExecuted(message) {
      originalOnExecuted?.apply(this, arguments);
      const item = message?.geolens?.[0];
      if (!item) {
        return;
      }
      renderResult(this, item);
    };
  },
});

function renderResult(node, item) {
  const wrapper = document.createElement("div");
  wrapper.className = "geolens-result";

  const compare = document.createElement("div");
  compare.className = "geolens-compare";

  const original = document.createElement("img");
  original.src = `data:image/png;base64,${item.original_png_b64}`;
  original.alt = "Original satellite tile";

  const upscaled = document.createElement("img");
  upscaled.className = "geolens-upscaled";
  upscaled.src = `data:image/png;base64,${item.upscaled_png_b64}`;
  upscaled.alt = "Upscaled satellite tile";

  const divider = document.createElement("div");
  divider.className = "geolens-divider";

  const pin = document.createElement("div");
  pin.className = "geolens-pin";

  compare.append(original, upscaled, divider, pin);
  wrapper.append(compare, renderPanel(item.meta));

  let ratio = 0.5;
  const update = () => {
    const rect = compare.getBoundingClientRect();
    const x = rect.width * ratio;
    upscaled.style.clipPath = `inset(0 ${Math.max(0, rect.width - x)}px 0 0)`;
    divider.style.left = `${x}px`;

    const final = item.meta.pin_px_final || item.meta.pin_px_original || [0, 0];
    const fw = item.meta.final_width || item.meta.original_width || 1;
    const fh = item.meta.final_height || item.meta.original_height || 1;
    pin.style.left = `${(final[0] / fw) * rect.width}px`;
    pin.style.top = `${(final[1] / fh) * rect.height}px`;
  };

  const drag = (event) => {
    const rect = compare.getBoundingClientRect();
    ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    update();
  };

  compare.addEventListener("pointerdown", (event) => {
    compare.setPointerCapture(event.pointerId);
    drag(event);
  });
  compare.addEventListener("pointermove", (event) => {
    if (event.buttons) {
      drag(event);
    }
  });
  window.addEventListener("resize", update);
  original.addEventListener("load", update, { once: true });
  upscaled.addEventListener("load", update, { once: true });

  node.addDOMWidget("geolens_result", "GeoLens Result", wrapper, {
    serialize: false,
    hideOnZoom: false,
  });
  setTimeout(update, 0);
}

function renderPanel(meta) {
  const panel = document.createElement("aside");
  panel.className = "geolens-panel";
  const title = document.createElement("h3");
  title.textContent = "GeoLens Metadata";
  const dl = document.createElement("dl");
  const rows = [
    ["Provider", meta.provider],
    ["Capture", meta.capture_date],
    ["Cloud", meta.cloud_cover_pct == null ? "n/a" : `${meta.cloud_cover_pct}%`],
    ["Lat/Lon", `${meta.lat}, ${meta.lon}`],
    ["BBox", (meta.bbox || []).map((n) => Number(n).toFixed(6)).join(", ")],
    ["Original", `${meta.original_width}x${meta.original_height}`],
    ["Final", `${meta.final_width}x${meta.final_height}`],
    ["Pin", (meta.pin_px_final || []).join(", ")],
  ];
  for (const [key, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = key;
    const dd = document.createElement("dd");
    dd.textContent = value == null || value === "" ? "n/a" : String(value);
    dl.append(dt, dd);
  }
  panel.append(title, dl);
  return panel;
}
