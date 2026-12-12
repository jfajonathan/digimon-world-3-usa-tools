import re, sys
data = open(sys.argv[1], "rb").read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
print("user bytes", len(user))
for word in sys.argv[2:]:
    hits = [m.start() for m in re.finditer(re.escape(word.encode()), user, re.I)]
    print(f"== {word}: {len(hits)} hits")
    for h in hits[:12]:
        s = user[max(h - 40, 0):h + 70]
        print(f"  {h:#09x} lba {h // 2048:6d}  {re.sub(rb'[^ -~]', b'.', s).decode()}")
