# Negative Attestation Pattern

**Created:** 2026-07-26
**Last modified:** 2026-07-26
**Revision:** 1
**Authoring CLI:** Hermes Agent (DeepSeek deepseek-v4-pro)
**Session ID:** deepseek-v4-pro-2026-07-26

> **Status:** Resolved. `SpeaksProtocol` is the canonical base class, implemented in `references/seed__evolution-by-contract/speaks_protocol.py`. Negative attestation is a feature of `SpeaksProtocol`, not a standalone mechanism. This document describes the pattern; the seed contains the implementation.

---

## Problem

In a hypergranular system with structural subtyping (Protocols, `ABC.register()`), two unrelated modules can accidentally satisfy the same type. Method names collide across domains, and the type system has no way to say "yes it has the right methods, but no it's not that thing."

```python
class RemoteAPIClient:
    def get(self, url: str) -> bytes: ...      # HTTP GET
    def put(self, url: str, body: bytes): ...   # HTTP PUT
    def search(self, query: str) -> dict: ...   # REST search, not FTS5
    def list(self, path: str) -> list[str]: ... # directory listing
```

This class has `get`, `put`, `search`, and `list`. If `DocumentStore` uses structural subtyping (whether via `Protocol` or `ABC.register()`), the wiring validator may accept `RemoteAPIClient` as a `DocumentStore`. The error won't surface until runtime — wrong data, wrong behavior, no clear error.

---

## Solution

Negative attestation: a class explicitly declares that a structurally-similar type is NOT satisfied by it. The type owner registers the rejection. The wiring validator checks rejections before accepting structural matches.

### Mechanism

```python
class SpeaksProtocol(ABC):
    """ABC that supports explicit rejection of structural matches."""
    
    _rejects: dict[type, str] = {}
    
    @classmethod
    def reject(cls, implementation: type, *, reason: str) -> None:
        """
        Declare that a class explicitly does NOT satisfy this category,
        despite any structural similarity.
        
        Args:
            implementation: The class being rejected.
            reason: Why it's rejected. Included in wiring errors.
        """
        cls._rejects[implementation] = reason
    
    @classmethod
    def is_rejected(cls, candidate: object) -> str | None:
        """
        Returns the rejection reason if candidate matches any rejected type,
        or None if the candidate is acceptable.
        """
        for rejected_type, reason in cls._rejects.items():
            if isinstance(candidate, rejected_type):
                return reason
        return None
```

### Usage

The category owner registers rejections at module load time, near the import:

```python
class DocumentStore(SpeaksProtocol):
    @abstractmethod
    def get(self, id: str) -> Document | None: ...
    @abstractmethod
    def put(self, doc: Document) -> str: ...
    @abstractmethod
    def search(self, query: str, limit: int = 20) -> SearchResult: ...
    @abstractmethod
    def list(self, filter: dict | None = None) -> list[DocumentSummary]: ...

# Register known false positives
from third_party.http_client import RemoteAPIClient

DocumentStore.reject(RemoteAPIClient,
    reason="get/put/search/list are HTTP verbs used for REST calls, "
           "not document storage operations")
```

### Wiring Validator Integration

```python
def validate_wiring(component: Any, expected_type: type[SpeaksProtocol]) -> None:
    """Validate that component satisfies expected_type, accounting for rejections."""
    
    component_name = component.__class__.__name__
    category_name = expected_type.__name__
    
    # 1. Check explicit rejection FIRST
    rejection_reason = expected_type.is_rejected(component)
    if rejection_reason is not None:
        raise WiringError(
            f"{component_name} is registered as NOT a {category_name}. "
            f"Reason: {rejection_reason}"
        )
    
    # 2. Check structural conformance (via isinstance, Protocol, or abstract methods)
    if hasattr(expected_type, '__abstractmethods__'):
        missing = expected_type.__abstractmethods__ - set(dir(component))
        if missing:
            raise WiringError(
                f"{component_name} is wired as {category_name} "
                f"but is missing methods: {missing}"
            )
    
    # 3. Run built-in validation suite
    if hasattr(component, 'validate'):
        report = component.validate()
        if not report.passed:
            raise WiringError(
                f"{component_name} failed {category_name} validation:\n{report}"
            )
```

### Multi-Level Rejection

When a class hierarchy is involved, rejections can be registered at any level:

```python
# Reject an entire class family
DocumentStore.reject(BaseHTTPClient,
    reason="All HTTP clients use get/put for request verbs, not document ops")

# Or reject a specific subclass
DocumentStore.reject(StreamingHTTPClient,
    reason="StreamingHTTPClient adds chunked responses; get() returns AsyncIterator, not Document")
```

Rejection of a base class propagates to all subclasses via `isinstance`. Rejection of a specific subclass can add additional justification. The wiring validator reports the *first* matching rejection, so order matters — register base classes before subclasses.

---

## Activation Threshold

This pattern should NOT be built into the universal library until at least one of these conditions is met:

1. A wiring failure occurs in production that traces back to a structural false positive.
2. The universal library exceeds 50 registered implementations, and name collisions across domains become statistically likely.
3. A third-party implementing against the library files an issue reporting that their class was accidentally accepted.

Until then, naming discipline is the simpler defense: never name a method `get()` or `put()` unless it's implementing a `DocumentStore`. Use domain-specific names instead (`fetch()`, `upload()`, `download()`, `query_api()`).

---

## Cross-Environment Congruity

If two independent builders in two separate environments both reach the activation threshold, they should implement this pattern identically — same class name (`SpeaksProtocol`), same method signatures (`reject()`, `is_rejected()`), same error format (`WiringError` with class name, category name, and reason string). This ensures that rejections registered in one environment are understood by wiring validators in the other.

The mechanism is intentionally minimal: no dependencies beyond `abc.ABC`, no config files, no serialization format. Two environments with identical source files produce identical behavior.

---

> **Related:** `design/03-transport-congruity-and-hypergranular-composition.md` — the broader framework this pattern serves.
