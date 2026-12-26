"""Fail if the four variants did not measure the same viewport and cameras."""
from pathlib import Path
import json, os, statistics, math
root=Path("reports")
cases=["full","lite","control","age"]
lines=["## EEVEE playback on one Windows VM", (root/"machine.txt").read_text().strip(),
       "", "CPU software OpenGL, four consecutive intervals per camera after warm-up. AGE uses half resolution on each axis while moving. Times exclude initial loading.",
       "", "| Scene and camera | Viewport | Full s/frame | Lite s/frame | Patched off s/frame | AGE on s/frame | AGE FPS change vs off |",
       "|---|---|---:|---:|---:|---:|---:|"]
def load(name):
    return json.loads((root/(name+".json")).read_text())
for scene in ("night","heavy"):
    data=[load(scene+"-"+case+"-viewport") for case in cases]
    assert all(len(group)==(1 if scene=="night" else 3) for group in data)
    for group in zip(*data):
        first=group[0]
        for row in group:
            for key in ("first","size","device","camera","camera_matrix"):
                assert row[key]==first[key], (scene,key,row,first)
            assert len(row["intervals"])==4 and all(math.isfinite(x) and x>0 for x in row["intervals"])
        values=[statistics.mean(r["intervals"]) for r in group]
        camera=first["camera"].replace("|","-")
        size=" x ".join(map(str,first["size"]))
        lines.append(f"| {scene} {camera} | {size} | "+" | ".join(f"{v:.3f}" for v in values)+f" | {(values[2]/values[3]-1)*100:+.1f}% |")
lines+=["","Scene evaluation only, median ms per update without drawing","",
        "| Scene | Full | Lite | Patched |","|---|---:|---:|---:|"]
for scene in ("night","heavy"):
    series=[load(scene+"-"+c+"-host") for c in ("full","lite","age")]
    for group in zip(*[s.get("cameras",[s]) for s in series]):
        lines.append("| "+group[0].get("camera","Akina").replace("|","-")+" | "+" | ".join(f"{v['host_update_median_ms']:.3f}" for v in group)+" |")
report="\n".join(lines)+"\n"
(root/"Comparison.md").write_text(report,encoding="utf-8")
with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as f:f.write(report)
print(report)
