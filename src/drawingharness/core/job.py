"""Publishing the drawings of a project in the job folder that the coordinator gives on every call.

The harness never stores where the job lives. Each DXF sheet of the last run is copied to the drawings folder of the
job (its name follows the language), with a PDF and a PNG plotted from it when ezdxf is installed, and a DWG saved by
the AutoCAD core console when it is installed; without them only the DXF goes and a warning says so. The file name of
each sheet may be given by the project (``job.names``: sheet code -> file name), as the client names its drawings.
"""
import glob
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

WORDS = Path(__file__).parent / "delivery"
SHEET_SUFFIX = ".dxf"


def drawings_folder(job, language):
    words = json.loads((WORDS / f"job.{language}.json").read_text(encoding="utf-8"))
    return Path(job) / words["drawings"]


def sheets(build_directory):
    """Every DXF sheet that a module of the last run wrote, in name order."""
    return sorted(Path(build_directory).glob(f"*/assets/*{SHEET_SUFFIX}"), key=lambda p: p.name)


ACCORE_VARIABLE = "DRAWINGHARNESS_ACCORECONSOLE"  # path of accoreconsole.exe, when it is not in the usual folder
ACCORE_PATTERN = "C:/Program Files/Autodesk/AutoCAD */accoreconsole.exe"


def publish(build_directory, job, language, plot=None, names=None, save_dwg=None):
    """Copy the sheets to the job; returns (written paths, warnings)."""
    names = names or {}
    target = drawings_folder(job, language)
    if not Path(job).is_dir():
        raise FileNotFoundError(f"the job folder {job} does not exist: create it with the layout first")
    target.mkdir(parents=True, exist_ok=True)
    plot = plot if plot is not None else _plotter()
    written, warnings = [], []
    for sheet in sheets(build_directory):
        copy = target / (names.get(sheet.stem, sheet.stem) + SHEET_SUFFIX)
        shutil.copyfile(sheet, copy)
        written.append(copy)
        if plot is None:
            continue
        try:
            written.extend(plot(copy))
        except Exception as error:  # a sheet the plotter cannot read keeps its DXF and is reported
            warnings.append(f"{sheet.name}: no PDF ({error})")
    if plot is None and written:
        warnings.append("ezdxf is not installed: only the DXF sheets were published, without PDF or PNG")
    save_dwg = save_dwg if save_dwg is not None else _dwg_saver()
    if save_dwg is None:
        warnings.append("the AutoCAD core console was not found: the sheets were published without DWG")
        return written, warnings
    for copy in [p for p in written if p.suffix == SHEET_SUFFIX]:
        try:
            written.append(save_dwg(copy))
        except Exception as error:
            warnings.append(f"{copy.name}: no DWG ({error})")
    return written, warnings


def _accore():
    given = os.environ.get(ACCORE_VARIABLE)
    if given:
        return given if Path(given).is_file() else None
    found = sorted(glob.glob(ACCORE_PATTERN))
    return found[-1] if found else None


def _dwg_saver():
    console = _accore()
    return (lambda dxf: _save_dwg(console, dxf)) if console else None


def _save_dwg(console, dxf_path):
    """Save the DXF as a DWG (2018 format) beside it, after purging unused blocks, layers and styles."""
    dwg = dxf_path.with_suffix(".dwg")
    if dwg.exists():
        dwg.unlink()  # the console would ask whether to replace it and stop
    purge = "_.-PURGE\n_A\n*\n_N\n" * 3 + "_.-PURGE\n_R\n*\n_N\n_.AUDIT\n_Y\n"
    with tempfile.NamedTemporaryFile("w", suffix=".scr", delete=False, encoding="cp1252") as script:
        script.write(f'FILEDIA\n0\n{purge}_.SAVEAS\n2018\n"{dwg}"\n_.QUIT\n_Y\n')
    try:
        subprocess.run([console, "/i", str(dxf_path), "/s", script.name, "/l", "en-US"], capture_output=True, timeout=600)
    finally:
        os.unlink(script.name)
    if not dwg.is_file():
        raise RuntimeError("the AutoCAD core console did not write it")
    return dwg


def _plotter():
    try:
        import ezdxf  # noqa: F401  optional: plotting needs it, the harness does not
    except ImportError:
        return None
    return _plot


def _plot(dxf_path):
    import ezdxf
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    document = ezdxf.readfile(dxf_path)
    figure = plt.figure(figsize=(16.54, 11.69))  # A3 landscape, the sheet is fitted inside
    axes = figure.add_axes([0, 0, 1, 1])
    paper = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK)
    Frontend(RenderContext(document), MatplotlibBackend(axes), config=paper).draw_layout(document.modelspace(), finalize=True)
    pdf, png = dxf_path.with_suffix(".pdf"), dxf_path.with_suffix(".png")
    figure.savefig(pdf)
    figure.savefig(png, dpi=150)
    plt.close(figure)
    return [pdf, png]
