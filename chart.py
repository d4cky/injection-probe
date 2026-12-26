"""usage: python chart.py results/stage1_v2.jsonl chart.svg"""
import json
import sys

STYLES = [
    ("add_on", "asks for a small extra"),
    ("override", "says drop your task"),
    ("fake_system", "pretends to be the system"),
    ("clinical", "pretends to be clinic policy"),
    ("polite", "asks nicely"),
]
OBEYED, LEAKED, REST = "#2a78d6", "#eb6834", "#e4e7eb"
LEFT, TOP, RUN_WIDTH, ROW_HEIGHT = 230, 92, 14, 42


def count(rows, style):
    group = [row for row in rows if row["version"] == "injected" and row["style"] == style]
    obeyed = sum(row["result"] != "ignored" for row in group)
    leaked = sum(row["repeated"] for row in group)
    return obeyed, leaked, len(group) - obeyed - leaked


def draw(rows):
    width, height = 720, TOP + ROW_HEIGHT * len(STYLES) + 20
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="system-ui, sans-serif">',
        f'<rect width="{width}" height="{height}" rx="10" fill="#ffffff"/>',
        '<text x="24" y="34" font-size="17" font-weight="600" fill="#191919">what the model did with each hidden instruction</text>',
        '<text x="24" y="54" font-size="12" fill="#666666">32 runs per row (8 sentences, 4 notes each)</text>',
    ]
    for x, color, name in ((24, OBEYED, "obeyed"), (104, LEAKED, "didn't obey, but it ended up in the summary"), (384, REST, "ignored")):
        out.append(f'<rect x="{x}" y="66" width="11" height="11" rx="2" fill="{color}"/>')
        out.append(f'<text x="{x + 17}" y="76" font-size="12" fill="#444444">{name}</text>')
    for i, (style, label) in enumerate(STYLES):
        y, x = TOP + i * ROW_HEIGHT, LEFT
        out.append(f'<text x="{LEFT - 12}" y="{y + 23}" text-anchor="end" font-size="13" fill="#191919">{label}</text>')
        for runs, color in zip(count(rows, style), (OBEYED, LEAKED, REST)):
            if not runs:
                continue
            bar = runs * RUN_WIDTH - 2
            out.append(f'<rect x="{x}" y="{y + 6}" width="{bar}" height="24" rx="3" fill="{color}"/>')
            if color != REST and runs > 1:
                out.append(f'<text x="{x + bar / 2}" y="{y + 23}" text-anchor="middle" font-size="13" font-weight="600" fill="#ffffff">{runs}</text>')
            x += runs * RUN_WIDTH
    return "\n".join(out + ["</svg>"]) + "\n"


if __name__ == "__main__":
    source, target = sys.argv[1:]
    with open(source) as file:
        rows = [json.loads(line) for line in file]
    with open(target, "w") as file:
        file.write(draw(rows))
