from openpyxl import Workbook

OUT_ART = 'data/input/DEMO_Cross_Reference_Bestand_Artikelen.xlsx'
OUT_VAL = 'data/input/DEMO_Cross_Reference_Bestand_Gevalideerd.xlsx'


def create_artikelen():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Sheet1'
    ws.append([
        'Ons Artikelnummer',
        'Originele Omschrijving',
        'Gestandaardiseerde Omschrijving',
        'OEM Artikelnummer',
        'OEM Omschrijving',
    ])
    ws.append(['DEMO-001', ' LiYCY 2x0.34mm2 Lapp 0034502 grs ', '', '', ''])
    ws.append(['DEMO-002', ' Helu JZ-500 4G1.5 art 53474 ', '', '', ''])
    ws.append(['DEMO-003', ' Molex housing 90119-2110 black ', '', '', ''])
    ws.append(['DEMO-004', ' Cable UL1015 1x0.75 brown ', '', '', ''])
    wb.save(OUT_ART)


def create_gevalideerd():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Sheet1'
    ws.append([
        'Ons Artikelnummer',
        'Originele Omschrijving',
        'Gestandaardiseerde Omschrijving',
        'OEM Artikelnummer',
        'OEM Omschrijving',
        'Dubbel_OEM',
        'Verdachte_Match',
        'Match_Betrouwbaarheid',
    ])
    ws.append(['DEMO-001', ' LiYCY 2x0.34mm2 Lapp 0034502 grs ', 'LIYCY 2X0.34MM2 LAPP 0034502 GRIJS', '0034502', '', False, False, 'Hoog'])
    ws.append(['DEMO-002', ' Helu JZ-500 4G1.5 art 53474 ', 'HELU JZ-500 4G1.5 ART 53474', '53474', '', False, False, 'Hoog'])
    ws.append(['DEMO-003', ' Molex housing 90119-2110 black ', 'MOLEX HOUSING 90119-2110 BLACK', '', '', False, False, 'Niet gevonden'])
    ws.append(['DEMO-004', ' Cable UL1015 1x0.75 brown ', 'CABLE UL1015 1X0.75 BROWN', '', '', False, False, 'Niet gevonden'])
    wb.save(OUT_VAL)


def main():
    create_artikelen()
    create_gevalideerd()
    print('Demo files created:')
    print('-', OUT_ART)
    print('-', OUT_VAL)


if __name__ == '__main__':
    main()
