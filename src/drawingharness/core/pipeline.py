"""Orchestration: resolve dependencies, run modules, apply design feedback and publish contracts."""
import datetime
import hashlib
import shutil
from dataclasses import dataclass, field

from drawingharness.contracts.envelope import Envelope, changed_outputs, load_envelope
from drawingharness.core import clause_library, clauses, installation, installation_clauses, language, templating
from drawingharness.core import fingerprint, input_check, synthetic
from drawingharness.core.errors import ContractError, DependencyError, FeedbackError
from drawingharness.core.hidden import ensure_internal
from drawingharness.core.feedback import MAX_ITERATIONS, DesignLedger
from drawingharness.core.localization import translate
from drawingharness.core.publishing import published_targets, publish
from drawingharness.core.services import Services
from drawingharness.core.storage import read_json, read_text, write_json, write_text

REPORT_FILE = "report.md"
RESULTS_FILE = "results.json"
OUTPUTS_FILE = "outputs.json"
EXCHANGE_FILE = "exchange.json"
SYSTEM_TYPE = "system.type"  # given by the project, published by no module
INSTALLATION_PREFIX = "installation."  # values given by the project when it describes its installation
STATUS_FILE = "status.json"
DRAFT, ISSUABLE = "draft", "issuable"


@dataclass
class RunReport:
    module_id: str
    envelope: Envelope
    changed: tuple = ()
    warnings: list = field(default_factory=list)
    proposals: list = field(default_factory=list)
    published: list = field(default_factory=list)
    blockers: list = field(default_factory=list)


def _file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def execution_order(manifests, available=()):
    """Topological order of the modules according to what they publish and require."""
    publishers = {}
    for manifest in manifests:
        for name in manifest.publishes:
            if name in publishers:
                raise DependencyError(f"output {name!r} is published by two modules")
            publishers[name] = manifest.id
    by_id = {m.id: m for m in manifests}
    ordered, visiting, done = [], set(), set()

    def visit(manifest):
        if manifest.id in done:
            return
        if manifest.id in visiting:
            raise DependencyError(f"circular dependency involving {manifest.id}")
        visiting.add(manifest.id)
        for name in (*manifest.requires, *(n for n in manifest.optional if n in publishers)):
            if name in publishers:
                visit(by_id[publishers[name]])
            elif name not in available:
                raise DependencyError(f"{manifest.id} requires {name!r}, which nobody publishes or imports")
        visiting.discard(manifest.id)
        done.add(manifest.id)
        ordered.append(manifest)

    for manifest in manifests:
        visit(manifest)
    return ordered


class Pipeline:
    """Runs the modules of a project. Dependencies are injected to keep it testable."""

    def __init__(self, project, registry, build_directory=None, draw_figures=True, transport=None,
                 report_language=language.DEFAULT, force=False):
        self.force = force  # recalculate every module, even those whose dependencies did not change
        self.recalculated, self.reused = [], []
        self.project = project
        self.registry = registry
        self.language = report_language
        default = report_language == language.DEFAULT
        self.build = build_directory or (project.build_path if default else project.build_path / report_language)
        self.draw_figures = draw_figures
        self.services = Services(project.cache_path, transport, project.directory)
        self.skipped = {}  # module id -> why it was not calculated
        self.present = ()  # ids of the modules this project issues: markers may name a memo only if it is among them

    def run(self):
        """The complete pipeline in dependency order: a module is calculated again only when its inputs, the results
        it reads, its template or the code changed; a change reaches every module that depends on it.
        Repeats while a module asks to change an earlier decision."""
        ensure_internal(self.project.directory)
        with language.use(self.language):
            return self._settle()

    def _settle(self):
        ledger = DesignLedger(self.project)
        before = self._previous_envelopes()
        for _ in range(MAX_ITERATIONS):
            reports = self._pass()
            changes = ledger.pending([(r.module_id, p) for r in reports for p in r.proposals])
            if not changes:
                return self._finish(reports, before)
            ledger.apply(changes, datetime.date.today().isoformat())
        raise FeedbackError(f"design did not settle after {MAX_ITERATIONS} iterations")

    def _manifests(self):
        manifests = [self.registry.get(module_id) for module_id in self.project.modules]
        unsuited = [m.id for m in manifests if m.systems and self.project.system_type not in m.systems]
        if unsuited:
            raise DependencyError(f"not applicable to a {self.project.system_type} system: {', '.join(unsuited)}")
        return manifests

    def _pass(self):
        values = {SYSTEM_TYPE: self.project.system_type, **self._imported_values()}
        if self.project.installation:
            declared = self.project.installation
            values.update({INSTALLATION_PREFIX + name: getattr(declared, name) for name in installation.DIMENSIONS})
        reports, missing, self.skipped = [], {}, {}
        self.present = self._planned(values)
        self.recalculated, self.reused = [], []
        for manifest in execution_order(self._manifests(), values):
            reason = installation.skip_reason(manifest, self.project.installation, missing, self.language)
            if reason:
                self._skip(manifest, reason, missing)
                continue
            report = self._run_module(manifest, values)
            values.update(report.envelope.values())
            missing.update({name: manifest.id for name in manifest.may_omit if name not in values})
            reports.append(report)
        return reports

    def _planned(self, available):
        """Ids of the modules that will run: the ones with a method for the installation whose inputs are published."""
        planned, absent = [], {}
        for manifest in execution_order(self._manifests(), available):
            if installation.skip_reason(manifest, self.project.installation, absent, self.language):
                absent.update({name: manifest.id for name in manifest.publishes})
            else:
                planned.append(manifest.id)
        return tuple(sorted(planned))

    def _skip(self, manifest, reason, missing):
        """A module without a method leaves no document, and neither do those that need its results."""
        old = [str(p) for p in published_targets(self.project, manifest.id, self.language) if p.exists()]
        if old:  # never delete a document of the user: say it no longer holds
            reason += " " + installation.MESSAGES[self.language]["outdated"].format(paths=", ".join(old))
        self.skipped[manifest.id] = reason
        missing.update({name: manifest.id for name in manifest.publishes})
        shutil.rmtree(self.build / manifest.id, ignore_errors=True)

    def _previous_envelopes(self):
        paths = {m.id: self.build / m.id / OUTPUTS_FILE for m in self._manifests()}
        return {key: load_envelope(read_json(path)) for key, path in paths.items() if path.exists()}

    def _open_matters(self, manifest, module, parameters, results, available):
        found = (installation.wording_matter(manifest, self.project.installation, self.language),
                 )
        return [*module.blockers(parameters, results), *(matter for matter in found if matter)]

    def _finish(self, reports, before):
        """Only a settled design is compared, published and exported."""
        for report in reports:
            manifest = self.registry.get(report.module_id)
            report.changed = changed_outputs(before.get(report.module_id), report.envelope)
            report.published = publish(self.project, report.module_id, self.build / report.module_id,
                                       manifest.template, self.language)
        self._write_exchange(reports)
        self._write_status(reports)
        return reports

    def _imported_values(self):
        """Outputs published by other disciplines and listed in the project."""
        values = {}
        for path in self.project.imports:
            values.update(load_envelope(read_json(path)).values())
        return values

    def _fingerprint(self, manifest, raw, requirements, available):
        template = manifest.template_for(self.language, self.project.template_prefix)
        installed = self.project.installation.describe() if self.project.installation else None
        schema = input_check.SCHEMAS / f"{manifest.id}.schema.json"
        return fingerprint.of(
            code=fingerprint.code_version(), module=manifest.id, version=manifest.version, language=self.language,
            inputs=raw, requirements=requirements,
            module_code=fingerprint.directory_digest(manifest.directory),
            schema=_file_digest(schema), template=str(template), present=list(self.present), draw=self.draw_figures,
            assets=[fingerprint.directory_digest(self.project.assets_path(manifest.id)),
                    fingerprint.directory_digest(self.project.translated_assets_path(manifest.id, self.language))],
            project=dict(discipline=self.project.discipline, id=self.project.id, system=self.project.system_type,
                         installation=installed, synthetic=self.project.synthetic_data,
                         prefix=self.project.template_prefix))

    def _stored(self, manifest, current):
        """The report of the last run when nothing it depends on changed, or None."""
        target = self.build / manifest.id
        names = (fingerprint.FILE_NAME, fingerprint.RUN_NAME, OUTPUTS_FILE, REPORT_FILE, RESULTS_FILE)
        if self.force or not all((target / name).exists() for name in names):
            return None
        if read_json(target / fingerprint.FILE_NAME).get("fingerprint") != current:
            return None
        saved = read_json(target / fingerprint.RUN_NAME)
        return RunReport(manifest.id, load_envelope(read_json(target / OUTPUTS_FILE)), warnings=saved["warnings"],
                         blockers=saved["blockers"])

    def _remember(self, manifest, current, report):
        target = self.build / manifest.id
        write_json(target / fingerprint.RUN_NAME, dict(warnings=report.warnings, blockers=report.blockers))
        if not report.proposals:  # a module that asks for a change is always calculated again
            write_json(target / fingerprint.FILE_NAME, dict(fingerprint=current))

    def _run_module(self, manifest, available):
        raw = self._inputs(manifest)
        requirements = {name: available[name] for name in manifest.requires}
        requirements.update({name: available[name] for name in manifest.optional if name in available})
        current = self._fingerprint(manifest, raw, requirements, available)
        stored = self._stored(manifest, current)
        if stored is not None:
            self.reused.append(manifest.id)
            return stored
        self.recalculated.append(manifest.id)
        (self.build / manifest.id / fingerprint.FILE_NAME).unlink(missing_ok=True)
        shutil.rmtree(self.build / manifest.id, ignore_errors=True)  # nothing written by an earlier run stays
        report = self._calculate(manifest, raw, requirements, available)
        self._remember(manifest, current, report)
        return report

    def _calculate(self, manifest, raw, requirements, available):
        module = manifest.create()
        structure = input_check.mismatches(manifest.id, read_json(self.project.inputs_path(manifest.id)))
        parameters = module.acquire(module.parse(raw), self.services)
        results = module.compute(parameters, requirements)
        outputs = module.outputs(parameters, results)
        published = tuple(sorted(o.name for o in outputs))
        if set(published) - set(manifest.publishes) or set(manifest.publishes) - set(published) - set(manifest.may_omit):
            raise ContractError(f"{manifest.id}: published outputs differ from the manifest: {published}")
        envelope = Envelope.create(self.project.discipline, self.project.id, manifest.id, manifest.version, outputs)

        target = self.build / manifest.id
        template = manifest.template_for(self.language, self.project.template_prefix)
        own = module.markers(parameters, results)
        chosen, choice_matters = installation_clauses.markers(manifest, self.project.installation, self.language, own,
                                                              self.project.system_type, self.present,
                                                              self.project.synthetic_data)
        markers = clauses.with_clauses(raw, {**own, **chosen})
        report, invented = synthetic.mark(self.project, templating.render(read_text(template), markers), self.language)
        write_text(target / REPORT_FILE, report)
        write_json(target / RESULTS_FILE, module.serialize(parameters, results))
        write_json(target / OUTPUTS_FILE, envelope.to_dict())
        self._write_assets(manifest, module, parameters, results, target / "assets")
        return RunReport(manifest.id, envelope, warnings=[*structure, *module.warnings(parameters, results)],
                         proposals=module.proposals(parameters, results),
                         blockers=[*invented, *self._open_matters(manifest, module, parameters, results, available),
                                   *choice_matters])

    def _inputs(self, manifest):
        """Project inputs, translated, with the clauses chosen from the library of the module."""
        raw = read_json(self.project.inputs_path(manifest.id))
        if self.language != language.DEFAULT:
            overlay = self.project.translation_path(manifest.id, self.language)
            raw = translate(raw, read_json(overlay), manifest.id)
        return clause_library.apply(raw, manifest.directory, self.language, manifest.id)

    def _write_assets(self, manifest, module, parameters, results, directory):
        directory.mkdir(parents=True, exist_ok=True)
        static = self.project.assets_path(manifest.id)
        if static.is_dir():
            shutil.copytree(static, directory, dirs_exist_ok=True)
        translated = self.project.translated_assets_path(manifest.id, self.language)
        if translated.is_dir():
            shutil.copytree(translated, directory, dirs_exist_ok=True)
        if self.draw_figures:
            module.figures(parameters, results, directory)

    def _write_status(self, reports):
        """The set of documents is issuable only when no module reports an open matter."""
        blockers = {r.module_id: r.blockers for r in reports if r.blockers}
        blockers.update({module_id: [reason] for module_id, reason in self.skipped.items()})
        write_json(self.build / STATUS_FILE, dict(state=DRAFT if blockers else ISSUABLE, blockers=blockers))

    def _write_exchange(self, reports):
        """Single exit point read by harnesses of other disciplines."""
        invented = {"synthetic_data": True} if self.project.synthetic_data else {}
        write_json(self.build / EXCHANGE_FILE, {
            "discipline": self.project.discipline, "project": self.project.id, **invented,
            "modules": [r.envelope.to_dict() for r in reports]})
