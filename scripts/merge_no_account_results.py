import csv

import openpyxl

IN_MAIN = 'data/output/Cross_Reference_OEM_Analyse_V2_Uitgebreid.xlsx'
IN_ENR = 'data/output/external-lookups/NoAccount_Enrichment_Result.csv'
OUT = 'data/output/Cross_Reference_OEM_Analyse_V3_NoAccount.xlsx'


def main():
    emap = {}
    with open(IN_ENR, encoding='utf-8') as f:
        r = csv.DictReader(f)
        for row in r:
            q = (row.get('query_part') or '').strip()
            if q:
                emap[q] = row

    wb = openpyxl.load_workbook(IN_MAIN)
    ws = wb[wb.sheetnames[0]]

    headers = [c.value for c in ws[1]]
    idx_std = headers.index('Gestandaardiseerde Omschrijving') + 1
    idx_oem = headers.index('OEM Artikelnummer') + 1
    idx_conf = headers.index('Betrouwbaarheid') + 1
    idx_bron = headers.index('Bron') + 1

    updated = 0
    for row in range(2, ws.max_row + 1):
        oem = ws.cell(row=row, column=idx_oem).value
        if oem not in (None, ''):
            continue

        std = str(ws.cell(row=row, column=idx_std).value or '')

        hit = None
        for q, v in emap.items():
            if q and q in std:
                hit = v
                break

        if not hit:
            continue

        ws.cell(row=row, column=idx_oem).value = hit.get('oem_candidate') or ''
        ws.cell(row=row, column=idx_conf).value = 'Medium'
        ws.cell(row=row, column=idx_bron).value = f"NO_ACCOUNT_WEB:{hit.get('bron', '')}"
        updated += 1

    wb.save(OUT)
    print('saved', OUT, 'updated', updated)


if __name__ == '__main__':
    main()
