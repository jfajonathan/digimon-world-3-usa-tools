import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc
d = Disc(sys.argv[1])
files = {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STAGSLCT": (709, 19188),
         "STPLNMET": (883, 27708), "CNTY_SEL": (553, 5956), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928),
         "FIGHTSTG": (605, 135352), "STFGTREP": (789, 25932), "WFIGHTMN": (946, 20600), "STGMCARD": (829, 23356),
         "CARDGAME": (483, 141404), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364), "WFIGHTTS": (957, 14588)}
for n, (lba, size) in files.items():
    b = d.read(lba, 8)
    print(f"{n:9s} first halfword {struct.unpack_from('<H', b)[0]:#06x}  first word {struct.unpack_from('<I', b)[0]:#010x}")
