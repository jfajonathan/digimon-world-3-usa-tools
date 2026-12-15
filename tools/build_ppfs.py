"""Builds one PPF per mod from the original image.

usage: python build_ppfs.py usa|eu "original.bin" "output_dir"

For each mod it patches a temporary copy of the original, writes the PPF, checks (original + PPF == patched copy) and
deletes the copy. Output: output_dir/<Mod name>/<original file name>.ppf, so the file already has the name DuckStation
wants (same base name as the .bin); copy it next to the disc. Only one PPF can be active per disc.

Mods: XP Share (x3, full DVEXP), No DVEXP Penalty, Fast Travel (USA only: without the server switch),
Fast Travel + Servers (Square switches server), Evo Swap (R1/L1 on "Choose digivolve").
European images must be raw .bin (decode .ecm with unecm.py first).
"""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PATCHES = os.path.join(HERE, "..", "patches")
sys.path.insert(0, HERE)
sys.path.insert(0, PATCHES)
import make_ppf


def run_script(name, src, dst, *extra):
    subprocess.run([sys.executable, os.path.join(PATCHES, name), src, dst, *extra], check=True,
                   stdout=subprocess.DEVNULL)


def usa_mods():
    def servers(src, dst):                                   # status screen moved to DUMMY, then fast travel with Square
        mid = dst + ".mid"
        run_script("patch_extend_status.py", src, mid)
        run_script("patch_fast_travel.py", mid, dst)
        os.remove(mid)
    return {"XP Share": lambda s, d: run_script("patch_xp_share.py", s, d, "3"),
            "No DVEXP Penalty": lambda s, d: run_script("patch_dvexp_penalty.py", s, d),
            "Fast Travel": lambda s, d: run_script("patch_fast_travel.py", s, d),
            "Fast Travel + Servers": servers,
            "Evo Swap": lambda s, d: run_script("patch_evo_swap.py", s, d)}


def eu_mods():
    import europe
    europe.apply()

    def via(module):
        def f(src, dst):
            argv, sys.argv = sys.argv, [module.__file__, src, dst]
            try:
                module.main()
            finally:
                sys.argv = argv
        return f
    return {"XP Share": europe.xp_share,
            "No DVEXP Penalty": via(europe.DV),
            "Fast Travel + Servers": via(europe.FT),       # the European build always includes the Square toggle
            "Evo Swap": via(europe.EV)}


def main():
    region, src, out = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    mods = {"usa": usa_mods, "eu": eu_mods}[region]()
    stem = os.path.splitext(os.path.basename(src))[0]
    for name, build in mods.items():
        folder = os.path.join(out, name)
        os.makedirs(folder, exist_ok=True)
        ppf = os.path.join(folder, stem + ".ppf")
        with tempfile.TemporaryDirectory(dir=os.path.dirname(src)) as tmp:
            patched = os.path.join(tmp, "patched.bin")
            build(src, patched)
            make_ppf.write_ppf(src, patched, ppf, f"{name} ({region.upper()})")
            assert make_ppf.check(src, patched, ppf), f"{name}: PPF does not reproduce the patched image"


if __name__ == "__main__":
    main()
