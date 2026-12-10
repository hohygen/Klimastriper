#!/usr/bin/env python3
"""Generate static climate stripes from Frost's official regional series."""

import base64
import datetime as dt
import html
import json
import math
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


ROOT = Path(__file__).resolve().parent
REGIONS = {
    "GR0": "Norge",
    "GR1": "Østlandet",
    "GR2": "Agder",
    "GR3": "Vestlandet",
    "GR4": "Trøndelag",
    "GR5": "Nord-Norge",
}
MONTHS = [
    "Januar", "Februar", "Mars", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Desember",
]
SEASONS = {3: "Vår", 6: "Sommer", 9: "Høst", 12: "Vinter"}
ELEMENTS = {
    "year": "region_mean(air_temperature_anomaly P1Y 1991_2020)",
    "month": "region_mean(air_temperature_anomaly P1M 1991_2020)",
    "season": "region_mean(air_temperature_anomaly P3M 1991_2020)",
}
COLORS = [
    "#08306b", "#08519c", "#2171b5", "#4292c6", "#6baed6",
    "#9ecae1", "#c6dbef", "#deebf7", "#fee5d9", "#fcbba1",
    "#fc9272", "#fb6a4a", "#ef3b2c", "#cb181d", "#a50f15", "#67000d",
]
BASELINES = {"1991-2020": (1991, 2020), "1961-1990": (1961, 1990)}
START_YEAR = 1900


def fetch_series(client_id, kind, today):
    params = {
        "sources": ",".join(REGIONS),
        "elements": ELEMENTS[kind],
        "referencetime": f"{START_YEAR}-01-01/{today.year + 1}-01-01",
    }
    token = base64.b64encode(f"{client_id}:".encode()).decode()
    request = urllib.request.Request(
        "https://frost.met.no/observations/v0.jsonld?" + urllib.parse.urlencode(params),
        headers={"Authorization": f"Basic {token}", "User-Agent": "NorskeKlimastriper/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        body = json.load(response)
    if not isinstance(body.get("data"), list):
        raise ValueError(f"Uventet svar fra Frost for {kind}")
    return body["data"]


def completed(date, kind, today):
    months = {"year": 12, "month": 1, "season": 3}[kind]
    month_index = date.year * 12 + date.month - 1 + months
    end = dt.date(month_index // 12, month_index % 12 + 1, 1)
    return end <= today


def extract(rows, kind, today):
    result = {region: {} for region in REGIONS}
    for row in rows:
        region = row["sourceId"].split(":")[0]
        if region not in result:
            raise ValueError(f"Ukjent region i Frost-svar: {region}")
        date = dt.date.fromisoformat(row["referenceTime"][:10])
        if not completed(date, kind, today):
            continue
        if kind == "season" and date.month not in SEASONS:
            raise ValueError(f"Uventet sesongstart: {date}")
        for obs in row["observations"]:
            if obs["elementId"] != ELEMENTS[kind] or obs["unit"] != "degC":
                raise ValueError(f"Uventet element eller enhet for {region} {date}")
            value = obs["value"]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"Ugyldig observasjon for {region} {date}")
            year = date.year + (kind == "season" and date.month == 12)
            group = str(date.month) if kind != "year" else "year"
            key = (group, year)
            if key in result[region]:
                raise ValueError(f"Flere observasjoner for {region} {date}")
            result[region][key] = value
    return result


def rebase(data, baseline):
    start, end = BASELINES[baseline]
    rebased = {}
    for region, values in data.items():
        rebased[region] = {}
        groups = {group for group, _ in values}
        for group in groups:
            normal = []
            for year in range(start, end + 1):
                key = (group, year)
                if key not in values:
                    raise ValueError(f"Mangler {region} {group} {year} i normalperioden {baseline}")
                normal.append(values[key])
            mean = math.fsum(normal) / len(normal)
            for (key_group, year), value in values.items():
                if key_group == group:
                    rebased[region][(group, year)] = value - mean
    return rebased


def scale_limit(series):
    values = sorted(abs(value) for data in series for region in data.values() for value in region.values())
    if not values:
        raise ValueError("Ingen observasjoner til fargeskalaen")
    # Round up the 95th percentile to a half degree; keep a symmetric scale.
    return max(0.5, math.ceil(values[math.ceil(0.95 * len(values)) - 1] * 2) / 2)


def color(value, limit):
    index = min(len(COLORS) - 1, max(0, int((value + limit) / (2 * limit) * len(COLORS))))
    return COLORS[index]


def svg(values, title, limit):
    first, last = min(values), max(values)
    width, height = 1200, 360
    count = last - first + 1
    stripes = []
    for year in range(first, last + 1):
        value = values.get(year)
        fill = "#d5d9d7" if value is None else color(value, limit)
        label = f"{year}: mangler data" if value is None else f"{year}: {value:+.2f} °C"
        stripes.append(
            f'<rect x="{year - first}" y="0" width="1" height="1" fill="{fill}">'
            f"<title>{html.escape(label)}</title></rect>"
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {count} 1" preserveAspectRatio="none" role="img" '
        f'aria-label="{html.escape(title, quote=True)}">'
        + "".join(stripes) + "</svg>\n"
    )


def generate(client_id, today=None, root=ROOT):
    today = today or dt.date.today()
    original = {kind: extract(fetch_series(client_id, kind, today), kind, today) for kind in ELEMENTS}
    series = {
        "1991-2020": original,
        "1961-1990": {kind: rebase(data, "1961-1990") for kind, data in original.items()},
    }
    limits = {kind: scale_limit([series[baseline][kind] for baseline in BASELINES]) for kind in ELEMENTS}
    version = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    folder = root / "generated" / version
    folder.mkdir(parents=True)
    manifest = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "limits": limits, "regions": []}
    for region, name in REGIONS.items():
        region_data = {"id": region, "name": name, "images": {}}
        for baseline in BASELINES:
            region_data["images"][baseline] = {}
            for kind, groups in (
                ("year", [("year", "År")]),
                ("month", [(str(i), name) for i, name in enumerate(MONTHS, 1)]),
                ("season", [(str(i), name) for i, name in SEASONS.items()]),
            ):
                region_data["images"][baseline][kind] = []
                for group, label in groups:
                    values = {year: value for (key, year), value in series[baseline][kind][region].items() if key == group}
                    if not values:
                        raise ValueError(f"Ingen data for {name}, {label}")
                    filename = f"{region.lower()}-{kind}-{group}-{baseline}.svg"
                    (folder / filename).write_text(svg(values, f"{name}, {label}, {baseline}", limits[kind]), encoding="utf-8")
                    region_data["images"][baseline][kind].append({
                        "id": group, "label": label, "first": min(values), "last": max(values),
                        "missing": (max(values) - min(values) + 1) - len(values),
                        "src": f"generated/{version}/{filename}",
                    })
        manifest["regions"].append(region_data)
    target = root / "data.js"
    temporary = root / f".data-{version}.tmp"
    temporary.write_text("window.CLIMATE_DATA = " + json.dumps(manifest, ensure_ascii=False) + ";\n", encoding="utf-8")
    os.replace(temporary, target)
    return manifest


if __name__ == "__main__":
    client_id = os.environ.get("FROST_CLIENT_ID")
    if not client_id:
        sys.exit("Sett miljøvariabelen FROST_CLIENT_ID før generering. Se README.md.")
    try:
        manifest = generate(client_id)
    except (OSError, ValueError, KeyError, urllib.error.URLError) as exc:
        sys.exit(f"Genereringen feilet; eksisterende datapublisering er ikke endret: {exc}")
    print(f"Genererte striper for {len(manifest['regions'])} regioner.")
