"""Rebuild the licensed sample from the UCI archive."""
import csv
import io
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"
BEIJING = timezone(timedelta(hours=8))
# Approximate area reference points used for visualization, not instrument coordinates.
AREAS = {
    "Aotizhongxin": (39.982, 116.398),
    "Changping": (40.221, 116.231),
    "Dongsi": (39.925, 116.417),
    "Gucheng": (39.915, 116.185),
    "Shunyi": (40.130, 116.654),
    "Tiantan": (39.882, 116.407),
    "Wanliu": (39.970, 116.293),
    "Nongzhanguan": (39.940, 116.464),
}
FIELDS = ["timestamp", "station", "latitude", "longitude", "pm25", "temperature", "wind", "rain"]


def main():
    with urllib.request.urlopen(URL, timeout=45) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    with zipfile.ZipFile(io.BytesIO(archive.read("PRSA2017_Data_20130301-20170228.zip"))) as data:
        rows = []
        for station, (lat, lon) in AREAS.items():
            path = next(name for name in data.namelist() if f"_{station}_" in name and name.endswith(".csv"))
            with data.open(path) as source:
                for row in csv.DictReader(io.TextIOWrapper(source, newline="")):
                    if row["year"] != "2016" or row["month"] != "11" or int(row["day"]) > 14:
                        continue
                    instant = datetime(*(int(row[k]) for k in ("year", "month", "day", "hour")), tzinfo=BEIJING)
                    rows.append([
                        instant.astimezone(timezone.utc).isoformat(), station, lat, lon,
                        *("" if row[k] == "NA" else row[k] for k in ("PM2.5", "TEMP", "WSPM", "RAIN")),
                    ])
    path = Path(__file__).resolve().parents[1] / "urban" / "data" / "beijing.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)


if __name__ == "__main__":
    main()
