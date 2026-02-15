import re
import json

def _detect_store_name_locally(text_lines):
    if not text_lines: return "Unknown"
    
    clean_lines = [line.strip().upper() for line in text_lines if line.strip()]
    
    # Map OCR fragments to clean Brand Names
    major_brands = {
        "MIGROS": "MIGROS", "MGROS": "MIGROS", "MMM MIGROS": "MIGROS",
        "BIM": "BIM", "BİM": "BIM", 
        "SOK": "ŞOK", "ŞOK": "ŞOK",
        "A101": "A101", "A.101": "A101", "YENI MA": "A101",
        "CARREFOUR": "CARREFOUR",
        "HAKMAR": "HAKMAR"
    }
    
    # Check more lines (up to 30) because raw text might have headers
    for i in range(min(30, len(clean_lines))):
        line = clean_lines[i]
        # Priority check for A101 fragments
        if "A101" in line or "A.101" in line or "YENİ MA" in line or "YENI MA" in line:
            return "A101"
            
        for key, clean_name in major_brands.items():
            if key in line:
                return clean_name
    return "Unknown"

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
        "total_expenditure": 0.0
    }
    
    if not text_lines:
        return data

    # Combine lines to check for JSON markers
    full_text = "".join(text_lines)
    if "__JSON_START__" in full_text:
        try:
            start_idx = full_text.find("__JSON_START__") + len("__JSON_START__")
            end_idx = full_text.find("__JSON_END__")
            if end_idx == -1: end_idx = len(full_text)
            
            json_str = full_text[start_idx:end_idx].strip()
            parsed_data = json.loads(json_str)
            
            # Ensure standard keys
            data.update(parsed_data)
            
            # Post-process store name: 
            # If our local detection (which is regex-based) finds a strong match, 
            # override the LLM's potentially hallucinated name.
            local_name = _detect_store_name_locally(text_lines)
            if local_name != "Unknown":
                data["store_name"] = local_name
                
            # Post-process items to remove negatives and noise
            valid_items = []
            for item in data.get("items", []):
                name = item.get("name", "")
                price = float(item.get("price", 0))
                
                # Filter negatives
                if price < 0: continue
                
                # Filter noise (LLM occasionally includes totals or meta-data as items)
                upper_name = name.upper()
                if any(x in upper_name for x in ["TOPLAM", "T. P. LAM", "TOPKDV", "KDV", "MATRAH", "FIS", "SAAT", "FATURA", "TCKN", "ARSIV", "ALISVERIS POSETI", "POSET"]):
                    continue

                # Filter unit price lines
                if "TL/KG" in upper_name or re.search(r"\d+[\.,]\d+\s*[xX]", name):
                    continue
                    
                valid_items.append(item)
            
            data["items"] = valid_items
            return data
        except Exception as e:
            print(f"Error parsing embedded JSON: {e}")
            # Fallback to standard parsing if JSON fails

    clean_lines = [line.strip() for line in text_lines if line.strip()]

    # 1. Store Name Detection
    if clean_lines:
        # Priority: Check for known major brands first
        # Map OCR fragments to clean Brand Names
        major_brands = {
            "MIGROS": "MIGROS", "MGROS": "MIGROS", "MMM MIGROS": "MIGROS",
            "BIM": "BIM", "BİM": "BIM", 
            "SOK": "ŞOK", "ŞOK": "ŞOK",
            "A101": "A101",
            "CARREFOUR": "CARREFOUR",
            "HAKMAR": "HAKMAR"
        }
        brand_found = False
        
        for i in range(min(8, len(clean_lines))):
            line = clean_lines[i].upper()
            for key, clean_name in major_brands.items():
                if key in line:
                    data["store_name"] = clean_name
                    brand_found = True
                    break
            if brand_found: break
            
        # Fallback: Accumulate lines until generic keyword
        if not brand_found:
            store_lines = []
            for i in range(min(5, len(clean_lines))):
                line = clean_lines[i]
                store_lines.append(clean_text(line))
                if any(k in line.upper() for k in ["TICARE", "A.S", "AS", "MARKET"]):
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
        
        if price_match:
            try:
                price_val = float(price_match.group(1).replace(",", ".").replace(" ", ""))
            except:
                i += 1
                continue
        else:
            i += 1
            continue

        # Skip negative prices explicitly requested by user
        if price_val < 0:
            i += 1
            continue

        # Collect name and weight
        name_parts = []
        weight = None
        j = i - 1
        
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
            j -= 1
        
        full_name = " ".join(name_parts).strip()
        full_name = clean_text(full_name)
        
        # Add item if valid name and positive price
        if full_name and not any(x in full_name.upper() for x in ["TOPLAM", "KDV", "TCKN", "ADRESI", "ALISVERIS POSETI", "POSET"]):
            # Filter out unit price lines (e.g., "0.440 KG x 89.95 TL/KG")
            if "TL/KG" in full_name.upper() or re.search(r"\d+[\.,]\d+\s*[xX]", full_name):
                i += 1
                continue
                
            item = {"name": full_name, "price": price_val}
            if weight: item["weight"] = weight
            data["items"].append(item)
            
        i += 1

    return data

if __name__ == "__main__":
    # Test with dummy data
    test_text = ["MIGROS", "TARIH:21/01/2026", "ELMA", "*10,50", "TOPLAM", "*10,50"]
    print(json.dumps(parse_receipt_text(test_text), indent=4))
