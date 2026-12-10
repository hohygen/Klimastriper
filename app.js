(() => {
  const data = window.CLIMATE_DATA;
  const region = document.getElementById("region");
  const period = document.getElementById("period");
  const detail = document.getElementById("detail");
  const baseline = document.getElementById("baseline");
  const detailControl = document.getElementById("detail-control");
  const status = document.getElementById("status");
  const visual = document.getElementById("visual");

  if (!data || !Array.isArray(data.regions) || data.regions.length === 0) {
    status.hidden = false;
    status.textContent = "Ingen bilder er generert ennå. Følg instruksjonene i README for å hente data fra Frost.";
    return;
  }
  for (const item of data.regions) region.add(new Option(item.name, item.id));
  const updated = new Date(data.updated);
  document.getElementById("updated").textContent = `Kilde: Meteorologisk institutt · Oppdatert ${updated.toLocaleDateString("nb-NO")}`;

  function render() {
    const selected = data.regions.find(item => item.id === region.value);
    const options = selected.images[baseline.value][period.value];
    const previous = detail.value;
    detail.replaceChildren();
    for (const option of options) detail.add(new Option(option.label, option.id));
    if (options.some(option => option.id === previous)) detail.value = previous;
    detailControl.hidden = period.value === "year";
    const image = options.find(option => option.id === detail.value);
    const title = `${selected.name} · ${image.label}`;
    document.getElementById("chart-title").textContent = title;
    const stripes = document.getElementById("stripes");
    const normal = baseline.value.replace("-", "–");
    const limit = data.limits[period.value].toLocaleString("nb-NO");
    document.getElementById("baseline-label").textContent = normal;
    document.getElementById("limit-low").textContent = `−${limit} °C`;
    document.getElementById("limit-high").textContent = `+${limit} °C`;
    stripes.alt = `Klimastriper for ${title}, ${image.first}–${image.last}. Temperaturavvik fra normalen ${normal}.`;
    stripes.src = image.src;
    document.getElementById("first-year").textContent = image.first;
    document.getElementById("last-year").textContent = image.last;
    document.getElementById("missing").textContent = image.missing ? `${image.missing} år mangler data og vises i grått.` : "Én stripe per år.";
    const download = document.getElementById("download");
    download.href = image.src;
    download.download = `${selected.id.toLowerCase()}-${period.value}-${image.id}-${baseline.value}.svg`;
    visual.hidden = false;
  }
  region.addEventListener("change", render);
  period.addEventListener("change", render);
  detail.addEventListener("change", render);
  baseline.addEventListener("change", render);
  render();
})();
