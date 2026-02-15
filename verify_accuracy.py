import os
import json
import argparse
import difflib
from glob import glob

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def calculate_similarity(s1, s2):
    return difflib.SequenceMatcher(None, str(s1).lower(), str(s2).lower()).ratio()

def compare_receipts(actual, expected):
    report = {
        "store_name": {"match": False, "score": 0, "actual": actual.get("store_name"), "expected": expected.get("store_name")},
        "date": {"match": False, "actual": actual.get("date"), "expected": expected.get("date")},
        "total": {"match": False, "diff": 0.0, "actual": actual.get("total_expenditure"), "expected": expected.get("total_expenditure")},
        "items": {"found": 0, "total_expected": len(expected.get("items", [])), "details": []},
        "score": 0
    }

    # 1. Store Name (Fuzzy Match)
    store_score = calculate_similarity(actual.get("store_name", ""), expected.get("store_name", ""))
    report["store_name"]["score"] = store_score
    report["store_name"]["match"] = store_score > 0.8

    # 2. Date (Exact Match)
    report["date"]["match"] = actual.get("date") == expected.get("date")

    # 3. Total (Float Match)
    try:
        act_total = float(actual.get("total_expenditure", 0))
        exp_total = float(expected.get("total_expenditure", 0))
        diff = abs(act_total - exp_total)
        report["total"]["diff"] = diff
        report["total"]["match"] = diff < 0.05
    except:
        report["total"]["match"] = False

    # 4. Items (Complex Match)
    actual_items = actual.get("items", [])
    expected_items = expected.get("items", [])
    
    matched_indices = set()
    
    for exp_item in expected_items:
        best_match = None
        best_score = 0
        best_idx = -1
        
        exp_name = exp_item.get("name", "")
        exp_price = float(exp_item.get("price", 0))

        for idx, act_item in enumerate(actual_items):
            if idx in matched_indices: continue
            
            act_name = act_item.get("name", "")
            act_price = float(act_item.get("price", 0))
            
            # Price must match (imprecise float comparison)
            if abs(act_price - exp_price) < 0.05:
                name_score = calculate_similarity(act_name, exp_name)
                if name_score > best_score:
                    best_score = name_score
                    best_match = act_item
                    best_idx = idx
        
        item_status = "MISSING"
        if best_match and best_score > 0.6:
            item_status = "MATCH"
            matched_indices.add(best_idx)
            report["items"]["found"] += 1
        
        report["items"]["details"].append({
            "status": item_status,
            "expected": exp_item,
            "found": best_match,
            "score": best_score
        })

    # Calculate Overall Score
    # Weights: Store(20), Date(20), Total(30), Items(30)
    score = 0
    if report["store_name"]["match"]: score += 20
    if report["date"]["match"]: score += 20
    if report["total"]["match"]: score += 30
    
    if report["items"]["total_expected"] > 0:
        item_pct = report["items"]["found"] / report["items"]["total_expected"]
        score += 30 * item_pct
    else:
        score += 30 # No items expected and none found is perfect
        
    report["score"] = score
    return report

def main():
    parser = argparse.ArgumentParser(description="Verify OCR accuracy against Ground Truth.")
    parser.add_argument("--img_path", help="Path to specific image file to verify.")
    args = parser.parse_args()

    # Determine files to validata
    if args.img_path:
        files = [os.path.basename(args.img_path)]
    else:
        # Check all files in processed/ that have a corresponding test in tests/
        files = [f for f in os.listdir("processed") if os.path.exists(os.path.join("tests", f"{os.path.splitext(f)[0]}.json"))]

    print(f"Verifying {len(files)} files...\n")

    for filename in files:
        base_name = os.path.splitext(filename)[0]
        output_path = os.path.join("output", f"{base_name}.json")
        gt_path = os.path.join("tests", f"{base_name}.json")

        if not os.path.exists(output_path):
            print(f"⚠️  Skipping {filename}: No output found.")
            continue
        if not os.path.exists(gt_path):
            print(f"⚠️  Skipping {filename}: No ground truth found.")
            continue

        actual = load_json(output_path)
        expected = load_json(gt_path)
        
        report = compare_receipts(actual, expected)
        
        print(f"=== Report for {filename} ===")
        print(f"Overall Accuracy: {report['score']:.1f}%")
        print(f"Store Name: {'✅' if report['store_name']['match'] else '❌'} (Actual: {report['store_name']['actual']})")
        print(f"Date:       {'✅' if report['date']['match'] else '❌'} (Actual: {report['date']['actual']})")
        print(f"Total:      {'✅' if report['total']['match'] else '❌'} (Diff: {report['total']['diff']:.2f})")
        print(f"Items:      {report['items']['found']}/{report['items']['total_expected']} found")
        
        for item in report["items"]["details"]:
            if item["status"] != "MATCH":
                print(f"  ❌ Missing: {item['expected']['name']} ({item['expected']['price']})")
        print("\n" + "-"*30 + "\n")

if __name__ == "__main__":
    main()
