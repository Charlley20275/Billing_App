def calculate_from_items(raw_items):
    """
    Calculates exact GST breakdown from user-specified item quantities and rates.
    raw_items is a list of dicts: [{'description': str, 'qty': float, 'rate': float}, ...]
    """
    items = []
    total_before_tax = 0.0
    
    for idx, item in enumerate(raw_items, 1):
        desc = item.get('description', f'Good {idx}')
        qty = float(item.get('qty', 0.0))
        rate = float(item.get('rate', 0.0))
        val = round(qty * rate, 2)
        total_before_tax += val
        
        items.append({
            'sr_no': idx,
            'description': desc,
            'hsn_sac': item.get('hsn_sac', ''),
            'qty': qty,
            'rate': rate,
            'discount': item.get('discount', ''),
            'taxable_value': val
        })
        
    total_before_tax = round(total_before_tax, 2)
    
    cgst_amount = round(total_before_tax * 0.025, 2)
    sgst_amount = round(total_before_tax * 0.025, 2)
    igst_amount = 0.00
    
    taxable_sum = round(total_before_tax + cgst_amount + sgst_amount, 2)
    
    # Nearest integer round off or standard float round off
    rounded_net = round(taxable_sum)
    round_off = round(rounded_net - taxable_sum, 2)
    net_after_tax = round(taxable_sum + round_off, 2)
    
    summary = {
        'total_before_tax': total_before_tax,
        'cgst_amount': cgst_amount,
        'sgst_amount': sgst_amount,
        'igst_amount': igst_amount,
        'taxable_amount': taxable_sum,
        'round_off': round_off,
        'net_after_tax': net_after_tax
    }
    
    return items, summary


def calculate_reverse_quantity(target_net_amount, rate):
    """
    Given a target final bill (e.g. 10,000) and a fixed item rate (e.g. 15.25),
    calculates the exact Quantity required to bring the final total (after GST 5%
    and rounding) as close to the target amount as possible.
    
    Returns: (best_qty, summary)
    """
    if target_net_amount <= 0:
        raise ValueError("Target net amount must be positive.")
    if rate <= 0:
        raise ValueError("Item rate must be positive.")

    # Approximate quantity based on 5% GST (1.05 factor)
    base_qty = (target_net_amount / 1.05) / rate
    best_qty = round(base_qty, 2)
    best_diff = float('inf')
    best_summary = None

    # Search window around base_qty in increments of 0.01 (standard 2-decimal fabric meters)
    start_q = max(0.01, round(base_qty - 2.0, 2))
    end_q = round(base_qty + 2.0, 2)
    steps = int(round((end_q - start_q) / 0.01)) + 1

    for i in range(steps):
        q = round(start_q + i * 0.01, 2)
        _, summary = calculate_from_items([{'description': 'Item', 'qty': q, 'rate': rate}])
        net = summary['net_after_tax']
        diff = abs(net - target_net_amount)
        
        if diff < best_diff:
            best_diff = diff
            best_qty = q
            best_summary = summary
            if diff == 0:
                break

    return best_qty, best_summary


def distribute_target_to_items(target_net_amount, items):
    """
    Distributes target_net_amount across the provided items, keeping their rates FIXED.
    items is a list of dicts: [{'description': str, 'rate': float}, ...]
    Returns list of dicts: [{'description': str, 'qty': float, 'rate': float}, ...]
    """
    if target_net_amount <= 0:
        raise ValueError("Target net amount must be positive.")
    if not items:
        raise ValueError("At least one item is required.")

    n = len(items)
    if n == 1:
        qty, _ = calculate_reverse_quantity(target_net_amount, float(items[0]['rate']))
        return [{
            'description': items[0]['description'],
            'qty': qty,
            'rate': float(items[0]['rate'])
        }]

    target_taxable = target_net_amount / 1.05
    share_taxable = target_taxable / n

    result = []
    accum_val = 0.0

    for i in range(n - 1):
        rate = float(items[i]['rate'])
        qty = max(0.01, round(share_taxable / rate, 2))
        val = round(qty * rate, 2)
        accum_val += val
        result.append({
            'description': items[i]['description'],
            'qty': qty,
            'rate': rate
        })

    # Last item absorbs remainder to match overall target
    last_item = items[-1]
    rate_last = float(last_item['rate'])
    base_qty_last = max(0.01, round((target_taxable - accum_val) / rate_last, 2))
    
    best_q = base_qty_last
    best_diff = float('inf')
    start_q = max(0.01, round(base_qty_last - 2.5, 2))
    end_q = round(base_qty_last + 2.5, 2)
    steps = int(round((end_q - start_q) / 0.01)) + 1

    for k in range(steps):
        q = round(start_q + k * 0.01, 2)
        candidate_items = result + [{
            'description': last_item['description'],
            'qty': q,
            'rate': rate_last
        }]
        _, summary = calculate_from_items(candidate_items)
        net = summary['net_after_tax']
        diff = abs(net - target_net_amount)
        if diff < best_diff:
            best_diff = diff
            best_q = q
            if diff == 0:
                break

    result.append({
        'description': last_item['description'],
        'qty': best_q,
        'rate': rate_last
    })

    return result


def distribute_target_amount(target_net_amount, default_rate=15.25):
    """
    Backward-compatible wrapper: Keeps item rate FIXED at default_rate (15.25).
    """
    from config import GOODS_LIST
    selected_goods = GOODS_LIST[:3] if len(GOODS_LIST) >= 3 else GOODS_LIST
    items = [{'description': g, 'rate': default_rate} for g in selected_goods]
    return distribute_target_to_items(target_net_amount, items)
