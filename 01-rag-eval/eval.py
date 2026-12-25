"""Đo chất lượng RAG trên bộ câu hỏi chuẩn (golden.jsonl).

    python eval.py            # đo phần tìm kiếm: hit@k và MRR (không cần API)
    python eval.py --llm      # đo thêm câu trả lời của Claude có chứa đáp án không

Thoát mã 1 nếu hit@k dưới ngưỡng, nên gắn thẳng vào CI được.
"""
import json
import sys
from contextlib import closing
from pathlib import Path

from rag import answer, build_index, fold, search

GOLDEN = Path(__file__).parent / "golden.jsonl"
K = 3
THRESHOLD = 0.8  # hit@k tối thiểu để coi là đạt


def load_golden(path: Path = GOLDEN) -> list[dict]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def rank_of_answer(hits: list[dict], case: dict) -> int | None:
    """Vị trí (từ 1) của chunk đúng nguồn và có chứa đáp án; None nếu không có trong top-k."""
    needle = fold(case["must_contain"])
    for i, h in enumerate(hits, 1):
        if h["id"].startswith(case["source"] + "#") and needle in fold(h["title"] + " " + h["body"]):
            return i
    return None


def evaluate(con, golden: list[dict], k: int = K) -> dict:
    ranks = [rank_of_answer(search(con, g["q"], k), g) for g in golden]
    n = len(golden)
    return {
        "hit@k": sum(r is not None for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
        "ranks": ranks,
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    golden = load_golden()
    with closing(build_index()) as con:
        result = evaluate(con, golden)
        for g, r in zip(golden, result["ranks"]):
            print(f"{'TRƯỢT' if r is None else f'hạng {r}':>7}  {g['q']}")
        print(f"\nhit@{K} = {result['hit@k']:.0%}   MRR = {result['mrr']:.2f}   ({len(golden)} câu)")

        if "--llm" in sys.argv:
            ok = sum(fold(g["must_contain"]) in fold(answer(con, g["q"], K)[0]) for g in golden)
            print(f"Câu trả lời chứa đáp án: {ok}/{len(golden)}")

    sys.exit(0 if result["hit@k"] >= THRESHOLD else 1)
