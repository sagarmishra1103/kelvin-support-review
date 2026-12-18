"""Generate the complete sample review queue with python demo.py."""
import json

from review_support import ROOT, load_input, run_workflow


def main():
    data = load_input((ROOT / "data" / "sample.json").read_bytes())
    rows = run_workflow(data)
    output = ROOT / "output" / "review-queue.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Processed {len(rows)} messages. Output: {output}")


if __name__ == "__main__":
    main()
