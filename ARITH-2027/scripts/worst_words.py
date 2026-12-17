"""Preserve both operand bit patterns at every reported maximal absolute error.
The round-trip domain of the decimal accelerator output is binary32."""
from pathlib import Path
import struct,csv
from fractions import Fraction
R=Path('results')
def extract():
    for family,files in [('primary',[R/f'{s}_full.csv' for s in ('paper','paper2','paper3')]),
             ('p23',sorted((R/'p23').glob('matched_full_*.csv'))),('p24',sorted((R/'p24').glob('matched_full_*.csv')))]:
        for path in files:
            with path.open(encoding='utf8') as f:
                for row in csv.DictReader(f):
                    assert row['coverage']=='full' and int(row['num'])==8192**2
                    lo=struct.pack('>f',float(row['worst_out']))
                    hi=struct.pack('>d',float(row['worst_ref']))
                    value=struct.unpack('>f',lo)[0];reference=struct.unpack('>d',hi)[0]
                    exact=abs(Fraction(value)-Fraction(reference))
                    assert float(exact)==float(row['max_abs']),(path,row['name'])
                    yield dict(family=family,file=path.as_posix(),seed=row['seed'],name=row['name'],
                        reference=row['reference'],i=row['worst_i'],j=row['worst_j'],sha=row['sha'],binary32=lo.hex(),
                        binary64=hi.hex(),out_b32_promoted=value,ref_b64=reference,abs_error=float(exact),
                        error_numerator=exact.numerator,error_denominator=exact.denominator)
if __name__=='__main__':
    data=list(extract())
    assert len(data)==(47+24+27)*3
    with (R/'worst_exact.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader();w.writerows(data)
    print('PASS. Reconstructed',len(data),'maximal errors from integer ratios.')
