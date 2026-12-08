"""Numbered simulations: each one is a folder exactly as the final user receives it.

Every simulation of every project lives in one folder, ``simulations/sim-NNN/`` (override: the
``DRAWINGHARNESS_SIMULATIONS`` variable), with one global number. It holds one subfolder per language (``es/``, ``en/``),
each with one folder per discipline and its summary; everything internal, including the id of its project, the build
of each language and the council, goes to a hidden folder inside it. A new number is created only by ``simulate``;
``revise`` runs the pipeline again inside the same folder and keeps its council. A simulation is built in a staging
folder first, so a failed run leaves nothing half done.
"""
import datetime
import os
import re
import shutil
from dataclasses import dataclass, replace
from pathlib import Path

from drawingharness.core import templating
from drawingharness.core.council import (ACCEPTED, MET, NOT_HELD, NOT_MET, PROPOSED, REJECTED, Council, assess, brief,
                                    problem_of, without_problem)
from drawingharness.core.errors import CouncilError
from drawingharness.core.hidden import INTERNAL, ensure_internal
from drawingharness.core.language import DEFAULT, LANGUAGES
from drawingharness.core.pipeline import DRAFT, EXCHANGE_FILE, ISSUABLE, REPORT_FILE, STATUS_FILE, Pipeline
from drawingharness.core.storage import read_json, read_text, write_json, write_text

SIMULATIONS_VARIABLE = "DRAWINGHARNESS_SIMULATIONS"
HARNESS_ROOT = Path(__file__).resolve().parents[3]
SUMMARY = {"es": "LEEME.md", "en": "README.md"}
WORDS = {"es": dict(draft="BORRADOR", issuable="EMITIBLE", none="–", nothing="No quedan asuntos abiertos.",
                    first="Primera simulación", removed="Eliminadas a propósito", open="Asuntos abiertos", state="Estado"),
         "en": dict(draft="DRAFT", issuable="ISSUABLE", none="–", nothing="No matter remains open.",
                    first="First simulation", removed="Removed on purpose", open="Open matters", state="State")}
COUNCIL = {"es": {NOT_HELD: "Falta el debate del consejo de soluciones sobre este diseño.",
                  PROPOSED: "Hay una propuesta del consejo de soluciones que espera su decisión.",
                  REJECTED: "La última propuesta del consejo de soluciones fue rechazada: falta una alternativa."},
           "en": {NOT_HELD: "The solution council has not debated this design.",
                  PROPOSED: "A proposal of the solution council waits for your decision.",
                  REJECTED: "The latest proposal of the solution council was rejected: an alternative is missing."}}
NO_PROBLEM = {"es": "El consejo de soluciones no redactó el problema de esta simulación.",
              "en": "The solution council did not write the problem of this simulation."}
DECISION = {"es": {PROPOSED: "Propuesta a la espera de su decisión.", ACCEPTED: "Propuesta aceptada.",
                   REJECTED: "Propuesta rechazada. Motivo: {reason}"},
            "en": {PROPOSED: "Proposal waiting for your decision.", ACCEPTED: "Proposal accepted.",
                   REJECTED: "Proposal rejected. Reason: {reason}"}}
COUNCIL_LABEL = {"es": "Consejo de soluciones", "en": "Solution council"}
COUNCIL_KEY = "council"
DEMANDS_KEY = "demands"
DEMANDS_LABEL = {"es": "Exigencias vigentes", "en": "Demands in force"}
UNMET_DEMAND = {"es": "Exigencia vigente no cumplida (texto del consejo, en inglés): {demand}{ids}",
                "en": "Demand in force, not met: {demand}{ids}"}
UNVERIFIED_DEMAND = {"es": "Exigencia vigente, no verificada por el motor (texto del consejo, en inglés): {demand}{ids}",
                     "en": "Demand in force, not verified by the engine: {demand}{ids}"}
CHANGE_ID = re.compile(r"CHG-\d+")
RECORD = "simulation.json"
ROUNDS = "rounds.json"
ARCHIVE = "archive-old-layout"
STAGING = ".building-{:03d}"
SIM_LANGUAGES = tuple(sorted(LANGUAGES, key=lambda code: code != DEFAULT))  # the default language first
TEMPLATES = Path(__file__).parent / "delivery"
NAME = re.compile(r"^sim-(\d{3,})$")
NOT_ENGINEERING = ("catalogue.",)  # catalogue data is not progress of the design
ECHOED = ("input", "declared")  # origins of values the user supplied: an echo, not a result
RENAMED = {}  # contract keys renamed on purpose: old name -> new name
REMOVED = ()  # contract keys removed on purpose


@dataclass(frozen=True)
class Simulation:
    number: int
    directory: Path
    reports: list
    status: dict
    statuses: dict = None  # state and blockers of each language


def existing(container):
    """Simulation folders in numeric order."""
    if not container.is_dir():
        return []
    found = [(int(m.group(1)), p) for p in container.iterdir() if p.is_dir() and (m := NAME.match(p.name))]
    return [path for _, path in sorted(found)]


def default_root():
    """The single folder that holds every simulation."""
    return Path(os.environ.get(SIMULATIONS_VARIABLE) or HARNESS_ROOT / "simulations")


def number_of(path):
    return int(NAME.match(path.name).group(1))


def of_project(root, project_id):
    """Simulations of one project, in numeric order."""
    found = []
    for path in existing(root):
        record = path / INTERNAL / RECORD
        if record.is_file() and read_json(record).get("project") == project_id:
            found.append(path)
    return found


def latest_number(project, root=None):
    """Number of the newest simulation of a project, or 0."""
    found = of_project(root or default_root(), project.id)
    return number_of(found[-1]) if found else 0


def _write_brief(project, number, internal, build):
    council = Council(project.directory)
    folder = internal / COUNCIL_KEY
    folder.mkdir(exist_ok=True)
    kind = project.system_type
    if project.installation:
        kind += f" ({project.installation.describe()})"
    text = brief(project.system_type, number, read_json(build / STATUS_FILE), read_json(build / EXCHANGE_FILE),
                 council.proposals(), council.demands(project.system_type))
    write_text(folder / "brief.md", text.replace(f"System type: {project.system_type}.", f"System type: {kind}.", 1))


def _open_demands(demands, exchange, language):
    """Every demand in force that the published results do not show as met, as an open matter."""
    matters = []
    for demand in demands:
        verdict = assess(demand, exchange)
        if verdict == MET:
            continue
        wording = UNMET_DEMAND if verdict == NOT_MET else UNVERIFIED_DEMAND
        ids = sorted(set(CHANGE_ID.findall(demand)))
        matters.append(wording[language].format(demand=demand, ids=f" [{', '.join(ids)}]" if ids else ""))
    return matters


def _hold_council(project, number, internal, build, language):
    """The simulation stays a draft until the proposal of its own debate is accepted and no demand is left open."""
    council = Council(project.directory)
    status = read_json(build / STATUS_FILE)
    status["blockers"].pop(COUNCIL_KEY, None)
    status["blockers"].pop(DEMANDS_KEY, None)
    open_demands = _open_demands(council.demands_in_force(project.system_type), read_json(build / EXCHANGE_FILE),
                                 language)
    if open_demands:
        status["blockers"][DEMANDS_KEY] = open_demands
    state = council.state(project.system_type, number)
    if state != ACCEPTED:
        status["blockers"][COUNCIL_KEY] = [COUNCIL[language][state]]
    status["state"] = DRAFT if status["blockers"] else ISSUABLE
    write_json(build / STATUS_FILE, status)
    entry = council.current(project.system_type, number)
    if entry:
        write_text(internal / COUNCIL_KEY / "proposal.md",
                   f"Status: {entry['status']}. {entry['reason']}".strip() + "\n\n" + entry["summary"] + "\n")


def _delivery(manifest, language):
    folder, name = manifest.delivery.get(language, (manifest.id, manifest.id))
    return folder, name


def _deliver(target, build, manifests, language):
    for manifest in manifests:
        if not (build / manifest.id / REPORT_FILE).is_file():
            continue  # no method for this installation: nothing to deliver
        folder, name = _delivery(manifest, language)
        destination = target / folder
        destination.mkdir(exist_ok=True)
        shutil.copyfile(build / manifest.id / REPORT_FILE, destination / f"{name}.md")
        assets = build / manifest.id / "assets"
        if assets.is_dir() and any(assets.iterdir()):
            shutil.copytree(assets, destination / "assets", dirs_exist_ok=True)


def _numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _figures(exchange):
    """Every numeric result, and the numeric fields of each item of a list of items that have an ``id``."""
    found = {}
    for module in exchange["modules"]:
        for output in module["outputs"]:
            value = output["value"]
            if output["name"].startswith(NOT_ENGINEERING) or output.get("origin") in ECHOED:
                continue
            if _numeric(value):
                found[output["name"]] = value
            elif isinstance(value, list) and value and all(isinstance(i, dict) and "id" in i for i in value):
                for item in value:
                    found.update({f"{output['name']}.{item['id']}.{key}": number
                                  for key, number in item.items() if _numeric(number)})
    return found


def _renamed(name):
    """The current name of a published figure, whichever name an earlier simulation gave it."""
    for old, new in RENAMED.items():
        if name == old or name.startswith(old + "."):
            return new + name[len(old):]
    return name


def _count(status):
    return sum(len(matters) for matters in status["blockers"].values())


def _progress(build, exchange, status, words):
    """What changed since the previous simulation (its build): open matters, state and every numeric result."""
    if build is None:
        return [(words["first"], words["none"], words["none"])]
    before_status, before = read_json(build / STATUS_FILE), _figures(read_json(build / EXCHANGE_FILE))
    rows = [(words["state"], words[before_status["state"]], words[status["state"]]),
            (words["open"], _count(before_status), _count(status))]
    now = _figures(exchange)
    before = {_renamed(name): value for name, value in before.items()}
    gone = [name for name in REMOVED if name in before and name not in now]
    for name in sorted((set(before) | set(now)) - set(gone)):
        old, new = before.get(name), now.get(name)
        if old != new:
            rows.append((name, words["none"] if old is None else f"{old:.6g}",
                         words["none"] if new is None else f"{new:.6g}"))
    if gone:
        rows.append((words["removed"], ", ".join(gone), words["none"]))
    return rows


def _summary(target, number, project, manifests, language, previous_build, build):
    words, status = WORDS[language], read_json(build / STATUS_FILE)
    rows = lambda items: "\n".join("| " + " | ".join(str(c) for c in row) + " |" for row in items)
    documents = [(*_delivery(m, language), len(status["blockers"].get(m.id, ()))) for m in manifests
                 if (build / m.id / REPORT_FILE).is_file()]
    matters = [f"- **{_delivery(self_, language)[1]}:** {text}" for self_ in manifests
               for text in status["blockers"].get(self_.id, ())]
    matters += [f"- **{COUNCIL_LABEL[language]}:** {text}" for text in status["blockers"].get(COUNCIL_KEY, ())]
    matters += [f"- **{DEMANDS_LABEL[language]}:** {text}" for text in status["blockers"].get(DEMANDS_KEY, ())]
    entry = Council(project.directory).current(project.system_type, number)
    problem = (problem_of(entry["summary"]) if entry else "") or NO_PROBLEM[language]
    proposal = (DECISION[language][entry["status"]].format(reason=entry["reason"]) + "\n\n"
                + without_problem(entry["summary"])) if entry else COUNCIL[language][NOT_HELD]
    template = TEMPLATES / f"template.{language}.md"
    markers = dict(NUMBER=f"{number:03d}", PROJECT=project.id, DATE=datetime.date.today().isoformat(),
                   SYSTEM=project.system_type, STATE=words[status["state"]], OPEN=_count(status),
                   PROBLEM=problem, PROPOSAL=proposal, ROWS_DOCUMENTS=rows(documents),
                   ROWS_PROGRESS=rows(_progress(previous_build, read_json(build / EXCHANGE_FILE), status, words)),
                   LIST_BLOCKERS="\n".join(matters) or words["nothing"])
    write_text(target / SUMMARY[language], templating.render(read_text(template), markers))
    return status


def _places(target, record):
    """Where each language of a simulation is published and built: (language, folder, build, module ids).
    A simulation of the old layout has one language at the root and one build."""
    internal = target / INTERNAL
    if "languages" not in record:
        return [(record["language"], target, internal / "build", record["modules"])]
    return [(code, target / code, internal / "build" / code, record["modules"][code]) for code in record["languages"]]


def _previous_build(previous, language):
    """The build of the previous simulation of the project, in the old or the new layout; ``None`` if there is none."""
    if previous is None:
        return None
    places = _places(previous, read_json(previous / INTERNAL / RECORD))
    return next((build for code, _, build, _ in places if code == language), places[0][2])


def _counts(statuses):
    return dict(status={code: s["state"] for code, s in statuses.items()},
                open={code: _count(s) for code, s in statuses.items()})


def _assemble(project, registry, number, stage, previous, draw_figures, transport):
    """Run the whole pipeline in every language into the staging folder; nothing outside it is touched."""
    internal = ensure_internal(stage)
    isolated = replace(project, publish={})
    reports, statuses, modules = None, {}, {}
    for language in SIM_LANGUAGES:
        build = internal / "build" / language
        pipeline = Pipeline(isolated, registry, build_directory=build, draw_figures=draw_figures, transport=transport,
                            report_language=language)
        done = pipeline.run()
        reports = done if reports is None else reports
        ran = [r.module_id for r in done]
        manifests = sorted((registry.get(m) for m in (*ran, *pipeline.skipped)), key=lambda m: _delivery(m, language))
        modules[language] = [m.id for m in manifests]
        (stage / language).mkdir()
        _deliver(stage / language, build, manifests, language)
        if language == "en":
            _write_brief(project, number, internal, build)
    shutil.copytree(project.directory / "inputs", internal / "inputs")
    write_json(internal / "project.json", read_json(project.directory / "project.json"))
    for language in SIM_LANGUAGES:
        build = internal / "build" / language
        _hold_council(project, number, internal, build, language)
        manifests = [registry.get(m) for m in modules[language]]
        statuses[language] = _summary(stage / language, number, project, manifests, language,
                                      _previous_build(previous, language), build)
    published = sorted(f"{code}/{p.name}" for code in SIM_LANGUAGES for p in (stage / code).iterdir())
    write_json(internal / RECORD, dict(languages=list(SIM_LANGUAGES), project=project.id, modules=modules,
                                       published=published))
    return reports, statuses


def _simulation(number, target, reports, statuses):
    return Simulation(number, target, reports, statuses[DEFAULT], statuses)


ORIGINAL_RUN = "original run (old layout)"


def _round(target, reason, statuses, revising=False):
    """Append one round. A revision of a simulation that has no record yet (old layout) keeps round 1 for its
    original run, so the numbers always grow."""
    path = target / INTERNAL / ROUNDS
    rounds = read_json(path) if path.is_file() else []
    if revising and not rounds:
        rounds.append(dict(round=1, date=None, reason=ORIGINAL_RUN))
    rounds.append(dict(round=len(rounds) + 1, date=datetime.date.today().isoformat(), reason=reason,
                       **_counts(statuses)))
    write_json(path, rounds)


def simulate(project, registry, draw_figures=True, transport=None, root=None):
    """Run the whole design, in every language, into the next ``sim-NNN`` folder. A failed run leaves no folder."""
    container = Path(root) if root else default_root()
    container.mkdir(parents=True, exist_ok=True)
    write_text(container / ".gitignore", "*\n")
    everything = existing(container)
    earlier = of_project(container, project.id)
    number = number_of(everything[-1]) + 1 if everything else 1
    target, stage = container / f"sim-{number:03d}", container / STAGING.format(number)
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    try:
        reports, statuses = _assemble(project, registry, number, stage, earlier[-1] if earlier else None,
                                      draw_figures, transport)
        _round(stage, "", statuses)
        os.replace(stage, target)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return _simulation(number, target, reports, statuses)


def _archive_old_layout(target):
    """A simulation published at the root moves, as it is, into the archive of its hidden folder."""
    internal = target / INTERNAL
    archive = internal / ARCHIVE
    archive.mkdir()
    for path in [p for p in target.iterdir() if p.name != INTERNAL]:
        shutil.move(str(path), archive / path.name)
    if (internal / "build").is_dir():
        shutil.move(str(internal / "build"), archive / "build")


def _install(stage, target, record):
    """Replace what the previous round published, and only that, with the staged result; keep the council."""
    internal, staged = target / INTERNAL, stage / INTERNAL
    if "languages" not in record:
        _archive_old_layout(target)
    else:
        for name in record["published"]:
            path = target / name
            shutil.rmtree(path) if path.is_dir() else path.unlink(missing_ok=True)
        shutil.rmtree(internal / "build", ignore_errors=True)
    for code in SIM_LANGUAGES:
        (target / code).mkdir(exist_ok=True)
        for path in (stage / code).iterdir():
            shutil.move(str(path), target / code / path.name)
    shutil.rmtree(internal / "inputs", ignore_errors=True)
    for name in ("build", "inputs", "project.json", RECORD):
        shutil.move(str(staged / name), internal / name) if (internal / name).exists() is False else \
            os.replace(staged / name, internal / name)
    for name in ("brief.md", "proposal.md"):
        if (staged / COUNCIL_KEY / name).is_file():
            os.replace(staged / COUNCIL_KEY / name, internal / COUNCIL_KEY / name)


def revise(project, registry, number, reason="", draw_figures=True, transport=None, root=None):
    """Run the pipeline again inside an existing simulation: same number, same council, one more round."""
    container = Path(root) if root else default_root()
    earlier = of_project(container, project.id)
    target = container / f"sim-{number:03d}"
    if target not in earlier:
        raise CouncilError(f"simulation {number:03d} cannot be revised: it is not a simulation of {project.id}")
    position = earlier.index(target)
    record = read_json(target / INTERNAL / RECORD)
    stage = container / STAGING.format(number)
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir()
    try:
        reports, statuses = _assemble(project, registry, number, stage, earlier[position - 1] if position else None,
                                      draw_figures, transport)
        (target / INTERNAL / COUNCIL_KEY).mkdir(exist_ok=True)
        _install(stage, target, record)
        _round(target, reason, statuses, revising=True)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return _simulation(number, target, reports, statuses)


def refresh(project, registry, number, root=None):
    """Bring one simulation up to date after its debate: council record, state and summaries."""
    container = Path(root) if root else default_root()
    earlier = of_project(container, project.id)
    target = container / f"sim-{number:03d}"
    if target not in earlier:
        raise CouncilError(f"simulation {number:03d} cannot be updated: it is not a simulation of {project.id}")
    position = earlier.index(target)
    internal = target / INTERNAL
    statuses = {}
    for code, folder, build, ids in _places(target, read_json(internal / RECORD)):
        _hold_council(project, number, internal, build, code)
        statuses[code] = _summary(folder, number, project, [registry.get(m) for m in ids], code,
                                  _previous_build(earlier[position - 1] if position else None, code), build)
    rounds = internal / ROUNDS
    if rounds.is_file():
        data = read_json(rounds)
        data[-1].update(_counts(statuses))
        write_json(rounds, data)
    return statuses.get(DEFAULT) or next(iter(statuses.values()))
