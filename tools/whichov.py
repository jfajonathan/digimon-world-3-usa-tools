import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc

disc = Disc(sys.argv[1])
ram = open(sys.argv[2], "rb").read()
names = {"CARDGAME": (483, 141404), "CNTY_SEL": (553, 5956), "FIELDSTG": (556, 100168), "FIGHTSTG": (605, 135352),
         "SDIGIEDT": (672, 13580), "SMDLDATA": (686, 33980), "STAGSLCT": (709, 19188), "STDGNAME": (764, 24384),
         "STGDGLAB": (802, 53644), "STGMCARD": (829, 23356), "STGTRAIN": (841, 41928), "STITSHOP": (862, 41916),
         "STPLNMET": (883, 27708), "STSTATUS": (897, 99780), "WFIGHTMN": (946, 20600), "WFIGHTTS": (957, 14588),
         "STFGTREP": (789, 25932), "STDWTITL": (776, 25364), "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020)}
for n, (lba, size) in names.items():
    f = disc.read(lba, size)
    for base in (0x80082448,):
        seg = ram[base - 0x80000000: base - 0x80000000 + len(f)]
        same = sum(a == b for a, b in zip(f, seg))
        print(f"{n:9s} lba {lba:4d} size {size:6d}: {100 * same / len(f):5.1f}% of bytes equal in RAM")
