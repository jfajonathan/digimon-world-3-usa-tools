"""Builds one PPF per mod from the original image.

usage: python build_ppfs.py usa|eu "original.bin" "output_dir" ["Mod name"]

For each mod it patches a temporary copy of the original, writes the PPF, checks (original + PPF == patched copy) and
deletes the copy. Output: output_dir/<Mod name>/<original file name>.ppf, so the file already has the name DuckStation
wants (same base name as the .bin); copy it next to the disc. Only one PPF can be active per disc.

Mods: XP Share (x3, full DVEXP), No DVEXP Penalty, Fast Travel (USA only: without the server switch),
Fast Travel + Servers (Square switches server), Evo Swap (R1/L1 on "Choose digivolve"), and All Mods (all of them in
one PPF; the one to use when you want everything).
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
    def chain(steps):                                        # each step is f(src, dst); intermediates are deleted
        def f(src, dst):
            cur = src
            for i, step in enumerate(steps):
                out = dst if i == len(steps) - 1 else f"{dst}.step{i}"
                step(cur, out)
                if cur != src:
                    os.remove(cur)
                cur = out
        return f

    xp = lambda s, d: run_script("patch_xp_share.py", s, d, "3")
    dv = lambda s, d: run_script("patch_dvexp_penalty.py", s, d)
    ft = lambda s, d: run_script("patch_fast_travel.py", s, d)
    ev = lambda s, d: run_script("patch_evo_swap.py", s, d)
    extend = lambda s, d: run_script("patch_extend_status.py", s, d)
    return {"XP Share": xp, "No DVEXP Penalty": dv, "Fast Travel": ft, "Fast Travel + Servers": servers,
            "Evo Swap": ev, "All Mods": chain([xp, dv, extend, ft, ev])}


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
    def npcs(src, dst):
        run_script("patch_gym_npcs.py", src, dst)

    def training(src, dst):
        run_script("patch_gym_training.py", src, dst)

    def everything(src, dst):
        steps = [dst + f".step{i}" for i in (1, 2, 3, 4, 5)]
        europe.xp_share(src, steps[0])
        for fn, a, b in ((via(europe.DV), steps[0], steps[1]), (via(europe.FT), steps[1], steps[2]),
                         (via(europe.EV), steps[2], steps[3]), (npcs, steps[3], steps[4]), (training, steps[4], dst)):
            fn(a, b)
        for s in steps:
            os.remove(s)

    return {"XP Share": europe.xp_share,
            "No DVEXP Penalty": via(europe.DV),
            "Fast Travel + Servers": via(europe.FT),       # the European build always includes the Square toggle
            "Evo Swap": via(europe.EV),
            "Gym NPCs": npcs,                              # European version only
            "Gym Training": training,                      # European version only
            "All Mods": everything}


def main():
    region, src, out = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    mods = {"usa": usa_mods, "eu": eu_mods}[region]()
    if len(sys.argv) > 4:                                    # optional: only this mod, e.g. "All Mods"
        mods = {sys.argv[4]: mods[sys.argv[4]]}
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
