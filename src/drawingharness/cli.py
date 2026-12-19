"""Command line interface."""
import argparse
import json
import datetime
import sys
from pathlib import Path

from drawingharness.contracts.envelope import load_envelope
from drawingharness.core.council import DECISIONS, Council
from drawingharness.core.errors import HarnessError, ProjectError, SymbolError
from drawingharness.core.handover import write_handover
from drawingharness.core.language import DEFAULT, LANGUAGES
from drawingharness.core import job as job_folder, questionnaire, scaffold
from drawingharness.core.pipeline import STATUS_FILE, Pipeline
from drawingharness.core.project import add_import
from drawingharness.core.project import DEFAULT_SYSTEM, SYSTEM_TYPES, Project
from drawingharness.core.registry import Registry
from drawingharness.core.schema import infer
from drawingharness.core.services import OfflineTransport
from drawingharness.core.show import SUBJECTS, read as read_subject
from drawingharness.core.simulation import latest_number, refresh, revise, simulate
from drawingharness.core.storage import read_json, read_text, write_json
from drawingharness.knowledge.library import FOLDER as LIBRARY_FOLDER
from drawingharness.knowledge.library import BLOCK_PAGES, Library
from drawingharness.knowledge.standards import Standards
from drawingharness.knowledge.repository import STATUSES, KnowledgeBase
from drawingharness.shared.dxf.checks import background_fills, layouts_without_page_setup, unnamed_anonymous_blocks
from drawingharness.shared.dxf.overlaps import overlapping_texts
from drawingharness.shared.dxf.preview import preview_svg
from drawingharness.shared.symbols import sync as symbol_sync

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KNOWLEDGE = ROOT / "knowledge" / "research.json"
PROFILES = ROOT / "handoffs"
INPUT_SCHEMAS = ROOT / "schemas" / "inputs"
LIBRARY = ROOT / LIBRARY_FOLDER
STANDARDS = ROOT / "knowledge" / "standards"


def _add_library(commands):
    library = commands.add_parser("library", help="private standards and documents the experts learn from")
    library.add_argument("--root", default=str(LIBRARY))
    steps = library.add_subparsers(dest="action")
    done = steps.add_parser("done", help="record that an expert studied a document")
    done.add_argument("document")
    done.add_argument("--by", required=True)
    split = steps.add_parser("split", help="write the text of a document in blocks of pages")
    split.add_argument("document")
    split.add_argument("--pages", type=int, default=BLOCK_PAGES)


def _add_standards(commands):
    standards = commands.add_parser("standards", help="data extracted from published standards")
    steps = standards.add_subparsers(dest="action")
    find = steps.add_parser("search", help="tables whose title or keywords contain every word")
    find.add_argument("words", nargs="+")
    show = steps.add_parser("show", help="print one table as JSON")
    show.add_argument("standard")
    show.add_argument("table")


def _add_council(commands):
    council = commands.add_parser("council", help="debate and decision of the design of a project")
    council.add_argument("project", help="project directory")
    steps = council.add_subparsers(dest="action")
    steps.add_parser("propose", help="record the proposal of the council").add_argument("file")
    decide = steps.add_parser("decide", help="record the decision of the user")
    decide.add_argument("decision", choices=DECISIONS)
    decide.add_argument("--reason", default="")


def _add_questionnaire(commands):
    form = commands.add_parser("questionnaire", help="questions of the council, answered in a form inside the project")
    form.add_argument("project", help="project directory")
    steps = form.add_subparsers(dest="action", required=True)
    steps.add_parser("add", help="record the questions of the council").add_argument("file")
    steps.add_parser("build", help="write the HTML form").add_argument("--lang", default=DEFAULT, choices=sorted(LANGUAGES))
    applying = steps.add_parser("apply", help="copy the saved answers into the inputs")
    applying.add_argument("--answers", help="file with the answers to save first (given by whoever collected them)")
    steps.add_parser("status", help="count the questions still open")


def _add_project_files(commands):
    showing = commands.add_parser("show", help="print, as JSON, what this harness knows about a project (read-only)")
    showing.add_argument("project", help="project directory")
    showing.add_argument("what", choices=SUBJECTS)
    imported = commands.add_parser("import", help="list an envelope from another discipline under the imports of this project")
    imported.add_argument("project", help="project directory")
    imported.add_argument("envelope", help="envelope file to list")
    handoff = commands.add_parser("handoff", help="write the design data requested by another harness")
    handoff.add_argument("project", help="project directory, already run")
    handoff.add_argument("--profile", required=True, help="name of a file in handoffs/")
    new = commands.add_parser("new", help="create a blank project with every datum to be filled in")
    new.add_argument("directory")
    new.add_argument("--from", dest="source", help="existing project whose modules and wording are kept")
    new.add_argument("--system", default=DEFAULT_SYSTEM, choices=SYSTEM_TYPES, help="without --from")


def build_parser():
    parser = argparse.ArgumentParser(prog="drawingharness", description="2D drawing engineering harness")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("modules", help="list the available modules")
    run = commands.add_parser("run", help="run every module of a project")
    run.add_argument("project", help="project directory")
    run.add_argument("--no-figures", action="store_true")
    run.add_argument("--offline", action="store_true", help="use only cached external data")
    run.add_argument("--all", action="store_true", help="calculate every module again, even the unchanged ones")
    run.add_argument("--lang", default=DEFAULT, choices=sorted(LANGUAGES), help="report language")
    run.add_argument("--job", help="job folder given by the coordinator: the DXF sheets (and their PDF) are published in it")
    _add_project_files(commands)
    simulation = commands.add_parser("simulate", help="run the design, in every language, into the next numbered simulation folder")
    simulation.add_argument("project", help="project directory")
    simulation.add_argument("--no-figures", action="store_true")
    simulation.add_argument("--offline", action="store_true", help="use only cached external data")
    simulation.add_argument("--revise", type=int, metavar="NNN",
                            help="run the design again inside this existing simulation instead of creating a new one")
    simulation.add_argument("--reason", default="", help="why the simulation is revised (with --revise)")
    status = commands.add_parser("status", help="tell whether the documents of a project may be issued")
    status.add_argument("project", help="project directory, already run")
    schemas = commands.add_parser("schemas", help="regenerate the input schemas from a project")
    schemas.add_argument("project", help="project directory")
    _add_checks(commands)
    _add_library(commands)
    _add_standards(commands)
    symbols = commands.add_parser("symbols", help="symbol library: the DXF of each symbol is its master drawing")
    symbol_steps = symbols.add_subparsers(dest="action", required=True)
    symbol_steps.add_parser("sync", help="write every SVG and catalogue record again from its DXF").add_argument(
        "--check", action="store_true", help="only list the SVG files that differ from their DXF")
    for add_commands in (_add_council, _add_questionnaire):
        add_commands(commands)
    knowledge = commands.add_parser("knowledge", help="research knowledge base")
    knowledge.add_argument("--file", default=str(DEFAULT_KNOWLEDGE))
    actions = knowledge.add_subparsers(dest="action", required=True)
    actions.add_parser("search").add_argument("query")
    actions.add_parser("list", help="every stored question: read it before researching")
    actions.add_parser("import", help="add a JSON list of research results").add_argument("results")
    add = actions.add_parser("add")
    for name in ("topic", "question", "finding"):
        add.add_argument(f"--{name}", required=True)
    add.add_argument("--status", required=True, choices=STATUSES)
    add.add_argument("--source", action="append", default=[])
    return parser


def _modules(_arguments):
    registry = Registry.discover()
    for module_id in registry.ids():
        manifest = registry.get(module_id)
        print(f"{manifest.id} {manifest.version} - {manifest.title}")


def _run(arguments):
    project = Project.load(arguments.project)
    registry = Registry.discover(*project.plugin_directories)
    transport = OfflineTransport() if arguments.offline else None
    pipeline = Pipeline(project, registry, draw_figures=not arguments.no_figures, transport=transport,
                        report_language=arguments.lang, force=arguments.all)
    for report in pipeline.run():
        state = "unchanged" if report.module_id in pipeline.reused else "calculated"
        print(f"[ok] {report.module_id}: {len(report.envelope.outputs)} outputs ({state})")
        if report.changed:
            print("     changed since last run: " + ", ".join(report.changed))
        for warning in report.warnings:
            print("     WARNING: " + warning)
        for path in report.published:
            print(f"     published: {path}")
    for module_id, reason in pipeline.skipped.items():
        print(f"[skipped] {module_id}: {reason}")
    if arguments.job:
        names = (Project.read_document(project.directory).get("job") or {}).get("names") or {}
        written, warnings = job_folder.publish(project.build_path, arguments.job, arguments.lang, names=names)
        for path in written:
            print(f"     published: {path}")
        for warning in warnings:
            print("     WARNING: " + warning)
    print(f"Build directory: {project.build_path}")


def _show(arguments):
    print(json.dumps(read_subject(arguments.what, arguments.project), ensure_ascii=False, indent=1))


def _import(arguments):
    print("imported" if add_import(arguments.project, arguments.envelope) else "already imported")


def _handoff(arguments):
    project = Project.load(arguments.project)
    print(f"written: {write_handover(project, PROFILES / f'{arguments.profile}.json')}")


def _new(arguments):
    if arguments.source:
        count = scaffold.from_project(arguments.directory, arguments.source)
    else:
        registry = Registry.discover()
        modules = [m for m in registry.ids()
                   if not registry.get(m).systems or arguments.system in registry.get(m).systems]
        count = scaffold.from_schemas(arguments.directory, INPUT_SCHEMAS, modules, arguments.system)
    print(f"created {arguments.directory}: {count} values to fill in, listed in {scaffold.PENDING_FILE}")


def _simulate(arguments):
    project = Project.load(arguments.project)
    registry = Registry.discover(*project.plugin_directories)
    transport = OfflineTransport() if arguments.offline else None
    if arguments.revise:
        done = revise(project, registry, arguments.revise, arguments.reason, not arguments.no_figures, transport)
    else:
        if arguments.reason:
            raise ProjectError("--reason is only used with --revise")
        done = simulate(project, registry, not arguments.no_figures, transport)
    for report in done.reports:
        for warning in report.warnings:
            print(f"WARNING {report.module_id}: {warning}")
    print(f"simulation {done.number:03d} ({done.status['state']}): {done.directory}")


def _record_council(arguments, project, council, number):
    if arguments.action == "propose":
        entry = council.propose(project.system_type, number, read_text(Path(arguments.file)),
                                datetime.date.today().isoformat())
        print(f"proposal {entry['id']} of simulation {number:03d} recorded: waiting for the decision of the user")
        for warning in entry["warnings"]:
            print(f"WARNING: {warning}")
    else:
        entry = council.decide(project.system_type, number, arguments.decision, arguments.reason)
        print(f"proposal {entry['id']} {entry['status']}")
    refresh(project, Registry.discover(), number)


def _council(arguments):
    project = Project.load(arguments.project)
    council, number = Council(project.directory), latest_number(project)
    if arguments.action:
        if not number:
            raise ProjectError("simulate the project before the debate")
        _record_council(arguments, project, council, number)
        return
    print(f"simulation {number:03d}: {council.state(project.system_type, number)}")
    print(f"demands in force: {len(council.demands(project.system_type))}")
    for entry in council.proposals():
        print(f"  {entry['id']} [{entry['status']}] {entry['system_type']}, sim-{entry['simulation']:03d}")


def _questionnaire(arguments):
    project = Project.load(arguments.project)
    folder = project.directory
    if arguments.action == "add":
        print("recorded: " + ", ".join(questionnaire.add(folder, read_json(arguments.file))))
    elif arguments.action == "build":
        print(f"form: {questionnaire.build(folder, arguments.lang, project.id)}")
    elif arguments.action == "apply":
        print(f"applied {len(questionnaire.apply(folder, read_json(arguments.answers) if arguments.answers else None))} answers; run the project again")
    else:
        counts = questionnaire.counts(folder)
        print(f"open {counts[questionnaire.OPEN]}, applied {counts[questionnaire.APPLIED_STATUS]}")


def _status(arguments):
    path = Project.load(arguments.project).build_path / STATUS_FILE
    if not path.is_file():
        raise ProjectError(f"{path}: run the project first")
    status = read_json(path)
    print(f"state: {status['state']}")
    for module_id, matters in status["blockers"].items():
        print(f"  {module_id}: {len(matters)} open")
        for matter in matters:
            print(f"    - {matter}")


def _schemas(arguments):
    project = Project.load(arguments.project)
    for module_id in project.modules:
        schema = infer(read_json(project.inputs_path(module_id)))
        write_json(INPUT_SCHEMAS / f"{module_id}.schema.json", dict(title=f"Inputs of {module_id}", **schema))
    print(f"written: {len(project.modules)} schemas in {INPUT_SCHEMAS}")


def _validate(arguments):
    data = read_json(arguments.file)
    envelopes = [load_envelope(item) for item in data.get("modules", [data])]
    print(f"valid: {len(envelopes)} envelope(s)")


def _add_checks(commands):
    """Validation of exchange files, and checks of finished drawings as a CAD program shows them (CHG-063)."""
    commands.add_parser("validate", help="validate an exchange envelope or exchange file").add_argument("file")
    fills = commands.add_parser("check-dxf", help="list the fills of colour 7 of DXF files, which cover the plan on a dark background")
    fills.add_argument("files", nargs="+")
    view = commands.add_parser("preview-dxf", help="write a check view (SVG) of a DXF with its texts, on a light and a dark background")
    view.add_argument("files", nargs="+")
    view.add_argument("--background", choices=("light", "dark", "both"), default="both")
    delivery = commands.add_parser("delivery-check", help="check the drawings of a job before they go to the client (CHG-070)")
    delivery.add_argument("directory")
    delivery.add_argument("--job", required=True, help="the job folder whose drawings are checked")


def _check_dxf(arguments):
    """Every HATCH or SOLID of colour 7 of each file (CHG-063); a non-zero exit when one is found."""
    found = 0
    for name in arguments.files:
        text = Path(name).read_text(encoding="cp1252", errors="replace")
        for fill in background_fills(text):
            print(f"{name}: {fill.kind} on layer {fill.layer} ({fill.where}) has colour 7: draw the zone as an outline or give it a colour")
            found += 1
        for layout in layouts_without_page_setup(text):
            print(f"{name}: warning: layout {layout} has no page setup and prints at an absurd scale (CHG-067)")
        for block in unnamed_anonymous_blocks(text):
            print(f"{name}: warning: anonymous block {block} has no dynamic block behind it; a bound XREF loses that data (CHG-067)")
    print(f"{found} fill(s) of colour 7")
    return 1 if found else 0


def _drawing_findings(path):
    """What must be fixed in one finished drawing, and what is only worth a look."""
    text = path.read_text(encoding="cp1252", errors="replace")
    fix = [f"{fill.kind} on layer {fill.layer} ({fill.where}) has colour 7" for fill in background_fills(text)]
    fix += [f"texts overlap in {o.space} at {o.at[0]:g}, {o.at[1]:g}: {o.first!r} and {o.second!r}" for o in overlapping_texts(text)]
    look = [f"layout {name} has no page setup" for name in layouts_without_page_setup(text)]
    look += [f"anonymous block {name} has no dynamic block behind it" for name in unnamed_anonymous_blocks(text)]
    return fix, look


def _delivery_check(arguments):
    """The drawing discipline's part of the delivery check the coordinator runs (CHG-051, CHG-070): every DXF of the job;
    a non-zero exit when one has to be fixed. External references and forbidden words are the coordinator's own checks."""
    job = Path(arguments.job)
    if not job.is_dir():
        raise ProjectError(f"{job}: the job folder does not exist")
    drawings = sorted(p for p in job.rglob("*") if p.suffix.lower() == ".dxf" and p.is_file())
    errors = 0
    for path in drawings:
        fix, look = _drawing_findings(path)
        errors += len(fix)
        for line in fix:
            print(f"{path}: {line}")
        for line in look:
            print(f"{path}: warning: {line}")
    print(f"delivery check: {len(drawings)} drawing(s), {errors} to fix", file=sys.stderr if errors else sys.stdout)
    return 1 if errors else 0


def _preview_dxf(arguments):
    """``<name>.light.svg`` and ``<name>.dark.svg`` beside each DXF (CHG-062)."""
    for name in arguments.files:
        path = Path(name)
        text = path.read_text(encoding="cp1252", errors="replace")
        for background in (("light", "dark") if arguments.background == "both" else (arguments.background,)):
            out = path.with_suffix(f".{background}.svg")
            out.write_text(preview_svg(text, background), encoding="utf-8")
            print(f"written: {out}")


def _library(arguments):
    library = Library(arguments.root)
    if arguments.action == "done":
        library.mark_studied(arguments.document, arguments.by)
        print(f"studied: {arguments.document} ({arguments.by})")
        return
    if arguments.action == "split":
        blocks = library.split(arguments.document, arguments.pages)
        for path in blocks:
            print(path)
        print(f"{len(blocks)} blocks")
        return
    library.prepare()
    documents = library.documents()
    for document in documents:
        print(f"[{document.status}] {document.path} {', '.join(document.experts)}".rstrip())
    pending = sum(d.status != "studied" for d in documents)
    print(f"{len(documents)} documents, {pending} to study, in {library.root}")


def _standards(arguments):
    standards = Standards(STANDARDS)
    if arguments.action == "show":
        print(json.dumps(standards.table(arguments.standard, arguments.table), ensure_ascii=False, indent=1))
        return
    for name, table in standards.search(arguments.words if arguments.action == "search" else []):
        pages = ", ".join(map(str, table["source"]["pages"]))
        print(f"{name} {table['id']}: {table['title']} (p. {pages})")


def _knowledge(arguments):
    base = KnowledgeBase(arguments.file)
    if arguments.action == "search":
        for entry in base.search(arguments.query):
            print(f"{entry.id} [{entry.status}] {entry.question}\n    {entry.finding}")
            for source in entry.sources:
                print(f"    {source}")
    elif arguments.action == "list":
        for entry in base.entries:
            print(f"{entry.id} [{entry.status}] {entry.topic}: {entry.question}")
        print(f"{len(base.entries)} stored")
    elif arguments.action == "import":
        target = Path(arguments.file).resolve()
        shared = [DEFAULT_KNOWLEDGE, *DEFAULT_KNOWLEDGE.parent.glob("experts/*.json")]
        shared += Library(LIBRARY).memory_files()
        others = [KnowledgeBase(p) for p in shared if p.resolve() != target]
        added, rejected = base.add_many(datetime.date.today().isoformat(), read_json(arguments.results), others)
        for question, reason in rejected:
            print(f"rejected: {question} ({reason})")
        print(f"added {len(added)}, rejected {len(rejected)}")
    else:
        entry = base.add(datetime.date.today().isoformat(), arguments.topic, arguments.question,
                         arguments.finding, arguments.status, arguments.source)
        print(f"saved {entry.id}")


def _symbols(arguments):
    if arguments.check:
        stale = symbol_sync.stale()
        for path in stale:
            print(f"out of date: {path.name}")
        if stale:
            raise SymbolError(f"{len(stale)} SVG files differ from their DXF: run 'harness.py symbols sync'")
        print("every SVG matches its DXF")
        return
    written = symbol_sync.sync()
    print(f"{len(written)} SVG files written from their DXF")


HANDLERS = {"modules": _modules, "run": _run, "handoff": _handoff, "import": _import, "show": _show, "new": _new, "simulate": _simulate, "status": _status,
            "schemas": _schemas, "validate": _validate, "library": _library, "standards": _standards, "knowledge": _knowledge,
            "council": _council, "questionnaire": _questionnaire, "symbols": _symbols, "check-dxf": _check_dxf, "preview-dxf": _preview_dxf,
            "delivery-check": _delivery_check}


def main(argv=None):
    arguments = build_parser().parse_args(argv)
    try:
        code = HANDLERS[arguments.command](arguments)
    except HarnessError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return code if isinstance(code, int) else 0
