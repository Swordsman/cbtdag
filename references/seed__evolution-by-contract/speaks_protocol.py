"""
SpeaksProtocol — base class for all capability categories.

Every category in the Evolution by Contract registry inherits from this.
It provides structural validation, operational health checking, and
negative attestation (explicitly declaring a class does NOT speak a protocol).

Usage:
    class DocumentStore(SpeaksProtocol):
        _stability = "stable"
        
        @abstractmethod
        def get(self, id: str) -> Document | None: ...
        
        @abstractmethod
        def put(self, doc: Document) -> str: ...
        
        def validate(self) -> ValidationReport:
            report = super().validate()
            self._validate_put_get_roundtrip(report)
            self._validate_empty_search_doesnt_crash(report)
            return report

    # Negative attestation:
    DocumentStore.reject(RemoteAPIClient,
        reason="get/put/search/list are HTTP verbs, not document operations")

    # Startup validation:
    wiring_validator(note_store_instance, DocumentStore)
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationReport:
    """Result of a validate() call. Pass/fail per named check."""
    
    component_name: str
    checks: dict[str, str] = field(default_factory=dict)
    # check_name → "pass" | "fail: reason"
    
    @property
    def passed(self) -> bool:
        return all(
            status == "pass" or status.startswith("skip") 
            for status in self.checks.values()
        )
    
    @property
    def failures(self) -> list[tuple[str, str]]:
        return [
            (name, status.removeprefix("fail: "))
            for name, status in self.checks.items()
            if status.startswith("fail")
        ]
    
    def fail(self, check_name: str, reason: str) -> None:
        self.checks[check_name] = f"fail: {reason}"
    
    def ok(self, check_name: str) -> None:
        self.checks[check_name] = "pass"
    
    def skip(self, check_name: str, reason: str = "") -> None:
        self.checks[check_name] = f"skip: {reason}" if reason else "skip"
    
    def merge(self, other: "ValidationReport") -> None:
        """Absorb another report's checks. Used for multi-category validation."""
        self.checks.update(other.checks)
    
    def __str__(self) -> str:
        lines = [f"ValidationReport for {self.component_name}:"]
        for name, status in self.checks.items():
            symbol = "✓" if status == "pass" else "✗" if status.startswith("fail") else "○"
            lines.append(f"  {symbol} {name}")
            if status.startswith("fail"):
                lines.append(f"      {status.removeprefix('fail: ')}")
            elif status.startswith("skip") and status != "skip":
                lines.append(f"      ({status.removeprefix('skip: ')})")
        return "\n".join(lines)


@dataclass
class HealthReport:
    """Operational health check result. Separate from structural validation."""
    
    component_name: str
    healthy: bool = True
    diagnostics: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    
    @classmethod
    def ok(cls, name: str = "unknown") -> "HealthReport":
        return cls(component_name=name, healthy=True)
    
    @classmethod
    def degraded(cls, name: str, reason: str, **diagnostics) -> "HealthReport":
        return cls(
            component_name=name,
            healthy=False,
            diagnostics=diagnostics,
            warnings=[reason]
        )
    
    def __str__(self) -> str:
        status = "HEALTHY" if self.healthy else "DEGRADED"
        lines = [f"HealthReport for {self.component_name}: {status}"]
        for warning in self.warnings:
            lines.append(f"  ⚠ {warning}")
        for key, value in self.diagnostics.items():
            lines.append(f"  {key}: {value}")
        return "\n".join(lines)


class WiringError(Exception):
    """Raised when a component fails wiring validation at startup."""
    pass


class SpeaksProtocol(ABC):
    """
    Base class for all capability categories.
    
    Subclasses define abstract methods (the contract) and optionally
    override validate() and health_check() to add category-specific checks.
    """
    
    _rejects: dict[type, str] = {}
    _stability: str = "experimental"  # stable | evolving | experimental
    
    # --- Abstract methods (contract) ---
    # Subclasses add @abstractmethod definitions here.
    # No default implementations, no helper methods, no state.
    
    # --- Validation ---
    
    def validate(self) -> ValidationReport:
        """
        Structural validation: am I correctly built?

        Put anything that can be checked without external state here —
        type conformance, method signatures, self-contained round-trips.
        Called once at wiring time. Failure is fatal (WiringError).
        """
        report = ValidationReport(self.__class__.__name__)
        self._validate_no_abstract_leftovers(report)
        return report
    
    def _validate_no_abstract_leftovers(self, report: ValidationReport) -> None:
        """Ensure no abstract methods went unimplemented."""
        missing = getattr(self.__class__, '__abstractmethods__', set())
        if missing:
            report.fail(
                "no-abstract-leftovers",
                f"Unimplemented abstract methods: {', '.join(sorted(missing))}"
            )
        else:
            report.ok("no-abstract-leftovers")
    
    # --- Operational health ---
    
    def health_check(self) -> HealthReport:
        """
        Operational validation: am I currently functioning?

        Put anything that depends on external state here — disk usage,
        network connectivity, cache hit rates, sync lag. Called on a
        configurable interval; degradation is reported (e.g. to the
        EventBus), not fatal.
        """
        return HealthReport.ok(self.__class__.__name__)
    
    # --- Negative attestation ---
    
    @classmethod
    def reject(cls, implementation: type, *, reason: str) -> None:
        """
        Declare that a class explicitly does NOT speak this protocol,
        despite any structural similarity.
        """
        cls._rejects[implementation] = reason
    
    @classmethod
    def is_rejected(cls, candidate: object) -> str | None:
        """Returns rejection reason if candidate matches a rejected type."""
        for rejected_type, reason in cls._rejects.items():
            if isinstance(candidate, rejected_type):
                return reason
        return None


def wiring_validator(component: Any, expected_type: type[SpeaksProtocol]) -> None:
    """
    Validate that a component satisfies the expected protocol at startup.
    
    Checks in order:
    1. Negative attestation (is this explicitly rejected?)
    2. isinstance check (does it declare conformance via inheritance?)
    3. Structural validation (are all abstract methods implemented?)
    4. Built-in validate() suite (does the component pass its own tests?)
    
    Raises WiringError with a specific, actionable message on failure.
    """
    component_name = component.__class__.__name__
    category_name = expected_type.__name__
    
    # 1. Negative attestation
    rejection_reason = expected_type.is_rejected(component)
    if rejection_reason is not None:
        raise WiringError(
            f"{component_name} is registered as NOT a {category_name}. "
            f"Reason: {rejection_reason}"
        )
    
    # 2. isinstance check
    if not isinstance(component, expected_type):
        raise WiringError(
            f"{component_name} is wired as {category_name} "
            f"but does not inherit from {category_name}. "
            f"Add 'class {component_name}({category_name}):' or register with "
            f"{category_name}.register({component_name})."
        )
    
    # 3. Structural validation
    missing = getattr(component.__class__, '__abstractmethods__', set())
    if missing:
        raise WiringError(
            f"{component_name} inherits from {category_name} "
            f"but is missing abstract methods: {', '.join(sorted(missing))}"
        )
    
    # 4. Built-in validate()
    report = component.validate()
    if not report.passed:
        raise WiringError(
            f"{component_name} failed {category_name} validation:\n{report}"
        )


def batch_wiring_validator(components: dict[str, tuple[Any, type[SpeaksProtocol]]]) -> None:
    """Validate all components. Collects all errors, raises WiringError once with full report."""
    errors = []
    for name, (component, expected_type) in components.items():
        try:
            wiring_validator(component, expected_type)
        except WiringError as e:
            errors.append(f"{name}: {e}")
    if errors:
        raise WiringError(
            f"{len(errors)} component(s) failed wiring validation:\n" + "\n".join(errors)
        )
