# Document composition

T011 adds [`compose_guide`](../../app/domain/composition.py) and the immutable
[`GuideDocument`](../../app/models/document.py) model. It consumes the T010
selection, with the original request filters and options, and produces public
facts for future maps and templates. It performs no source normalization, data
lookup, translation of resource text, geographic inference, HTML, or PDF work.

```python
from datetime import UTC, datetime

from app.core.mandatory_policy import DEMO_MANDATORY_POLICY
from app.domain.composition import compose_guide
from app.domain.filtering import select_guide_data
from app.domain.validation import validate_generation_request
from scripts.demo_fixtures import load_request

request = validate_generation_request(load_request("personalized"))
selection = select_guide_data(request.dataset, request.filters, DEMO_MANDATORY_POLICY)
document = compose_guide(
    selection,
    request.filters,
    request.options,
    clock=lambda: datetime(2026, 11, 28, 12, tzinfo=UTC),
)
print(document.model_dump_json(indent=2))
```

The fixture data and explicit demonstration policy in this example are
fictional. Production orchestration must provide the confirmed server policy.
Composition expects selection and request metadata from the same pipeline call;
it does not reapply filtering or mandatory validation. Those checks remain
required before composition, and map coverage remains a rendering prerequisite.

## Contents

| Field | Purpose |
| --- | --- |
| `generatedAt`, `generationDate`, `generationDateLabel` | One clock reading converted to `Europe/Madrid`, including daylight-saving offsets; visible date is `DD/MM/YYYY`. |
| `sourceUpdatedAt`, `contentLanguage` | Unchanged snapshot metadata, separate from generation time. |
| `language`, `pageSize`, `colorMode` | Validated template options; Spanish/A4 with color or monochrome. |
| `summary` | Full/personalized mode; selected category/type/district IDs and readable labels; Spanish summary text. |
| `noMatchesNotice` | Explicit Spanish notice when zero ordinary services match, referring only to the supplied published dataset and noting retained Social Services. Otherwise null. |
| `locations` | One numbered map location per selected resource, with its public name, address, district, coordinates, and navigation details. |
| `sections` | Nonempty thematic sections, with resource entries containing their shared map number and selected services. |

Entries retain the public resource name, location, and contact. Services retain
all selected public fields, including original names, schedules, access
conditions, observations, appointment instructions, women-specific details,
pet details, and unknown public values. Catalan source text stays Catalan under
Spanish template labels. Plain strings stay plain strings; T013 must escape them
when producing HTML. Private source fields and publication flags do not enter
this model.

## Location identity and ordering

The canonical contract defines a resource as one physical service location.
Its opaque, case-sensitive resource ID is therefore the composition identity.
All services and categories under one resource share one map number. Separate
resources remain separate even if they have the same organization, name,
address, or coordinates. Upstream must represent an approved shared location as
one resource; composition does not guess merges from geographic proximity or
text. T012 handles coincident/nearby marker visibility without silently merging
resource identities.

Number selected resources from 1 in lexicographic resource-ID order. Keep this
same order in `locations` and within each section. Sections follow the schema's
category registry order, beginning with Social Services. Services within an
entry use lexicographic service-ID order. No locale-dependent collation or input
array order affects these rules. Numbers are consistent throughout a document;
a different selection can renumber locations.

Summary alternatives follow category/type/district registry order, independent
of request array order. Empty lists mean unrestricted dimensions. Full mode
means all eligible records in the supplied snapshot; it makes no claim of
citywide source completeness. Social Services remain present regardless of
summary filters. Spanish labels in `app/domain/labels.py` are provisional
demonstration copy pending T029 confirmation.

## Dates and review

By default the clock returns the current UTC instant. A caller can inject any
timezone-aware `datetime`; composition reads it once and converts it to Madrid
time. Naive datetimes are rejected. Snapshot dates never determine the
generation date, and the generation date is not proof of resource re-verification.
No host-local timezone setting is used.

Run `python -m pytest tests/test_composition.py -W error`. Tests cover all seven
successful fixture scenarios, one-to-one selected-service inclusion, map/entry
references, shared location numbers, separate/coincident resources, reordered
inputs, full/personalized summaries, zero-match sections, complete long text,
public field preservation, immutability, and winter/summer/daylight-saving dates.
An empty low-level selection produces empty sections/locations and a no-match
notice; it cannot pass the earlier mandatory-set generation check.

T012 renders maps, T013 renders the template, and T015 connects the generation
pipeline. This internal model does not change version-1 request/response schemas.
