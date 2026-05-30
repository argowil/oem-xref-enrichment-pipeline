import csv
import re
from collections import Counter
from pathlib import Path

import openpyxl
from openpyxl import Workbook

IN_ART = 'data/input/Cross_Reference_Bestand_Artikelen.xlsx'
IN_VAL = 'data/input/Cross_Reference_Bestand_Gevalideerd.xlsx'
DEMO_IN_ART = 'data/input/DEMO_Cross_Reference_Bestand_Artikelen.xlsx'
DEMO_IN_VAL = 'data/input/DEMO_Cross_Reference_Bestand_Gevalideerd.xlsx'
OUT_MAIN = 'data/output/Cross_Reference_OEM_Analyse_V2.xlsx'
OUT_EXT = 'data/output/Cross_Reference_OEM_Analyse_V2_Uitgebreid.xlsx'
OUT_SUMMARY = 'data/output/reports/Cross_Reference_OEM_Analyse_V2_Samenvatting.txt'

EXCLUDE = {'47100', '43650', '1015', '1007', '1569', '2464', '1061'}
NORM_MAP = {
    r'\bGRS\b': 'GRIJS',
    r'\bZT\b': 'ZWART',
}

LAPP_HINTS = ('LAPP', 'UNITRONIC', 'UNITR', 'OLFLEX', 'ETHERLINE', 'SKINTOP', 'SKINDICHT', 'EPIC', 'HITRONIC')
HELU_HINTS = ('HELU', 'HELUKABEL', 'HELUTHERM')
CONN_HINTS = ('MOLEX', 'TE', 'TYCO', 'AMP', 'JST', 'CONNECTOR', 'CONTACT')


def standardize(text):
    s = '' if text is None else str(text)
    s = s.strip().upper()
    s = re.sub(r'\s+', ' ', s)
    for p, r in NORM_MAP.items():
        s = re.sub(p, r, s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def valid_candidate(num):
    n = num.strip()
    if not n:
        return False
    pure = re.sub(r'\D', '', n)
    if not pure:
        return False
    if pure in EXCLUDE:
        return False
    if pure.lstrip('0') in EXCLUDE:
        return False
    return True


def has_any(std, hints):
    return any(h in std for h in hints)


def extract_rule_based(std):
    m = re.search(r'\b(90119-\d{4})\b', std)
    if m:
        return m.group(1), ('Hoog' if has_any(std, CONN_HINTS) else 'Medium'), 'RULE_MOLEX_90119'

    m = re.search(r'\b(\d{5}-\d{4})\b', std)
    if m and valid_candidate(m.group(1)):
        return m.group(1), ('Hoog' if has_any(std, CONN_HINTS) else 'Medium'), 'RULE_CONN_DASH'

    m = re.search(r'\b(\d{10})\b', std)
    if m and has_any(std, CONN_HINTS) and valid_candidate(m.group(1)):
        return m.group(1), 'Hoog', 'RULE_CONN_10D'

    m = re.search(r'(?<!\d)((?:00|01)\d{5,6})(?!\d)', std)
    if m and valid_candidate(m.group(1)):
        if has_any(std, LAPP_HINTS):
            return m.group(1), 'Hoog', 'RULE_LAPP_00_01'
        return m.group(1), 'Medium', 'RULE_GEN_00_01'

    if has_any(std, LAPP_HINTS):
        cands = re.findall(r'(?<!\d)(\d{7,8})(?!\d)', std)
        cands = [c for c in cands if valid_candidate(c)]
        if cands:
            return cands[-1], 'Hoog', 'RULE_LAPP_FAMILY'

    if has_any(std, HELU_HINTS):
        cands = re.findall(r'(?<!\d)(\d{5,6})(?!\d)', std)
        cands = [c for c in cands if valid_candidate(c)]
        if cands:
            return cands[-1], 'Hoog', 'RULE_HELU_5_6'

    cands = re.findall(r'\(\s*(\d{5,8})\s*\)', std)
    cands = [c for c in cands if valid_candidate(c)]
    if cands:
        return cands[-1], 'Medium', 'RULE_PAREN'

    m = re.search(r'(?<!\d)(\d{5,8})\s*$', std)
    if m and valid_candidate(m.group(1)):
        return m.group(1), 'Medium', 'RULE_END'

    cands = re.findall(r'(?<!\d)(\d{5,8})(?!\d)', std)
    cands = [c for c in cands if valid_candidate(c)]
    if cands:
        return cands[-1], 'Laag', 'RULE_ANY'

    return '', 'Laag', 'NONE'


def resolve_input_path(primary, demo):
    if Path(primary).exists():
        return primary
    if Path(demo).exists():
        return demo
    raise FileNotFoundError(f'Missing both input files: {primary} and {demo}')


def main():
    input_art = resolve_input_path(IN_ART, DEMO_IN_ART)
    input_val = resolve_input_path(IN_VAL, DEMO_IN_VAL)

    wb_art = openpyxl.load_workbook(input_art, read_only=True, data_only=True)
    ws_art = wb_art[wb_art.sheetnames[0]]
    wb_val = openpyxl.load_workbook(input_val, read_only=True, data_only=True)
    ws_val = wb_val[wb_val.sheetnames[0]]

    h_art = [str(c) if c is not None else '' for c in next(ws_art.iter_rows(min_row=1, max_row=1, values_only=True))]
    h_val = [str(c) if c is not None else '' for c in next(ws_val.iter_rows(min_row=1, max_row=1, values_only=True))]

    idx_orig_art = h_art.index('Originele Omschrijving')
    idx_oem_val = h_val.index('OEM Artikelnummer')

    out_main = Workbook()
    ws_main = out_main.active
    ws_main.title = 'OEM_Analyse_V2'
    ws_main.append(['Originele Omschrijving', 'Gestandaardiseerde Omschrijving', 'OEM Artikelnummer', 'Betrouwbaarheid'])

    out_ext = Workbook()
    ws_ext = out_ext.active
    ws_ext.title = 'OEM_Analyse_V2_Uitgebreid'
    ws_ext.append(['Originele Omschrijving', 'Gestandaardiseerde Omschrijving', 'OEM Artikelnummer', 'Betrouwbaarheid', 'Bron'])

    counter = Counter()
    rule_hits = Counter()
    filled = 0

    rows_art = ws_art.iter_rows(min_row=2, values_only=True)
    rows_val = ws_val.iter_rows(min_row=2, values_only=True)

    for ra, rv in zip(rows_art, rows_val):
        orig = ra[idx_orig_art] if idx_orig_art < len(ra) else ''
        std = standardize(orig)

        val_oem = rv[idx_oem_val] if idx_oem_val < len(rv) else ''
        if val_oem not in (None, ''):
            oem = str(val_oem).strip()
            conf = 'Hoog'
            source = 'GEVALIDEERD:GEVALIDEERD'
            rule = 'GEVALIDEERD'
        else:
            oem, conf, rule = extract_rule_based(std)
            source = 'RULE_ENGINE:' + rule

        if not oem:
            conf = 'Laag'

        ws_main.append([orig, std, oem, conf])
        ws_ext.append([orig, std, oem, conf, source])

        counter[conf] += 1
        if oem:
            filled += 1
        rule_hits[rule] += 1

    out_main.save(OUT_MAIN)
    out_ext.save(OUT_EXT)

    unresolved_tokens = []
    seen = set()
    for r in ws_ext.iter_rows(min_row=2, values_only=True):
        std = r[1] or ''
        oem = r[2] or ''
        if oem:
            continue
        if not has_any(std, CONN_HINTS):
            continue
        cands = re.findall(r'(?<!\d)(\d{5}-\d{4}|\d{6,10})(?!\d)', std)
        for c in cands:
            if valid_candidate(c) and c not in seen:
                seen.add(c)
                unresolved_tokens.append(c)

    with open('data/output/external-lookups/Molex_CrossRef_Batch_001.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['part_number'])
        for token in unresolved_tokens[:100]:
            w.writerow([token])

    with open('data/output/external-lookups/Digikey_PartLookup_Input.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['query_part', 'manufacturer_hint', 'description_snippet'])
        for token in unresolved_tokens:
            w.writerow([token, '', ''])

    with open(OUT_SUMMARY, 'w', encoding='utf-8') as f:
        f.write('Summary\n')
        f.write('=======================\n')
        f.write(f'Total rows: {sum(counter.values())}\n')
        f.write(f'Rows with OEM: {filled}\n')
        f.write('Confidence:\n')
        for k in ('Hoog', 'Medium', 'Laag'):
            f.write(f' - {k}: {counter.get(k, 0)}\n')
        f.write('Rule hits:\n')
        for k, v in rule_hits.most_common():
            f.write(f' - {k}: {v}\n')

    print('Done')


if __name__ == '__main__':
    main()
