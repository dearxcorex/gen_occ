"""Core logic for generating occupancy CSV files with randomized data."""

import random
import shutil
from datetime import datetime, timedelta
from pathlib import Path

RANDOM_VARIATION = 0.3

# Date offset per Pro: Pro1=day0, Pro2=day2, Pro3=day3, ..., Pro11=day11
PRO_START_DAY = {1: 0, 2: 2}
for _p in range(3, 12):
    PRO_START_DAY[_p] = PRO_START_DAY[_p - 1] + 1


def detect_delimiter(lines: list[str]) -> str:
    if lines and lines[0].strip().startswith("sep="):
        return lines[0].strip().split("=")[1]
    return ","


def format_time_like_original(new_dt: datetime, original_str: str) -> str:
    original_str = original_str.strip()
    if "AM" in original_str or "PM" in original_str:
        return new_dt.strftime("%d-%m-%Y %I:%M:%S %p")
    return new_dt.strftime("%d-%m-%y %H:%M")


def parse_original_time(time_str: str) -> datetime:
    time_str = time_str.strip()
    if "AM" in time_str or "PM" in time_str:
        return datetime.strptime(time_str, "%d-%m-%Y %I:%M:%S %p")
    return datetime.strptime(time_str, "%d-%m-%y %H:%M")


def randomize_occupancy(avg_occ: int, max_occ: int) -> tuple[int, int]:
    """Returns (new_max_occ, new_avg_occ)."""
    if avg_occ == 0 and max_occ == 0:
        return 0, 0

    if avg_occ > 0:
        variation = max(1, int(avg_occ * RANDOM_VARIATION))
        new_avg = avg_occ + random.randint(-variation, variation)
        new_avg = max(0, min(100, new_avg))
    else:
        new_avg = random.randint(0, min(max_occ, 10)) if random.random() < 0.15 else 0

    if max_occ > 0:
        max_var = max(1, int(max_occ * 0.15))
        new_max = max_occ + random.randint(-max_var, max_var)
        new_max = max(1, min(100, new_max))
    else:
        new_max = 0

    if new_avg < 11:
        new_avg = 0
    if new_avg > new_max:
        new_max = new_avg

    return new_max, new_avg


def process_file(src_path: Path, dst_path: Path, new_start: datetime):
    """Process a single CSV file: modify times and randomize occupancy."""
    with open(src_path, "r", encoding="utf-8-sig") as f:
        raw = f.read()

    lines = raw.split("\n")
    delim = detect_delimiter(lines)
    meta_offset = 1 if lines[0].strip().startswith("sep=") else 0
    data_line_idx = meta_offset + 1

    meta_parts = lines[data_line_idx].split(delim)
    meta_parts[4] = format_time_like_original(new_start, meta_parts[4])
    meta_parts[5] = format_time_like_original(new_start + timedelta(hours=24), meta_parts[5])
    lines[data_line_idx] = delim.join(meta_parts)

    # Find channel data and randomize occupancy
    ch_start = None
    for i, line in enumerate(lines):
        if line.startswith("Channel No."):
            ch_start = i + 1
            break

    if ch_start:
        for i in range(ch_start, len(lines)):
            parts = lines[i].split(delim)
            if len(parts) < 4:
                continue
            try:
                int(parts[0])
                max_occ, avg_occ = int(parts[2]), int(parts[3])
            except ValueError:
                continue
            parts[2], parts[3] = [str(v) for v in randomize_occupancy(avg_occ, max_occ)]
            lines[i] = delim.join(parts)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with open(dst_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def get_stations(data_dir: Path) -> list[str]:
    """List available station folders."""
    if not data_dir.exists():
        return []
    return sorted([d.name for d in data_dir.iterdir() if d.is_dir()])


def generate(data_dir: Path, output_base: Path, station: str, base_date: datetime) -> list[str]:
    """Generate occupancy files for a station. Returns list of log messages."""
    source_dir = data_dir / station
    month_name = base_date.strftime("%b")
    output_dir = output_base / station / month_name
    logs = []

    if not source_dir.exists():
        return [f"Source not found: {source_dir}"]

    if output_dir.exists():
        shutil.rmtree(output_dir)

    total = 0
    for pro_num in range(1, 12):
        pro_folder = source_dir / f"Pro {pro_num}"
        csv_files = list(pro_folder.glob("*.csv")) if pro_folder.exists() else []
        if not csv_files:
            continue

        pro_date = base_date + timedelta(days=PRO_START_DAY[pro_num])

        for csv_file in csv_files:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                raw = f.read()
            file_lines = raw.split("\n")
            delim = detect_delimiter(file_lines)
            offset = 1 if file_lines[0].strip().startswith("sep=") else 0
            orig_str = file_lines[offset + 1].split(delim)[4].strip()

            try:
                orig_dt = parse_original_time(orig_str)
                new_start = pro_date.replace(hour=orig_dt.hour, minute=orig_dt.minute, second=orig_dt.second)
            except ValueError:
                new_start = pro_date.replace(hour=11, minute=0, second=0)

            rel_path = csv_file.relative_to(source_dir)
            process_file(csv_file, output_dir / rel_path, new_start)
            total += 1

        stop = pro_date + timedelta(hours=24)
        logs.append(f"Pro {pro_num}: {pro_date.strftime('%d/%m/%Y')} -> {stop.strftime('%d/%m/%Y')}")

    logs.append(f"\nGenerated {total} files in {output_dir}")
    return logs


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate occupancy CSV files")
    parser.add_argument("--station", required=True)
    parser.add_argument("--date", required=True, help="DD/MM/YYYY")
    args = parser.parse_args()

    base_dir = Path(__file__).parent
    try:
        date = datetime.strptime(args.date, "%d/%m/%Y")
    except ValueError:
        print(f"Invalid date: {args.date} (use DD/MM/YYYY)")
        raise SystemExit(1)

    for msg in generate(base_dir / "data", base_dir / "output", args.station, date):
        print(msg)
