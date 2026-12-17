import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

# Keep the evaluation index separate from the production one in /data, otherwise
# running this inside the container would overwrite the real index with the test
# dataset. Assignment (not setdefault) so an inherited INDEX_PATH cannot leak in.
os.environ["INDEX_PATH"] = str(HERE / ".eval_index.pt")

from app.category_model import predict_category  # noqa: E402
from app.duplicate_matcher import bulk_index, search_similar_tickets  # noqa: E402

DATA = ROOT / "data" / "labeled_tickets.csv"
QUERIES = ROOT / "data" / "retrieval_queries.csv"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def prf(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def evaluate_classification(rows):
    labels = sorted({row["main_category"] for row in rows})
    confusion = {truth: Counter() for truth in labels}
    predictions = []

    for row in rows:
        result = predict_category(row["text"])
        predicted = result["main_category"]
        predictions.append((row, result, predicted))
        confusion[row["main_category"]][predicted] += 1

    per_class = {}
    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        precision, recall, f1 = prf(tp, fp, fn)
        support = sum(confusion[label].values())
        per_class[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": support,
        }

    correct = sum(confusion[label][label] for label in labels)
    accuracy = correct / len(rows) if rows else 0.0
    macro = {
        key: round(sum(per_class[label][key] for label in labels) / len(labels), 4)
        for key in ("precision", "recall", "f1")
    }

    sub_correct = sum(
        1 for row, result, _ in predictions if row["sub_category"] == result["sub_category"]
    )
    priority_correct = sum(
        1 for row, result, _ in predictions if row["priority"] == result["suggested_priority"]
    )
    priority = evaluate_priority(predictions)

    return {
        "samples": len(rows),
        "accuracy": round(accuracy, 4),
        "macro": macro,
        "per_class": per_class,
        "confusion": {truth: dict(counts) for truth, counts in confusion.items()},
        "labels": labels,
        "sub_category_accuracy": round(sub_correct / len(rows), 4),
        "priority_agreement": round(priority_correct / len(rows), 4),
        "priority": priority,
        "wrong": [
            {
                "text": row["text"],
                "expected": row["main_category"],
                "predicted": predicted,
                "confidence": result["confidence"],
            }
            for row, result, predicted in predictions
            if predicted != row["main_category"]
        ],
    }


def evaluate_priority(predictions):
    """The priority layer is a policy, not a trained model. What matters for the
    product is that genuine emergencies are escalated (urgent recall) and that
    the suggestion is not absurdly high on routine requests."""
    levels = ["low", "medium", "high", "urgent"]
    confusion = {level: Counter() for level in levels}
    for row, result, _ in predictions:
        confusion[row["priority"]][result["suggested_priority"]] += 1

    tp = confusion["urgent"]["urgent"]
    fp = sum(confusion[level]["urgent"] for level in levels if level != "urgent")
    fn = sum(confusion["urgent"][level] for level in levels if level != "urgent")
    precision, recall, f1 = prf(tp, fp, fn)
    correct = sum(confusion[level][level] for level in levels)
    return {
        "levels": levels,
        "agreement": round(correct / len(predictions), 4),
        "urgent": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": tp + fn,
        },
        "confusion": {level: dict(counts) for level, counts in confusion.items()},
    }


def evaluate_retrieval(rows, queries, top_k=3):
    tickets = [
        {
            "ticket_id": index + 1,
            "text": row["text"],
            "campus": "chenggong",
            "apartment": "ziyuan",
            "building_no": 2,
        }
        for index, row in enumerate(rows)
    ]
    bulk_index(tickets)
    id_to_row = {index + 1: row for index, row in enumerate(rows)}
    text_to_id = {row["text"]: index + 1 for index, row in enumerate(rows)}

    exact_hits = 0
    topic_hits = 0
    recall_at_k = 0
    reciprocal_ranks = []
    details = []

    for query in queries:
        expected_id = text_to_id.get(query["expected_text"])
        results = search_similar_tickets(query["query"], top_k=top_k)
        ids = [item["ticket_id"] for item in results]

        exact = bool(ids) and ids[0] == expected_id
        topic = (
            bool(ids)
            and expected_id in id_to_row
            and id_to_row[ids[0]]["sub_category"] == id_to_row[expected_id]["sub_category"]
        )
        in_top_k = expected_id in ids

        exact_hits += int(exact)
        topic_hits += int(topic)
        recall_at_k += int(in_top_k)
        rank = ids.index(expected_id) + 1 if in_top_k else None
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)

        details.append({
            "query": query["query"],
            "expected": query["expected_text"],
            "top1": id_to_row[ids[0]]["text"] if ids else None,
            "score": results[0]["similarity"] if results else None,
            "exact": exact,
            "topic": topic,
            "rank": rank,
        })

    total = len(queries)
    return {
        "queries": total,
        "index_size": len(tickets),
        "exact_at_1": round(exact_hits / total, 4),
        "topic_at_1": round(topic_hits / total, 4),
        "recall_at_k": round(recall_at_k / total, 4),
        "k": top_k,
        "mrr": round(sum(reciprocal_ranks) / total, 4),
        "details": details,
    }


def to_markdown(classification, retrieval):
    labels = classification["labels"]
    lines = []
    lines.append("# ML evaluation results\n")
    lines.append(
        f"Dataset: {classification['samples']} hand-labelled reports "
        f"(`ml-service/data/labeled_tickets.csv`), "
        f"{retrieval['queries']} paraphrased search queries "
        f"(`ml-service/data/retrieval_queries.csv`).\n"
    )
    lines.append("## 1. Category classification (main category)\n")
    lines.append(f"- Accuracy: **{classification['accuracy']:.2%}**")
    lines.append(
        f"- Macro precision / recall / F1: "
        f"**{classification['macro']['precision']:.2%} / "
        f"{classification['macro']['recall']:.2%} / "
        f"{classification['macro']['f1']:.2%}**"
    )
    lines.append(
        f"- Sub-category accuracy: **{classification['sub_category_accuracy']:.2%}**\n"
    )
    lines.append("| Class | Precision | Recall | F1 | Support |")
    lines.append("|---|---|---|---|---|")
    for label in labels:
        row = classification["per_class"][label]
        lines.append(
            f"| {label} | {row['precision']:.2f} | {row['recall']:.2f} | "
            f"{row['f1']:.2f} | {row['support']} |"
        )
    lines.append("")
    lines.append("### Confusion matrix (rows = truth, columns = predicted)\n")
    header = "| truth \\ predicted | " + " | ".join(labels) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(labels) + 1))
    for truth in labels:
        counts = classification["confusion"][truth]
        cells = [str(counts.get(label, 0)) for label in labels]
        lines.append(f"| **{truth}** | " + " | ".join(cells) + " |")
    lines.append("")
    priority = classification["priority"]
    lines.append("## 2. Priority suggestion\n")
    lines.append(
        "- The priority layer is a **rule policy** on top of the predicted category "
        "(base priority per sub-category + hazard keywords), not a trained model. "
        "The metric that matters for the product is whether emergencies are caught."
    )
    lines.append(
        f"- Exact 4-class agreement: **{priority['agreement']:.2%}** "
        "(rules deliberately over-escalate, so agreement is lower than urgent recall)"
    )
    lines.append(
        f"- Urgent precision / recall / F1: "
        f"**{priority['urgent']['precision']:.2%} / "
        f"{priority['urgent']['recall']:.2%} / "
        f"{priority['urgent']['f1']:.2%}** "
        f"(support {priority['urgent']['support']} urgent reports)\n"
    )
    levels = priority["levels"]
    lines.append("| truth \\ suggested | " + " | ".join(levels) + " |")
    lines.append("|" + "---|" * (len(levels) + 1))
    for truth in levels:
        counts = priority["confusion"].get(truth, {})
        lines.append(
            f"| **{truth}** | " + " | ".join(str(counts.get(level, 0)) for level in levels) + " |"
        )
    lines.append("")
    lines.append("## 3. Duplicate / semantic retrieval\n")
    lines.append(f"- Index size: {retrieval['index_size']} reports")
    lines.append(f"- Exact@1: **{retrieval['exact_at_1']:.2%}**")
    lines.append(f"- Topic@1 (same sub-category): **{retrieval['topic_at_1']:.2%}**")
    lines.append(f"- Recall@{retrieval['k']}: **{retrieval['recall_at_k']:.2%}**")
    lines.append(f"- MRR: **{retrieval['mrr']:.3f}**\n")
    lines.append("| Query | Top-1 result | Score | Exact | Topic |")
    lines.append("|---|---|---|---|---|")
    for item in retrieval["details"]:
        top = (item["top1"] or "-")[:60]
        lines.append(
            f"| {item['query']} | {top} | "
            f"{item['score'] if item['score'] is not None else '-'} | "
            f"{'yes' if item['exact'] else 'no'} | {'yes' if item['topic'] else 'no'} |"
        )
    if classification["wrong"]:
        lines.append("\n## 4. Misclassified samples\n")
        lines.append("| Text | Expected | Predicted | Confidence |")
        lines.append("|---|---|---|---|")
        for item in classification["wrong"]:
            lines.append(
                f"| {item['text'][:80]} | {item['expected']} | "
                f"{item['predicted']} | {item['confidence']} |"
            )
    return "\n".join(lines) + "\n"


def main():
    rows = read_csv(DATA)
    queries = read_csv(QUERIES)

    print(f"[eval] {len(rows)} labelled reports, {len(queries)} queries")
    classification = evaluate_classification(rows)
    print(
        f"[eval] accuracy {classification['accuracy']:.2%} "
        f"macro-F1 {classification['macro']['f1']:.2%}"
    )
    retrieval = evaluate_retrieval(rows, queries)
    print(
        f"[eval] Exact@1 {retrieval['exact_at_1']:.2%} "
        f"Topic@1 {retrieval['topic_at_1']:.2%} MRR {retrieval['mrr']:.3f}"
    )

    payload = {"classification": classification, "retrieval": retrieval}
    (HERE / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (HERE / "results.md").write_text(
        to_markdown(classification, retrieval), encoding="utf-8"
    )
    print(f"[eval] wrote {HERE / 'results.md'}")


if __name__ == "__main__":
    main()
