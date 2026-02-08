import re
import json

def clean_text(text):
    if not text: return ""
    # Strip leading * or %
    text = re.sub(r"^[*%]+", "", text).strip()
    # Correct common OCR typos
    typos = {
        "TICAREI": "TICARET",
        "NOOD": "NOODLE",
        "NOODl": "NOODLE",
        "NOODle": "NOODLE"
    }
    for typo, correction in typos.items():
        if typo in text.upper():
            text = text.upper().replace(typo, correction)
    return text

def parse_receipt_text(text_lines):
    data = {
        "store_name": "Unknown",
        "date": "Unknown",
        "items": [],
        "discounts": [],
        "total_expenditure": 0.0
    }
    
    if not text_lines:
        return data

    clean_lines = [line.strip() for line in text_lines if line.strip()]

    # 1. Store Name Detection
    if clean_lines:
        store_lines = []
        for i in range(min(5, len(clean_lines))):
            line = clean_lines[i]
            store_lines.append(clean_text(line))
            if any(k in line.upper() for k in ["TICARE", "MIGROS", "A.S", "AS", "MARKET"]):
                break
        data["store_name"] = " ".join(store_lines).strip()

    # 2. Date Detection
    date_pattern = re.compile(r"(\d{2}[./]\d{2}[./]\d{4})")
    for line in clean_lines:
        match = date_pattern.search(line)
        if match:
            data["date"] = match.group(1).replace(".", "/")
            break

    # 3. Total Spent Detection
    for i, line in enumerate(clean_lines):
        if any(x in line.upper() for x in ["TOPLAM", "TOTAL"]):
            all_text = " ".join(clean_lines[i:i+5])
            nums = re.findall(r"(\d+[\.,]\s*\d{2})", all_text)
            if not nums:
                nums = re.findall(r"(\d+)", all_text)
            
            if len(nums) >= 2:
                try:
                    data["total_expenditure"] = float(f"{nums[-2]}.{nums[-1]}")
                except:
                    if nums: data["total_expenditure"] = float(nums[0].replace(",", "."))
            elif nums:
                try: data["total_expenditure"] = float(nums[0].replace(",", "."))
                except: pass
            break

    # 4. Extraction
    i = 0
    while i < len(clean_lines):
        line = clean_lines[i]
        price_match = re.search(r"\*(-?\d+[\.,\s]*\d{1,2})", line)
        
        is_split_discount = False
        if i > 0 and clean_lines[i-1].endswith("-") and re.match(r"^\d+[\.,\s]*\d{2}$", line):
            is_split_discount = True
            price_val = float(line.replace(",", ".").replace(" ", ""))
        elif price_match:
            try:
                price_val = float(price_match.group(1).replace(",", ".").replace(" ", ""))
            except:
                i += 1
                continue
        else:
            i += 1
            continue

        # Collect name and weight
        name_parts = []
        weight = None
        j = i - 1
        if is_split_discount: j -= 1
        
        # Look back for name, weight, etc.
        while j >= 0 and j >= i - 8:
            prev = clean_lines[j]
            uprev = prev.upper()
            if "*" in prev or any(x in uprev for x in ["TOPLAM", "TARIH", "FIS", "SAAT"]): break
            
            if "KG" in uprev:
                wm = re.search(r"(\d+[\.,]\d{2,3})", prev)
                if wm: weight = float(wm.group(1).replace(",", "."))
            
            # Name detection: skip numbers, barcodes, units
            is_noise = uprev.startswith("#") or uprev.replace(".","").replace(",","").isdigit()
            is_unit = any(u in uprev for u in ["/KG", "TL/KG", " X", "X "])
            
            if not is_noise and not is_unit and len(prev) > 2:
                name_parts.insert(0, prev)
                if "SECAL" in uprev: break # stop at the "SECAL" marker if looking back
            j -= 1
        
        full_name = " ".join(name_parts).strip()
        full_name = clean_text(full_name)
        
        # Subtraction Logic for Discounts
        is_discount = price_val < 0 or is_split_discount or "SECAL" in full_name.upper()
        
        if is_discount:
            discount_amount = abs(price_val)
            applied = False
            # If it's a discount, apply it to the last item if it exists
            if data["items"]:
                data["items"][-1]["price"] = round(data["items"][-1]["price"] - discount_amount, 2)
                applied = True
            
            if not applied:
                data["discounts"].append({"name": full_name or "Discount", "amount": discount_amount})
        elif full_name and not any(x in full_name.upper() for x in ["TOPLAM", "KDV", "TCKN", "ADRESI"]):
            item = {"name": full_name, "price": price_val}
            if weight: item["weight"] = weight
            data["items"].append(item)
            
        i += 1

    return data

if __name__ == "__main__":
    # Test with dummy data
    test_text = ["MIGROS", "TARIH:21/01/2026", "ELMA", "*10,50", "TOPLAM", "*10,50"]
    print(json.dumps(parse_receipt_text(test_text), indent=4))
