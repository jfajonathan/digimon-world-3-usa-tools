"""All the mods for Digimon World 3 (USA, SLUS-01436) in one command.

usage: python usa.py "original.bin" "output.bin"

Applies, in order: XP share (x3, full DVEXP), no skill-EXP penalties, status screen moved to the free DUMMY area,
fast travel with the Square server toggle, equipped-digivolution swap. Same result as running each script by hand.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    assert src != dst, "output must differ from the input"
    steps = [("patch_xp_share.py", ["3"]), ("patch_dvexp_penalty.py", []), ("patch_extend_status.py", []),
             ("patch_fast_travel.py", []), ("patch_evo_swap.py", [])]
    cur, tmp = src, []
    for i, (script, extra) in enumerate(steps):
        out = dst if i == len(steps) - 1 else dst + f".step{i}"
        subprocess.run([sys.executable, os.path.join(HERE, script), cur, out] + extra, check=True)
        if out != dst:
            tmp.append(out)
        cur = out
    for t in tmp:
        os.remove(t)


if __name__ == "__main__":
    main()
