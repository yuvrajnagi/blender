"""Add the Moldova template and native launcher to the official Windows ZIP."""
from argparse import ArgumentParser
import hashlib
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
TEMPLATE = Path("startup/bl_app_templates_system/Moldova")
THEME = Path("presets/interface_theme/Moldova.xml")
BASE_CHECKSUM = "282b9bfc14065d6341c0d70d83992f80bde09d99e0099bff260c94bbec93803d"


def package(base, launcher, output):
    with base.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != BASE_CHECKSUM:
            raise ValueError("The Blender 4.5.17 Windows x64 archive failed its checksum")
    if output.exists():
        raise FileExistsError(output)
    with ZipFile(base) as archive:
        binary, = (name for name in archive.namelist() if name.endswith("/blender.exe"))
    folder = Path(binary).parent
    scripts = folder / "4.5/scripts"
    tools = ROOT / "tools/moldova"

    temporary = output.with_suffix(".incomplete")
    try:
        shutil.copyfile(base, temporary)
        with ZipFile(temporary, "a", compression=ZIP_DEFLATED) as archive:
            archive.write(launcher, (folder / "Moldova.exe").as_posix())
            archive.write(tools / "README.txt", (folder / "START HERE.txt").as_posix())
            archive.write(SCRIPTS / THEME, (scripts / THEME).as_posix())
            archive.write(ROOT / "COPYING", (folder / "Moldova-COPYING").as_posix())
            for entry in (SCRIPTS / TEMPLATE).iterdir():
                if entry.is_file():
                    archive.write(entry, (scripts / TEMPLATE / entry.name).as_posix())
            for entry in ("launcher.c", "launcher.rc", "moldova.ico", "make_startup.py",
                          "make_assets.py", "make_splash.py", "package_windows.py"):
                archive.write(tools / entry, (folder / "Moldova source" / entry).as_posix())
        temporary.rename(output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("launcher", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.base, args.launcher, args.output)
