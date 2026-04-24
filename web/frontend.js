const form = document.getElementById("geolens-form");
const statusEl = document.getElementById("status");
const bbox = form.elements.bbox_km;
const bboxValue = document.getElementById("bbox-value");
const viewer = document.getElementById("viewer");
const empty = document.getElementById("empty");

const clientId = makeClientId();

bbox.addEventListener("input", () => {
  bboxValue.textContent = `${bbox.value} km`;
});

form.elements.mode.addEventListener("change", syncMode);
syncMode();
loadConfig();

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  try {
    validateForm();
    setBusy(true, "Preparing workflow...");
    viewer.classList.add("hidden");
    empty.classList.remove("hidden");
    const workflow = await getWorkflow();
    applyFormToWorkflow(workflow);
    setBusy(true, "Queued in ComfyUI...");
    const prompt = await queueWorkflow(workflow);
    setBusy(true, `Running SeedVR2 workflow: ${prompt.prompt_id}`);
    const payload = await waitForResult(prompt.prompt_id);
    renderResult(payload);
    setBusy(false, "Complete.");
  } catch (error) {
    console.error(error);
    setBusy(false, `Error: ${error.message || error}`, true);
  }
});

function validateForm() {
  if (form.elements.mode.value === "address" && !form.elements.address.value.trim()) {
    throw new Error("Enter an address or switch to Coordinates mode.");
  }
}

function syncMode() {
  const mode = form.elements.mode.value;
  document.querySelector(".address-field").style.display = mode === "address" ? "grid" : "none";
  document.querySelector(".coords-field").style.display = mode === "coords" ? "grid" : "none";
}

async function loadConfig() {
  try {
    const response = await fetch("/geolens/api/config");
    const config = await response.json();
    if (!config.providers?.mapbox) {
      statusEl.textContent = "Mapbox token not detected. Add MAPBOX_ACCESS_TOKEN to GeoLens/.env for best demo imagery.";
    }
  } catch {
    statusEl.textContent = "Ready.";
  }
}

async function getWorkflow() {
  const response = await fetch("/geolens/api/workflow", { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Could not load workflow template (${response.status})`);
  }
  return response.json();
}

function applyFormToWorkflow(workflow) {
  workflow["10"].inputs.mode = form.elements.mode.value;
  workflow["10"].inputs.address = form.elements.address.value.trim();
  workflow["10"].inputs.latitude = Number(form.elements.latitude.value);
  workflow["10"].inputs.longitude = Number(form.elements.longitude.value);
  workflow["10"].inputs.bbox_km = Number(form.elements.bbox_km.value);
  workflow["12"].inputs.provider = form.elements.provider.value;
  workflow["12"].inputs.tile_size = Number(form.elements.tile_size.value);
}

async function queueWorkflow(workflow) {
  const response = await fetch("/prompt", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: workflow, client_id: clientId }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error?.message || payload.error || `Queue failed (${response.status})`);
  }
  if (payload.node_errors && Object.keys(payload.node_errors).length) {
    throw new Error(`Workflow validation failed: ${JSON.stringify(payload.node_errors)}`);
  }
  return payload;
}

async function waitForResult(promptId) {
  for (let attempt = 0; attempt < 900; attempt += 1) {
    await sleep(2000);
    const response = await fetch(`/history/${promptId}`, { cache: "no-store" });
    if (!response.ok) {
      continue;
    }
    const history = await response.json();
    const geolens = findGeolensPayload(history, promptId);
    if (geolens) {
      return geolens;
    }
    const item = history[promptId] || history;
    if (item.status?.completed) {
      throw new Error("Workflow completed without a GeoLens result. Check the Comfy console for the failed node.");
    }
    if (attempt % 5 === 0) {
      setBusy(true, `Running SeedVR2 workflow... ${Math.round((attempt * 2) / 60)} min`);
    }
  }
  throw new Error("Timed out waiting for GeoLens result.");
}

function findGeolensPayload(history, promptId) {
  const item = history[promptId] || history;
  const outputs = item.outputs || {};
  for (const output of Object.values(outputs)) {
    if (output.geolens?.[0]) {
      return output.geolens[0];
    }
  }
  return null;
}

function renderResult(payload) {
  empty.classList.add("hidden");
  viewer.classList.remove("hidden");
  viewer.innerHTML = "";

  const wrap = document.createElement("div");
  wrap.className = "comparison";
  const stage = document.createElement("div");
  stage.className = "compare-stage";
  const viewport = document.createElement("div");
  viewport.className = "viewport";

  const original = document.createElement("img");
  original.src = `data:image/png;base64,${payload.original_png_b64}`;
  original.alt = "Original satellite image";

  const upscaled = document.createElement("img");
  upscaled.className = "upscaled";
  upscaled.src = `data:image/png;base64,${payload.upscaled_png_b64}`;
  upscaled.alt = "SeedVR2 upscaled satellite image";

  const divider = document.createElement("div");
  divider.className = "divider";
  const pin = document.createElement("div");
  pin.className = "pin";
  const zoomHint = document.createElement("div");
  zoomHint.className = "zoom-hint";
  zoomHint.textContent = "Scroll to zoom, drag to compare";
  viewport.append(original, upscaled, pin);
  stage.append(viewport, divider, zoomHint);
  wrap.append(stage, renderMeta(payload));
  viewer.append(wrap);

  let ratio = 0.5;
  const camera = { scale: 1, x: 0, y: 0 };
  const drag = { active: false, lastX: 0, lastY: 0, mode: "pan" };
  const update = () => {
    const rect = stage.getBoundingClientRect();
    const split = rect.width * ratio;
    upscaled.style.clipPath = `inset(0 ${Math.max(0, rect.width - split)}px 0 0)`;
    divider.style.left = `${split - 18}px`;
    const pinPx = payload.meta.pin_px_final || [0, 0];
    const width = payload.meta.final_width || 1;
    const height = payload.meta.final_height || 1;
    pin.style.left = `${(pinPx[0] / width) * rect.width}px`;
    pin.style.top = `${(pinPx[1] / height) * rect.height}px`;
    viewport.style.transform = `translate(${camera.x}px, ${camera.y}px) scale(${camera.scale})`;
  };

  stage.addEventListener("pointerdown", (event) => {
    stage.setPointerCapture(event.pointerId);
    drag.active = true;
    drag.lastX = event.clientX;
    drag.lastY = event.clientY;
    const dividerRect = divider.getBoundingClientRect();
    drag.mode =
      event.clientX >= dividerRect.left && event.clientX <= dividerRect.right ? "divider" : "pan";
    if (drag.mode === "divider") {
      ratio = pointerRatio(event, stage);
    }
    update();
  });
  stage.addEventListener("pointermove", (event) => {
    if (!drag.active || !event.buttons) {
      return;
    }
    if (drag.mode === "divider") {
      ratio = pointerRatio(event, stage);
    } else {
      camera.x += event.clientX - drag.lastX;
      camera.y += event.clientY - drag.lastY;
      clampCamera(camera, stage);
      drag.lastX = event.clientX;
      drag.lastY = event.clientY;
    }
    update();
  });
  stage.addEventListener("pointerup", () => {
    drag.active = false;
  });
  stage.addEventListener("pointercancel", () => {
    drag.active = false;
  });
  stage.addEventListener(
    "wheel",
    (event) => {
      event.preventDefault();
      const rect = stage.getBoundingClientRect();
      const oldScale = camera.scale;
      const nextScale = Math.min(6, Math.max(1, oldScale * (event.deltaY < 0 ? 1.14 : 0.88)));
      const px = event.clientX - rect.left;
      const py = event.clientY - rect.top;
      camera.x = px - ((px - camera.x) / oldScale) * nextScale;
      camera.y = py - ((py - camera.y) / oldScale) * nextScale;
      camera.scale = nextScale;
      clampCamera(camera, stage);
      update();
    },
    { passive: false },
  );
  window.addEventListener("resize", update);
  original.addEventListener("load", update, { once: true });
  upscaled.addEventListener("load", update, { once: true });
  setTimeout(update, 0);
}

function renderMeta(payload) {
  const meta = payload.meta;
  const aside = document.createElement("aside");
  aside.className = "meta";
  const title = document.createElement("h2");
  title.textContent = "Result";
  const downloads = document.createElement("div");
  downloads.className = "downloads";
  downloads.append(
    downloadLink("Original PNG", payload.original_png_b64, "geolens-original.png"),
    downloadLink("Upscaled PNG", payload.upscaled_png_b64, "geolens-upscaled.png"),
    metadataButton(meta),
  );
  const dl = document.createElement("dl");
  const rows = [
    ["Provider", meta.provider],
    ["Capture", meta.capture_date],
    ["Lat/Lon", `${meta.lat}, ${meta.lon}`],
    ["BBox", (meta.bbox || []).map((v) => Number(v).toFixed(6)).join(", ")],
    ["Original", `${meta.original_width}x${meta.original_height}`],
    ["Upscaled", `${meta.final_width}x${meta.final_height}`],
    ["Pin", (meta.pin_px_final || []).join(", ")],
  ];
  for (const [label, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = value || "n/a";
    dl.append(dt, dd);
  }
  aside.append(title, downloads, dl);
  return aside;
}

function downloadLink(label, b64, filename) {
  const link = document.createElement("a");
  link.href = `data:image/png;base64,${b64}`;
  link.download = filename;
  link.textContent = label;
  return link;
}

function metadataButton(meta) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Metadata JSON";
  button.addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(meta, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "geolens-metadata.json";
    link.click();
    URL.revokeObjectURL(url);
  });
  return button;
}

function pointerRatio(event, element) {
  const rect = element.getBoundingClientRect();
  return Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
}

function clampCamera(camera, stage) {
  const rect = stage.getBoundingClientRect();
  if (camera.scale <= 1) {
    camera.scale = 1;
    camera.x = 0;
    camera.y = 0;
    return;
  }
  const min = rect.width * (1 - camera.scale);
  camera.x = Math.min(0, Math.max(min, camera.x));
  camera.y = Math.min(0, Math.max(min, camera.y));
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function setBusy(isBusy, message, isError = false) {
  form.querySelector("button").disabled = isBusy;
  statusEl.textContent = message;
  statusEl.classList.toggle("error", isError);
}

function makeClientId() {
  if (globalThis.crypto?.randomUUID) {
    return crypto.randomUUID();
  }
  const random = Math.random().toString(16).slice(2);
  return `geolens-${Date.now().toString(16)}-${random}`;
}
