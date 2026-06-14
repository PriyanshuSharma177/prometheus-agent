"""
PROMETHEUS — Dashboard Parser

Validates the JSON Gemini returns and converts it into typed Python objects.
Also derives the most-likely "incident moment" — the time that should be passed
to the Git History Agent for time-window correlation.
"""
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


@dataclass
class DashboardMetric:
    name: str
    service: str = ""
    current_value: str = ""
    trend: str = ""              # spike | drop | steady | volatile
    anomaly_time: str = ""       # HH:MM if visible

    def to_dict(self):
        return asdict(self)


@dataclass
class DashboardIncident:
    time: str = ""
    metric: str = ""
    description: str = ""
    severity: str = ""           # high | medium | low

    def to_dict(self):
        return asdict(self)


@dataclass
class DashboardAnalysis:
    dashboard_type: str = "unknown"
    title: str = ""
    time_range_visible: str = ""
    metrics: list[DashboardMetric] = field(default_factory=list)
    incidents: list[DashboardIncident] = field(default_factory=list)
    threshold_breaches: list[str] = field(default_factory=list)
    services_visible: list[str] = field(default_factory=list)
    summary: str = ""
    model_used: str = ""

    @property
    def has_incident(self) -> bool:
        """True if there's anything pointing at a real incident."""
        return bool(self.incidents or self.threshold_breaches
                    or any(m.trend in ("spike", "drop") for m in self.metrics))

    @property
    def affected_services(self) -> list[str]:
        """All distinct services mentioned across metrics and explicit list."""
        services = set(self.services_visible)
        for m in self.metrics:
            if m.service:
                services.add(m.service)
        return sorted(s for s in services if s)

    def likely_incident_time(self) -> str:
        """Best guess at the moment the incident started (HH:MM string)."""
        # Priority: explicit incident times > spike anomaly times > none
        for inc in self.incidents:
            if inc.time and re.match(r'^\d{1,2}:\d{2}', inc.time):
                return inc.time
        for m in self.metrics:
            if m.trend == "spike" and m.anomaly_time:
                if re.match(r'^\d{1,2}:\d{2}', m.anomaly_time):
                    return m.anomaly_time
        return ""

    def to_dict(self):
        d = asdict(self)
        d["has_incident"] = self.has_incident
        d["affected_services"] = self.affected_services
        d["likely_incident_time"] = self.likely_incident_time()
        return d


def parse_dashboard_response(raw: dict) -> DashboardAnalysis:
    """Turn the dict from vision_engine.analyze_dashboard into a typed object."""
    if raw.get("_parse_error"):
        return DashboardAnalysis(summary="(Vision response could not be parsed)")

    analysis = DashboardAnalysis(
        dashboard_type=raw.get("dashboard_type") or "unknown",
        title=raw.get("title") or "",
        time_range_visible=raw.get("time_range_visible") or "",
        threshold_breaches=list(raw.get("threshold_breaches") or []),
        services_visible=list(raw.get("services_visible") or []),
        summary=raw.get("summary") or "",
        model_used=raw.get("_model_used") or "",
    )

    for m in (raw.get("metrics") or []):
        analysis.metrics.append(DashboardMetric(
            name=m.get("name") or "",
            service=m.get("service") or "",
            current_value=m.get("current_value") or "",
            trend=m.get("trend") or "",
            anomaly_time=m.get("anomaly_time") or "",
        ))

    for inc in (raw.get("incidents") or []):
        analysis.incidents.append(DashboardIncident(
            time=inc.get("time") or "",
            metric=inc.get("metric") or "",
            description=inc.get("description") or "",
            severity=inc.get("severity") or "",
        ))

    return analysis


def make_rag_query(analysis: DashboardAnalysis) -> str:
    """Build a query string for the codebase RAG from dashboard analysis."""
    parts = []
    if analysis.affected_services:
        parts.extend(analysis.affected_services[:3])
    for m in analysis.metrics[:2]:
        if m.trend in ("spike", "drop"):
            parts.append(m.name)
    if analysis.incidents:
        parts.append(analysis.incidents[0].description[:80])
    return " ".join(parts)[:250]
