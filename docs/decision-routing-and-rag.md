# Ticket decision routing and RAG handoff

This standalone slice ports Akhil T's implementation from the [`akhil` branch at `34e020b`](https://github.com/akhilt2/IT-Ticket-Analysis/tree/34e020bdc1f93fddd6390912ca8ba07d4e38522d) to `naveen`. It uses an in-memory search over a small synthetic source set. The routing policy is a sequence of rules and uses a Naive Bayes baseline for classification.

1. Retrieve ticket and knowledge-base matches using the ticket text, application, environment, and intake time.
2. Use the impact and urgency matrix for priority. Use the local classifier and supporting evidence for the category. An optional OpenAI classification uses up to five labeled excerpts. Uncertain classifications require analyst review.
3. Filter resolution evidence by approval, applicability, version, diagnostic confirmation, and service-owner review requirements. The remaining ranked sources are the RAG results sent to the resolution LLM when enabled. The response can select source IDs and existing step indexes. Each displayed step is copied from its approved source.
4. When applicable evidence is missing, ask for clarification or escalate. With generation disabled, show the approved source steps directly.

The original confidence calibration depends on the original training corpus. This slice uses demo sources, so local scores are uncalibrated. Use only synthetic or de-identified inputs with the demo.

## Run the offline demo and tests

From the repository root:

```sh
python -m pip install -r backend/requirements.txt pytest
python -m pytest -q backend/tests
```

`backend/tests/test_resolution_payload.py` captures the JSON request at the OpenAI client boundary without an API key or live call. Its VPN example retrieves two matching knowledge articles and sends a payload with the ticket and the approved article `KB-VPN`. The unreviewed match remains available to the analyst and is excluded from the LLM request.

For a local example of the resulting analysis:

```python
from datetime import datetime, timezone
from pprint import pprint

from backend.ticket_api.analysis import Analyzer
from backend.ticket_api.storage import MemoryStore

ticket = {
    "description": "VPN cannot connect with error 809",
    "application": "VPN",
    "environment": "prod",
    "impact": "medium",
    "urgency": "high",
}
result = Analyzer(MemoryStore()).analyze(ticket, {}, datetime.now(timezone.utc))
pprint(result)
```
