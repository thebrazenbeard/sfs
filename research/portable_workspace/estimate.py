"""Ordinary application: no knowledge of SFS, SQLite, or logical identities."""
import configparser, decimal, sys
from pathlib import Path

def value(p,key):
    c=configparser.ConfigParser()
    with p.open(encoding='ascii') as f:c.read_file(f)
    return decimal.Decimal(c['job'][key])
if __name__=='__main__':
    p=Path(sys.argv[1]);print(format(value(p/'rate','rate')*value(p/'hours','hours'),'.2f'))
