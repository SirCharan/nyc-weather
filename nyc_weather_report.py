#!/usr/bin/env python3
"""NYC 7-Day Hourly Temperature Report & Graph using Open-Meteo API."""

import sys
from datetime import date, timedelta

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import requests

# ── Configuration ──────────────────────────────────────────────────────────────
LAT, LON = 40.7128, -74.0060
TIMEZONE = "America/New_York"
TEMP_UNIT = "celsius"
UNIT_LABEL = "°C"
API_URL = "https://archive-api.open-meteo.com/v1/archive"

# ── Date range: 7 full days ending yesterday ──────────────────────────────────
end_date = date.today() - timedelta(days=1)
start_date = end_date - timedelta(days=6)

# ── Fetch data ────────────────────────────────────────────────────────────────
params = {
    "latitude": LAT,
    "longitude": LON,
    "hourly": "temperature_2m",
    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
    "timezone": TIMEZONE,
    "temperature_unit": TEMP_UNIT,
    "start_date": str(start_date),
    "end_date": str(end_date),
}

resp = requests.get(API_URL, params=params, timeout=30)
resp.raise_for_status()
data = resp.json()

# ── Parse hourly data ─────────────────────────────────────────────────────────
hourly = pd.DataFrame({
    "time": pd.to_datetime(data["hourly"]["time"]),
    "temp": data["hourly"]["temperature_2m"],
})
hourly.set_index("time", inplace=True)

# ── Parse daily data ──────────────────────────────────────────────────────────
daily = pd.DataFrame({
    "date": pd.to_datetime(data["daily"]["time"]),
    "max": data["daily"]["temperature_2m_max"],
    "min": data["daily"]["temperature_2m_min"],
    "precip_mm": data["daily"]["precipitation_sum"],
})
daily.set_index("date", inplace=True)

# Compute daily averages from hourly data
daily["avg"] = hourly["temp"].resample("D").mean().values

# ── Overall statistics ────────────────────────────────────────────────────────
overall_avg = hourly["temp"].mean()
overall_max = hourly["temp"].max()
overall_min = hourly["temp"].min()
max_hour = hourly["temp"].idxmax()
min_hour = hourly["temp"].idxmin()

# Trend: compare first-half avg to second-half avg
mid = len(hourly) // 2
first_half_avg = hourly["temp"].iloc[:mid].mean()
second_half_avg = hourly["temp"].iloc[mid:].mean()
trend_diff = second_half_avg - first_half_avg
if trend_diff > 1.0:
    trend_desc = f"Warming trend (+{trend_diff:.1f}{UNIT_LABEL} second half vs first half)"
elif trend_diff < -1.0:
    trend_desc = f"Cooling trend ({trend_diff:.1f}{UNIT_LABEL} second half vs first half)"
else:
    trend_desc = f"Relatively stable temperatures (change of {trend_diff:+.1f}{UNIT_LABEL})"

# ── Print Markdown report ─────────────────────────────────────────────────────
print(f"# New York City — 7-Day Temperature Report")
print(f"**Period:** {start_date.strftime('%B %d')} – {end_date.strftime('%B %d, %Y')}  ")
print(f"**Location:** {LAT}°N, {abs(LON)}°W (NYC)  ")
print(f"**Data source:** Open-Meteo Historical Weather API\n")

print("## Overall Summary\n")
print(f"| Metric | Value |")
print(f"|---|---|")
print(f"| Average Temperature | {overall_avg:.1f}{UNIT_LABEL} |")
print(f"| Highest Temperature | {overall_max:.1f}{UNIT_LABEL} on {max_hour.strftime('%a %b %d at %I:%M %p')} |")
print(f"| Lowest Temperature | {overall_min:.1f}{UNIT_LABEL} on {min_hour.strftime('%a %b %d at %I:%M %p')} |")
print(f"| Temperature Range | {overall_max - overall_min:.1f}{UNIT_LABEL} |")
print(f"| 7-Day Trend | {trend_desc} |")
print()

print("## Day-by-Day Breakdown\n")
print("| Date | Avg (°C) | Min (°C) | Max (°C) | Precip (mm) |")
print("|---|---|---|---|---|")
for idx, row in daily.iterrows():
    day_label = idx.strftime("%a %b %d")
    print(f"| {day_label} | {row['avg']:.1f} | {row['min']:.1f} | {row['max']:.1f} | {row['precip_mm']:.1f} |")
print()

# Daily cycle analysis
warmest_day = daily["max"].idxmax().strftime("%A %b %d")
coldest_day = daily["min"].idxmin().strftime("%A %b %d")
total_precip = daily["precip_mm"].sum()
rainy_days = (daily["precip_mm"] > 0.1).sum()

print("## Notable Patterns\n")
print(f"- **{trend_desc}**")
print(f"- Warmest day: **{warmest_day}** (high of {daily['max'].max():.1f}{UNIT_LABEL})")
print(f"- Coldest day: **{coldest_day}** (low of {daily['min'].min():.1f}{UNIT_LABEL})")
if total_precip > 0:
    print(f"- Total precipitation: **{total_precip:.1f} mm** across **{rainy_days}** day(s)")
else:
    print("- No precipitation recorded during this period")

# Average diurnal range
diurnal = daily["max"] - daily["min"]
print(f"- Average daily temperature swing: **{diurnal.mean():.1f}{UNIT_LABEL}**")
print()

# ── Generate graph ────────────────────────────────────────────────────────────
plt.style.use("seaborn-v0_8-whitegrid")
fig, ax = plt.subplots(figsize=(16, 7))

# Main hourly line
ax.plot(
    hourly.index, hourly["temp"],
    color="#2563EB", linewidth=1.2, alpha=0.9, label="Hourly Temperature",
)

# Markers every 6 hours
marker_mask = hourly.index.hour % 6 == 0
ax.scatter(
    hourly.index[marker_mask], hourly["temp"][marker_mask],
    color="#2563EB", s=18, zorder=5, alpha=0.7,
)

# Reference lines
ax.axhline(overall_avg, color="#F59E0B", linewidth=1.5, linestyle="--", alpha=0.8,
           label=f"7-Day Average ({overall_avg:.1f}{UNIT_LABEL})")
ax.axhline(overall_max, color="#EF4444", linewidth=1.0, linestyle=":", alpha=0.6,
           label=f"Period High ({overall_max:.1f}{UNIT_LABEL})")
ax.axhline(overall_min, color="#3B82F6", linewidth=1.0, linestyle=":", alpha=0.6,
           label=f"Period Low ({overall_min:.1f}{UNIT_LABEL})")

# Shade between min and max for visual appeal
ax.fill_between(hourly.index, overall_min, hourly["temp"],
                alpha=0.08, color="#2563EB")

# Formatting
ax.set_title(
    "Hourly Temperature in New York City — Last 7 Days",
    fontsize=16, fontweight="bold", pad=18,
)
ax.text(
    0.5, 1.02,
    f"{start_date.strftime('%B %d')} – {end_date.strftime('%B %d, %Y')} (America/New_York)",
    transform=ax.transAxes, ha="center", fontsize=11, color="#6B7280",
)

ax.set_xlabel("Date & Time (ET)", fontsize=12, labelpad=10)
ax.set_ylabel(f"Temperature ({UNIT_LABEL})", fontsize=12, labelpad=10)

# X-axis: show a tick every 12 hours
ax.xaxis.set_major_locator(mdates.HourLocator(interval=12))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d\n%I %p"))
ax.xaxis.set_minor_locator(mdates.HourLocator(interval=6))
plt.setp(ax.xaxis.get_majorticklabels(), rotation=0, ha="center", fontsize=9)

# Y-axis padding
y_pad = (overall_max - overall_min) * 0.15
ax.set_ylim(overall_min - y_pad, overall_max + y_pad)

ax.legend(loc="upper right", fontsize=10, framealpha=0.9)
ax.grid(True, which="major", alpha=0.3)
ax.grid(True, which="minor", alpha=0.1)

fig.tight_layout()
out_path = "nyc_temperature_7day.png"
fig.savefig(out_path, dpi=180, bbox_inches="tight", facecolor="white")
print(f"Graph saved to: {out_path}")
plt.close()
