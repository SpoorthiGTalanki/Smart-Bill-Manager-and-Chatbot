import re

def parse_online_order_details(text):
    order_id = None
    shipment_address = None

    # Order ID (as before)
    order_match = re.search(r'Order Number\s*[:\-]?\s*([0-9\-]+)', text, re.IGNORECASE)
    if order_match:
        order_id = order_match.group(1).strip()

    # Shipment address: extract lines after "SHIP TO:" until the next header or a blank line
    ship_to_block = None
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if line.strip().upper().startswith("SHIP TO"):
            # grab next lines until "Order", "Place", "Invoice", or blank line
            block = []
            for follow in lines[i+1:]:
                follow_strip = follow.strip()
                if follow_strip == "" or \
                    follow_strip.lower().startswith("order") or \
                    follow_strip.lower().startswith("invoice") or \
                    follow_strip.lower().startswith("place"):
                    break
                block.append(follow_strip)
            if block:
                ship_to_block = block
            break
    if ship_to_block:
        shipment_address = ', '.join(ship_to_block)

    return order_id, shipment_address


def parse_bill_text(text):
    """Parse the bill text to extract amount, currency, and subscription/bill type."""

    # Remove commas for easier matching
    text_clean = text.replace(",", "")

    # Extract amount - look for Rupees, ₹, INR, "Amt", etc. + numbers with 2 decimal places only
    amount_patterns = [
    r'^\s*Total\s*[:\-]?\s*Rs\.?[\s]*([\d]+\.\d{2})',                  # Start-of-line "Total Rs.xxx.xx"
    r'^\s*Total\s*[:\-]?\s*([\d]+\.\d{2})',                            # Start-of-line "Total: xxx.xx"
    r'Total\b(?!\s*Tax).*?Rs\.?[\s]*([\d]+\.\d{2})',                   # "Total" not followed by "Tax"
    r'Total\b(?!\s*Tax).*?[:\-]?\s*([\d]+\.\d{2})',                    # "Total" not followed by "Tax"
    r'Rs\.?[\s]*([\d]+\.\d{2})',                                       # fallback: all Rs.xxx.xx patterns
    r'(?:Rs\.?|INR|Amt|₹|Net\s*Payable|Amount|Grand\s*Total)\s*[:\-]?\s*([\d.]+)',
    r'([\d.]+)\s*(?:Rs\.?|INR|₹)'
]

    amount = None
    for pattern in amount_patterns:
        matches = re.findall(pattern, text_clean, re.IGNORECASE)
        valid_amounts = []
        for m in matches:
            try:
                val = float(m)
                if 0 < val < 100000:  # sanity filter
                    valid_amounts.append(val)
            except:
                continue
        if valid_amounts:
            amount = max(valid_amounts)
            break
    if amount is None:
        amount = 0.00

    # Extract currency (basic detection)
    currency = "INR"
    if re.search(r'US Dollar|USD|\$', text, re.IGNORECASE):
        currency = "USD"
    elif re.search(r'Euro|EUR|€', text, re.IGNORECASE):
        currency = "EUR"

    # Detect bill type or subscription
    subscription = "Unknown"

        # Try to extract item/product name from the Description section
    item_name = None
    # Match recognizable product description from text using keywords or table pattern
    desc_pattern = re.search(r'Description\s*[\n:]*([^\n]+)', text, re.IGNORECASE)
    if desc_pattern:
        item_name = desc_pattern.group(1).strip()
    else:
        # Fallback: match first occurrence of major item words (kurti, rack, etc.)
        keywords = ["kurti", "kitchen storage rack", "rack", "cookware", "shirt", "jeans", "top", "monitor", "phone"]
        for kw in keywords:
            match = re.search(r'{}\w*'.format(kw), text.lower())
            if match:
                item_name = match.group(0).title()
                break

    # Fallback name if nothing found
    if not item_name:
        item_name = "Shopping Invoice"

    # Add more categories as needed
    bill_types = [
        ("electricity", "Electricity"),
        ("water", "Water"),
        ("internet", "Internet"),
        ("gas", "Gas"),
        ("mobile", "Mobile"),
        ("tv", "TV"),
        ("current", "Current"),
        ("supermart", "Supermart"),
        ("super mart", "Supermart"),
        ("supermarket", "Supermart"),
        ("d-mart", "Supermart"),
        ("dmart", "Supermart"),
        ("avenue supermarts", "Supermart"),
        ("receipt", "Shopping"),
        ("mall","Mall"),
        ("order number","Online order")
    ]
    
    lower_text = text.lower()
    for keyword, label in bill_types:
        if keyword in lower_text:
            subscription = label
            break

    # Extra feature: if recognized as supermarket, print a special message
    if subscription == "Supermart":
        print("This bill is related to a supermarket.")
    
    order_id, shipment_address = None, None
    if subscription.lower() == "online order":
        order_id, shipment_address = parse_online_order_details(text)

    return amount, currency, subscription,order_id, shipment_address
