import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import pandas as pd

path = r"c:\Users\Can\Desktop\Temiz Ticaret\eTicaret Veri - Kopya\Data.xlsx"
xl = pd.ExcelFile(path)
print('sheets=', xl.sheet_names)
for sheet in xl.sheet_names:
    df = pd.read_excel(xl, sheet_name=sheet)
    print('\n---', sheet, '---')
    print('shape', df.shape)
    print('columns:', list(df.columns))
    print('first rows:')
    print(df.head(5).to_string(index=False))
