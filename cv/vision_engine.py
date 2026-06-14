"""
PROMETHEUS — Vision Engine (CV Layer, Stage 2)

Uses Gemini 1.5/2.0 Flash to read monitoring dashboard screenshots
(Grafana, Datadog, New Relic, etc.) and extract structured incident data.

This is the novel piece of PROMETHEUS — no other student project is using
multimodal vision on monitoring dashboards.
"""
import json
import re
import sys
from pathlib import Path
from typing import Union

# Lazy import — google-genai is heavy
_client = None


DASHBOARD_PROMPT = """You are analyzing a monitoring dashboard screenshot for a production
incident. Look at the graphs, metrics, labels, and timestamps. Extract structured
data as JSON.

Return ONLY valid JSON in this EXACT schema. No commentary, no markdown fences:

{
  "dashboard_type": "grafana | datadog | new_relic | prometheus | cloudwatch | generic | unknown",
  "title": "dashboard title if visible, else null",
  "time_range_visible": "the time range shown on the dashboard, else null",
  "metrics": [
    {
      "name": "metric name (e.g. cpu_usage, request_latency)",
      "service": "service name if visible, else null",
      "current_value": "current/last value if readable",
      "trend": "spike | drop | steady | volatile",
      "anomaly_time": "time of anomaly if visible (HH:MM), else null"
    }
  ],
  "incidents": [
    {
      "time": "HH:MM or relative time",
      "metric": "which metric is affected",
      "description": "what happened (e.g. 'CPU spiked to 94%')",
      "severity": "high | medium | low"
    }
  ],
  "threshold_breaches": ["list of explicit threshold breaches if visible"],
  "services_visible": ["list of service/component names you can identify"],
  "summary": "One sentence plain-English summary of what this dashboard shows"
}

Rules:
- If a field can't be determined from the image, use null or an empty array
- Be precise with values you can read (e.g. "94%", "1.2s", "5xx")
- Don't hallucinate metric names — only report what you can actually see
- For graphs: identify spikes, drops, and unusual patterns
- The summary should be ONE concise sentence"""


def _get_client(api_key: str):
    """Lazy-load the Gemini client."""
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=api_key)
    return _client


def _strip_fences(text: str) -> str:
    """Remove markdown code fences if Gemini wrapped output in them."""
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    return text.strip()


def analyze_dashboard(image: Union[str, Path, bytes],
                       api_key: str,
                       model: str = "gemini-2.0-flash") -> dict:
    """
    Send a dashboard screenshot to Gemini Vision and get structured JSON back.

    image: path, bytes, or PIL Image.
    api_key: your Gemini API key.
    model: which Gemini model to use (default 2.0-flash; fall back to 1.5-flash if needed).

    Returns the parsed JSON dict (or a fallback structure if parsing fails).
    """
    client = _get_client(api_key)

    # Normalize image input
    from PIL import Image
    if isinstance(image, (str, Path)):
        img = Image.open(image)
    elif isinstance(image, bytes):
        import io
        img = Image.open(io.BytesIO(image))
    else:
        img = image  # assume PIL Image

    # Convert to RGB if needed (Gemini doesn't like RGBA in some cases)
    if img.mode != "RGB":
        img = img.convert("RGB")

    response = client.models.generate_content(
        model=model,
        contents=[DASHBOARD_PROMPT, img],
    )

    raw_text = response.text or ""
    cleaned = _strip_fences(raw_text)

    # Try parsing
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find the JSON object inside the response
        match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                data = {"_parse_error": True, "raw_response": raw_text[:500]}
        else:
            data = {"_parse_error": True, "raw_response": raw_text[:500]}

    # Ensure all keys exist with safe defaults
    data.setdefault("dashboard_type", "unknown")
    data.setdefault("title", None)
    data.setdefault("time_range_visible", None)
    data.setdefault("metrics", [])
    data.setdefault("incidents", [])
    data.setdefault("threshold_breaches", [])
    data.setdefault("services_visible", [])
    data.setdefault("summary", "")
    data["_model_used"] = model

    return data


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import GEMINI_API_KEY

    if len(sys.argv) < 2:
        print("Usage: python -m cv.vision_engine <image_path>")
        sys.exit(1)

    print("Analyzing dashboard with Gemini Vision...")
    result = analyze_dashboard(sys.argv[1], api_key=GEMINI_API_KEY)
    print(json.dumps(result, indent=2))
